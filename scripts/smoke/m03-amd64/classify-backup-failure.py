#!/usr/bin/env python3
"""Emit fixed, non-secret diagnostics for a failed disposable S3 backup."""
from __future__ import annotations

from pathlib import Path
import re
import socket
import subprocess
import sys


MARKER = 'Offsite upload to [backups] FAILED: '
ENDPOINT = re.compile(r'WAYFINDR_BACKUP_S3_ENDPOINT=http://(172\.[0-9]+\.[0-9]+\.1):8334\Z')


def classify(message: str) -> str:
    error = message.lower()
    if re.search(r'\buploaded [0-9]+ of [0-9]+ bytes\b', error):
        return 'partial_upload'
    if 'the upload did not complete' in error:
        return 'incomplete_upload'
    if 'could not open the local archive to upload' in error:
        return 'local_archive_open'
    if 'nosuchbucket' in error or 'specified bucket does not exist' in error:
        return 'bucket_missing'
    if any(value in error for value in ('accessdenied', 'invalidaccesskeyid',
                                       'signaturedoesnotmatch', '403 forbidden')):
        return 'authorization'
    if 'curl error 6' in error or 'could not resolve host' in error:
        return 'name_resolution'
    if 'curl error 7' in error or 'connection refused' in error:
        return 'connection_refused'
    if 'curl error 28' in error or 'operation timed out' in error:
        return 'transport_timeout'
    status = re.search(r'\b(?:resulted in a\s+|status(?: code)?\s*[:=]?\s*|http/[0-9.]+\s+)([45][0-9]{2})\b',
                       error)
    if status:
        return 'server_response' if status.group(1).startswith('5') else 'client_response'
    return 'unclassified'


def private_error(path: Path) -> str:
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 65_536))
        lines = source.read().decode('utf-8', errors='replace').splitlines()
    for line in reversed(lines):
        if MARKER in line:
            return line.split(MARKER, 1)[1]
    return ''


def gateway_state() -> str:
    try:
        status = subprocess.run(
            ['systemctl', 'is-active', '--quiet', 'wayfindr-m03-backup-s3.service'],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        return 'unknown'
    return 'active' if status.returncode == 0 else 'inactive'


def endpoint_state(env_path: Path) -> str:
    try:
        line = next((line for line in env_path.read_text().splitlines()
                     if line.startswith('WAYFINDR_BACKUP_S3_ENDPOINT=')), '')
    except OSError:
        return 'unknown'
    match = ENDPOINT.fullmatch(line)
    if match is None:
        return 'unknown'
    try:
        with socket.create_connection((match.group(1), 8334), timeout=2):
            return 'reachable'
    except OSError:
        return 'unreachable'


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    try:
        cause = classify(private_error(Path(sys.argv[1])))
    except OSError:
        cause = 'unclassified'
    # No branch below prints any part of the private command log or .env.
    print(f'cause={cause} gateway={gateway_state()} '
          f'tcp={endpoint_state(Path("/opt/wayfindr/.env"))}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
