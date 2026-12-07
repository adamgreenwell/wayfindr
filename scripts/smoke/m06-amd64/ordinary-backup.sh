#!/usr/bin/env bash
# Verify a normal source backup and its exact offsite bytes around the fault.
set -euo pipefail
umask 077

diagnostic_stage=inputs
ordinary_backup_failure() {
    local code=$?
    trap - ERR
    if [[ $diagnostic_stage == backup_command ]]; then
        # The command output and any private offsite details remain in the
        # guest. Classify only the original failed command's untouched log.
        local reason
        reason=$(python3 /root/m06-amd64/classify-backup-command.py \
            "$proof/ordinary-backup-$stage-private.log" 2>/dev/null) || reason='M06_BACKUP_REASON command_failure'
        if [[ $reason =~ ^M06_BACKUP_REASON\ (offsite_upload|managed_update_busy|database_dump|destination|archive|attachment|post_archive|backup_body_unclassified|backup_preflight|command_failure)$ ]]; then
            printf '%s\n' "$reason" >&2
        fi
    fi
    printf 'M06_ORDINARY_BACKUP_STAGE %s\n' "$diagnostic_stage" >&2
    exit "$code"
}
trap ordinary_backup_failure ERR

stage=${1:-}
test "$(id -u)" -eq 0
[[ $stage == before || $stage == after_fault ]]
test "$(cat /root/m01-amd64/span)" = backup
source /root/m01-amd64/release-config.sh
proof=/var/tmp/wayfindr-m01-proof
web=wayfindr-self-hosting-web-1
archive="$proof/ordinary-backup-$stage.tar.gz"
receipt="$proof/ordinary-backup-$stage.json"
test ! -e "$archive" && test ! -e "$receipt"

diagnostic_stage=backup_command
docker exec -w /app/apps/server "$web" php artisan wayfindr:backup \
    "--path=/tmp/m06-backup-$stage" >"$proof/ordinary-backup-$stage-private.log" 2>&1
diagnostic_stage=completion_marker
grep -Fxq 'Backup complete.' "$proof/ordinary-backup-$stage-private.log"
diagnostic_stage=remote_key
remote_key=$(sed -n 's/^  Offsite copy uploaded to \[backups\]: //p' \
    "$proof/ordinary-backup-$stage-private.log")
[[ $remote_key =~ ^wayfindr-backups/[a-f0-9]{16}/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$ ]]
# The local archive is in the same per-install prefix as the offsite key.
diagnostic_stage=archive_copy
docker cp "$web:/tmp/m06-backup-$stage/$remote_key" "$archive"
test -s "$archive"
diagnostic_stage=archive_digest
archive_sha=$(sha256sum "$archive" | cut -d' ' -f1)
archive_size=$(stat -c %s "$archive")
[[ $archive_sha =~ ^[a-f0-9]{64}$ && $archive_size -gt 1000 ]]
diagnostic_stage=offsite_probe
docker cp /root/m06-amd64/verify-offsite-backup.php "$web:/tmp/m06-verify-offsite.php"
# Docker copies the guest's owner-only fixture as root. Let the web user read it.
docker exec -u 0:0 "$web" chmod 0644 /tmp/m06-verify-offsite.php
docker exec -w /app/apps/server "$web" php /tmp/m06-verify-offsite.php \
    "$remote_key" "$archive_sha" "$archive_size" \
    >"$proof/ordinary-backup-$stage-offsite-private.json"
diagnostic_stage=offsite_match
jq -e '.offsite_exists==true and .size_and_sha256_match==true' \
    "$proof/ordinary-backup-$stage-offsite-private.json" >/dev/null
diagnostic_stage=archive_manifest
python3 - "$archive" "$archive_sha" "$archive_size" "$stage" "$source_tag" "$source_commit" <<'PY' >"$receipt"
import hashlib,json,sys,tarfile
from pathlib import Path
archive=Path(sys.argv[1]); expected=sys.argv[2]; size=int(sys.argv[3])
stage,tag,commit=sys.argv[4:]
assert archive.stat().st_size==size
with archive.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest()==expected
with tarfile.open(archive,'r:gz') as content:
    names={member.name for member in content.getmembers()}
    assert './database.sql' in names and './manifest.json' in names
    manifest_bytes=content.extractfile('./manifest.json').read()
    manifest=json.loads(manifest_bytes)
assert manifest['wayfindr_version']==tag and manifest['wayfindr_commit']==commit
assert manifest['local_attachment_disks']==['attachments']
assert manifest['external_attachment_disks']==['attachments-s3']
print(json.dumps({'schema':1,'kind':'ordinary_source_backup','stage':stage,
                  'source_tag':tag,'archive_sha256':expected,'archive_bytes':size,
                  'manifest_sha256':hashlib.sha256(manifest_bytes).hexdigest(),
                  'offsite_exact_bytes_verified':True,
                  'managed_protection_archive':False},sort_keys=True))
PY
echo "M06 ordinary backup $stage and exact offsite bytes verified."
