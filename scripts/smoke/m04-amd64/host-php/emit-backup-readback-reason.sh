#!/usr/bin/env bash
# Emit one fixed reason from a private verifier log; never forward its contents.
set -euo pipefail

python3 - "$@" <<'PY'
from pathlib import Path
import sys

prefix = b'M04_BACKUP_READBACK_REASON '
allowed = {
    b'key_unavailable',
    b'verifier_failed_without_marker',
    b'verifier_internal_failure',
    b'source_receipt_invalid',
    b'verifier_output_invalid',
    b'final_bytes_mismatch',
    b'invalid_input',
    b'local_archive_unavailable',
    b'remote_s3_unavailable',
    b'object_missing',
    b'remote_read_failed',
    b'bytes_mismatch',
    b'unknown',
}
reason = b'unknown'
fallback = b'unknown'

if len(sys.argv) == 3:
    try:
        candidate = sys.argv[2].encode('ascii')
        if candidate in allowed:
            fallback = candidate
    except UnicodeError:
        pass

# These labels come from wrapper gates after a successful verifier command,
# or before it ran. A stray verifier-log marker cannot replace their result.
wrapper_reasons = {
    b'key_unavailable', b'source_receipt_invalid',
    b'verifier_output_invalid', b'final_bytes_mismatch',
}
if fallback in wrapper_reasons:
    sys.stdout.buffer.write(prefix + fallback + b'\n')
    sys.exit(0)

if len(sys.argv) in (2, 3):
    try:
        # A binary or oversized log is ambiguous and cannot provide a reason.
        with Path(sys.argv[1]).open('rb') as private_log:
            data = private_log.read(65537)
        if len(data) <= 65536 and b'\x00' not in data:
            matches = [line[len(prefix):] for line in data.split(b'\n')
                       if line.startswith(prefix) and line[len(prefix):] in allowed]
            if len(matches) == 1:
                reason = matches[0]
            elif len(matches) == 0:
                reason = fallback
    except OSError:
        pass

sys.stdout.buffer.write(prefix + reason + b'\n')
PY
