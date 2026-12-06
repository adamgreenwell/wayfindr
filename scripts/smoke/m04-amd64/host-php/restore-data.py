#!/usr/bin/env python3
"""Extract the verified private Caddy/S3 payloads with an explicit path fence."""
from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
import sys
import tarfile


def restore(kind: str, archive_path: Path, destination: Path) -> int:
    if kind not in {'caddy', 's3'} or not archive_path.is_file() or not destination.is_dir():
        raise ValueError('restore_input_invalid')
    count = 0
    nonempty = 0
    with tarfile.open(archive_path, 'r:gz') as archive:
        for member in archive:
            name = member.name.removeprefix('./')
            parts = PurePosixPath(name).parts
            if name in {'', '.'}:
                continue
            if member.name.startswith('/') or '..' in parts or not parts:
                raise ValueError('payload_path_invalid')
            caddy_prefix = ('.local', 'share', 'caddy')
            if kind == 'caddy' and not (parts[:3] == caddy_prefix or
                                        (member.isdir() and parts == caddy_prefix[:len(parts)])):
                raise ValueError('caddy_path_invalid')
            if not (member.isdir() or member.isfile()) or member.issym() or member.islnk():
                raise ValueError('payload_type_invalid')
            target = destination.joinpath(*parts)
            if member.isdir():
                target.mkdir(mode=0o700, parents=True, exist_ok=True)
                continue
            # SeaweedFS and Caddy can have legitimate zero-byte metadata files.
            # Preserve them while still requiring actual payload content below.
            if not 0 <= member.size <= 268_435_456:
                raise ValueError('payload_size_invalid')
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise ValueError('payload_missing')
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with source, os.fdopen(fd, 'wb') as output:
                remaining = member.size
                while remaining:
                    chunk = source.read(min(1_048_576, remaining))
                    if not chunk:
                        raise ValueError('payload_short')
                    output.write(chunk)
                    remaining -= len(chunk)
            count += 1
            if member.size > 0:
                nonempty += 1
    if count < 1 or nonempty < 1:
        raise ValueError('payload_empty')
    return count


if __name__ == '__main__':
    try:
        if len(sys.argv) != 4:
            raise ValueError('usage')
        total = restore(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
        print(f'{{"payload_files_restored":{total}}}')
    except Exception as error:
        print('restore_payload_unavailable' if not isinstance(error, ValueError)
              else str(error), file=sys.stderr)
        raise SystemExit(1)
