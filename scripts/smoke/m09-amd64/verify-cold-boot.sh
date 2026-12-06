#!/usr/bin/env bash
# Recheck real operator and private realtime paths after restore VM cold boot.
set -euo pipefail
umask 077

proof=/var/tmp/wayfindr-m01-proof
source /root/m01-amd64/release-config.sh
jq -e '.all_five_roles_running and .all_nine_verified and .s3_readiness_verified' \
    "$proof/restore-post-restart-boot.json" >/dev/null
bash /root/m01-amd64/run-support-loop-patch.sh independent_restore_cold_boot \
    "$proof/handoff/operator-password.txt" "$source_tag"
bash /root/m01-amd64/verify-restored-wss.sh independent_restore_cold_boot
