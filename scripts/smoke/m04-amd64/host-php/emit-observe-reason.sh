#!/usr/bin/env bash
# Project one fixed cold-boot observation reason from its private log.
set -euo pipefail

python3 - "$@" <<'PY'
from pathlib import Path
import sys

prefix = b'M04_HOST_OBSERVE_REASON '
phases = {b'preflight', b'fixture_inputs', b'fixture_verify',
          b'fixture_snapshot', b'fixture_contract', b'host_binding',
          b'tls_handshake', b'signed_origin', b'receipt'}
checks = {b'conversations', b'local_attachments', b'remote_attachments',
          b'encrypted_settings', b'application_key', b'erasure_tombstones',
          b'installation_identity', b'multiple'}
allowed = {phase + b'_unavailable' for phase in phases}
allowed.update(b'fixture_verify_' + check for check in checks)
reason = b'unknown'

if len(sys.argv) == 2:
    try:
        with Path(sys.argv[1]).open('rb') as private_log:
            data = private_log.read(65537)
        if len(data) <= 65536 and b'\x00' not in data:
            matches = [line[len(prefix):] for line in data.split(b'\n')
                       if line.startswith(prefix) and line[len(prefix):] in allowed]
            if len(matches) == 1:
                reason = matches[0]
    except OSError:
        pass

sys.stdout.buffer.write(prefix + reason + b'\n')
PY
