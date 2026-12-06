#!/usr/bin/env bash
# Stop only the disposable offsite backup gateway after ordinary backup proof.
set -euo pipefail
umask 077

action=${1:-}
[[ $(id -u) == 0 && ( $action == enable || $action == clear ) ]]
test "$(cat /root/m01-amd64/span)" = backup
proof=/var/tmp/wayfindr-m01-proof
unit=wayfindr-m06-backup-s3.service
if [[ $action == enable ]]; then
    test ! -e "$proof/fault-injection.json"
    jq -e '.stage=="before" and .offsite_exact_bytes_verified==true' \
        "$proof/ordinary-backup-before.json" >/dev/null
    systemctl is-active --quiet wayfindr-m01-s3.service
    systemctl is-active --quiet "$unit"
    systemctl stop "$unit"
    ! systemctl is-active --quiet "$unit"
    systemctl is-active --quiet wayfindr-m01-s3.service
    gateway=$(docker network inspect wayfindr-self-hosting_default --format '{{json .IPAM.Config}}' | jq -er '.[0].Gateway')
    denied=false
    for _ in {1..15}; do
        if ! bash -c "echo >/dev/tcp/$gateway/8334" 2>/dev/null; then denied=true; break; fi
        sleep 1
    done
    [[ $denied == true ]]
    printf '%s\n' '{"schema":1,"kind":"backup_failure","scope":"separate_backup_s3_gateway","backup_gateway_inactive":true,"attachment_gateway_active":true,"direct_backup_transport_denied":true,"ordinary_offsite_backup_before":true}' \
        >"$proof/fault-injection.json"
else
    ! systemctl is-active --quiet "$unit"
    systemctl start "$unit"
    systemctl is-active --quiet "$unit"
    systemctl is-active --quiet wayfindr-m01-s3.service
    gateway=$(docker network inspect wayfindr-self-hosting_default --format '{{json .IPAM.Config}}' | jq -er '.[0].Gateway')
    ready=false
    for _ in {1..30}; do
        if bash -c "echo >/dev/tcp/$gateway/8334" 2>/dev/null; then ready=true; break; fi
        sleep 1
    done
    [[ $ready == true ]]
fi
