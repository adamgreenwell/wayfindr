#!/usr/bin/env python3
"""Extract only flat, hashed files from the private M04 Docker handoff."""

import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tarfile


def extract(bundle: Path, checksum: Path, output: Path) -> int:
    expected = checksum.read_text().strip()
    if not re.fullmatch(r'[a-f0-9]{64}', expected):
        raise ValueError('handoff_checksum_invalid')
    with bundle.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError('handoff_hash_mismatch')
    if not output.is_dir() or any(output.iterdir()):
        raise ValueError('handoff_destination_invalid')
    with tarfile.open(bundle, 'r:gz') as archive:
        # tarfile normalizes the root directory written as "./" to ".".
        members = [member for member in archive.getmembers()
                   if not (member.isdir() and member.name in {'.', './'})]
        if (len(members) != 17 or len({member.name for member in members}) != 17
                or any(not member.isfile()
                       or not re.fullmatch(r'\./[A-Za-z0-9_.-]+', member.name)
                       or not 0 < member.size <= 128 * 1024 * 1024
                       for member in members)):
            raise ValueError('handoff_member_invalid')
        for member in members:
            source = archive.extractfile(member)
            if source is None:
                raise ValueError('handoff_member_missing')
            fd = os.open(output / member.name[2:],
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with source, os.fdopen(fd, 'wb') as target:
                remaining = member.size
                while remaining:
                    chunk = source.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise ValueError('handoff_member_short')
                    target.write(chunk)
                    remaining -= len(chunk)
    return len(members)


if __name__ == '__main__':
    try:
        if len(sys.argv) != 4:
            raise ValueError('usage')
        count = extract(*(Path(value) for value in sys.argv[1:]))
        print(json.dumps({'handoff_members_extracted': count}, sort_keys=True))
    except (OSError, ValueError, tarfile.TarError):
        print('M04_HANDOFF_UNPACK_FAILED', file=sys.stderr)
        raise SystemExit(1)
