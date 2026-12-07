#!/usr/bin/env bash
# Read back exact offsite bytes of the clean managed protective archive.
set -euo pipefail
umask 077

operation=${1:-}
[[ $(id -u) == 0 && $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
test "$(cat /root/m01-amd64/span)" = backup
proof=/var/tmp/wayfindr-m01-proof
archive="/var/lib/wayfindr-updater/protection/$operation/archive.tar.gz"
test -s "$archive"
jq -e --arg op "$operation" '.operation.operation_id==$op and
    .operation.phase=="succeeded" and .operation.protection.phase=="retained" and
    .operation.protection.offsite_uploaded==true and
    .operation.protection.offsite_verification=="existence-and-size"' \
    "$proof/source-projection.json" >/dev/null
digest=$(sha256sum "$archive" | cut -d' ' -f1)
size=$(stat -c %s "$archive")
test "$digest" = "$(jq -er .operation.protection.archive_sha256 "$proof/source-projection.json")"
test "$size" = "$(jq -er .operation.protection.archive_bytes "$proof/source-projection.json")"
docker cp /root/m06-amd64/verify-protective-offsite.php \
    wayfindr-self-hosting-web-1:/tmp/m06-verify-protective-offsite.php
# Keep the copied code root-owned and readable to the non-root web user.
docker exec -u 0:0 wayfindr-self-hosting-web-1 chmod 0644 /tmp/m06-verify-protective-offsite.php
docker exec -w /app/apps/server wayfindr-self-hosting-web-1 php \
    /tmp/m06-verify-protective-offsite.php "$operation" "$digest" "$size" \
    >"$proof/protective-offsite-verified.json"
jq -e --arg op "$operation" '.operation_id==$op and .offsite_exact_bytes_verified==true' \
    "$proof/protective-offsite-verified.json" >/dev/null
echo 'Clean managed protective archive and offsite bytes matched.'
