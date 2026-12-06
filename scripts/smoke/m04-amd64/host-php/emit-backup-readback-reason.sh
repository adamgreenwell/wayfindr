#!/usr/bin/env bash
# Emit one fixed reason from a private verifier log; never forward its contents.
set -euo pipefail

reason='M04_BACKUP_READBACK_REASON unknown'
if [[ $# -eq 1 && -f $1 && -r $1 ]]; then
    match=$(grep -E '^M04_BACKUP_READBACK_REASON (invalid_input|local_archive_unavailable|remote_s3_unavailable|object_missing|remote_read_failed|bytes_mismatch|unknown)$' "$1" 2>/dev/null || true)
    if [[ -n $match && $match != *$'\n'* ]]; then
        reason=$match
    fi
fi
printf '%s\n' "$reason"
