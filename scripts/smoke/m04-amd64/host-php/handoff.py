#!/usr/bin/env python3
"""Pack and verify a private, flat handoff without exporting its contents."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tarfile

BUNDLE = Path('/var/tmp/wayfindr-m04-handoff.tar.gz')
CHECKSUM = Path(str(BUNDLE) + '.sha256')
FILES = {
    'archive.tar.gz', 'source.env', 'source-Caddyfile', 'source-root.crt',
    'source-caddy-private.tar.gz', 'm01-private.json', 'erasure-ledger.json',
    'seaweedfs-4.55-linux-amd64.tar.gz', 'attachments-s3-data.tar.gz',
    'backups-s3-data.tar.gz', 'native-before.json', 'native-after.json',
    'native-post_erasure.json', 'operator-password.txt', 'source-plan.json',
    'source-backup.json', 'backup-key.txt',
}
HEX = re.compile(r'[0-9a-f]{64}\Z')


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pack(directory: Path) -> None:
    if BUNDLE.exists() or CHECKSUM.exists() or not directory.is_dir():
        raise ValueError('handoff_destination_invalid')
    if {path.name for path in directory.iterdir()} != FILES:
        raise ValueError('handoff_files_incomplete')
    hashes = {}
    for name in FILES:
        path = directory / name
        if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= 268_435_456:
            raise ValueError('handoff_file_invalid')
        hashes[name] = digest(path)
    manifest = directory / 'handoff-files.json'
    fd = os.open(manifest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump({'schema': 1, 'files': hashes}, stream, sort_keys=True)
        stream.write('\n')
    with tarfile.open(BUNDLE, 'x:gz') as archive:
        for name in sorted(FILES | {'handoff-files.json'}):
            archive.add(directory / name, arcname=name, recursive=False)
    BUNDLE.chmod(0o600)
    CHECKSUM.write_text(digest(BUNDLE) + '\n')
    CHECKSUM.chmod(0o600)


def check(directory: Path) -> int:
    if directory.exists() or not BUNDLE.is_file() or not CHECKSUM.is_file():
        raise ValueError('handoff_inputs_invalid')
    expected = CHECKSUM.read_text().split()[0]
    if not HEX.fullmatch(expected) or digest(BUNDLE) != expected:
        raise ValueError('handoff_hash_mismatch')
    directory.mkdir(mode=0o700, parents=True)
    with tarfile.open(BUNDLE, 'r:gz') as archive:
        members = archive.getmembers()
        if {member.name for member in members} != FILES | {'handoff-files.json'}:
            raise ValueError('handoff_member_set_invalid')
        for member in members:
            if not member.isfile() or '/' in member.name or member.size <= 0 or member.size > 268_435_456:
                raise ValueError('handoff_member_invalid')
            source = archive.extractfile(member)
            if source is None:
                raise ValueError('handoff_member_missing')
            fd = os.open(directory / member.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with source, os.fdopen(fd, 'wb') as target:
                remaining = member.size
                while remaining:
                    chunk = source.read(min(1_048_576, remaining))
                    if not chunk:
                        raise ValueError('handoff_member_short')
                    target.write(chunk)
                    remaining -= len(chunk)
    manifest = json.loads((directory / 'handoff-files.json').read_text())
    if manifest.get('schema') != 1 or set(manifest.get('files', {})) != FILES:
        raise ValueError('handoff_manifest_invalid')
    for name, expected in manifest['files'].items():
        if not HEX.fullmatch(expected) or digest(directory / name) != expected:
            raise ValueError('handoff_file_hash_mismatch')
    return len(FILES) + 1


if __name__ == '__main__':
    try:
        if len(sys.argv) == 3 and sys.argv[1] == 'pack':
            pack(Path(sys.argv[2]))
            result = {'handoff_sha256': digest(BUNDLE), 'handoff_files_verified': len(FILES) + 1}
        elif len(sys.argv) == 3 and sys.argv[1] == 'check':
            result = {'handoff_sha256': digest(BUNDLE), 'handoff_files_verified': check(Path(sys.argv[2]))}
        else:
            raise ValueError('usage')
        print(json.dumps(result, sort_keys=True))
    except Exception as error:
        print(json.dumps({'verified': False, 'reason': str(error) if isinstance(error, ValueError)
                          else 'handoff_unavailable'}), file=sys.stderr)
        raise SystemExit(1)
