#!/usr/bin/env bash
# Take a normal backup only after the refused Plan and verify its offsite copy.
set -euo pipefail
umask 077

test "$(id -u)" -eq 0
test "$(cat /root/m01-amd64/span)" = identity
proof=/var/tmp/wayfindr-m01-proof
web=wayfindr-self-hosting-web-1
stage=refusal
trap 'code=$?; trap - ERR; printf "M03_BACKUP_STAGE %s failed (%s)\n" "$stage" "$code" >&2; exit "$code"' ERR
refusal="$proof/operator/identity-refusal-receipt.json"
jq -e '.phase=="blocked" and .checkpoint=="plan_reported" and
    .error=="identity_unverified" and .mutation_started==false and
    .review_and_start_refused.review.reason=="plan_not_ready" and
    .review_and_start_refused.start.reason=="plan_not_ready"' "$refusal" >/dev/null
test ! -e "$proof/archive.tar.gz"
test ! -e "$proof/offsite-backup-verified.json"
stage=backup_command
docker exec -w /app/apps/server "$web" php artisan wayfindr:backup --path=/tmp/m03-backup \
    >"$proof/ordinary-backup-private.log" 2>&1
stage=success_marker
grep -Fxq 'Backup complete.' "$proof/ordinary-backup-private.log"
stage=remote_key
remote_key=$(sed -n 's/^  Offsite copy uploaded to \[backups\]: //p' \
    "$proof/ordinary-backup-private.log")
[[ $remote_key =~ ^wayfindr-backups/[a-f0-9]{16}/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$ ]]
stage=archive_copy
# The ordinary local archive and offsite object use the same per-install key.
docker cp "$web:/tmp/m03-backup/$remote_key" "$proof/archive.tar.gz"
test -s "$proof/archive.tar.gz"
archive_sha=$(sha256sum "$proof/archive.tar.gz" | cut -d' ' -f1)
archive_size=$(stat -c %s "$proof/archive.tar.gz")
[[ $archive_sha =~ ^[a-f0-9]{64}$ && $archive_size -gt 1000 ]]
docker cp /root/m03-amd64/verify-offsite-backup.php "$web:/tmp/m03-verify-offsite.php"
stage=offsite_readback
docker exec -w /app/apps/server "$web" php /tmp/m03-verify-offsite.php \
    "$remote_key" "$archive_sha" "$archive_size" >"$proof/offsite-backup-verified.json"
jq -e '.offsite_exists==true and .size_and_sha256_match==true' \
    "$proof/offsite-backup-verified.json" >/dev/null
stage=archive_manifest
python3 - "$proof/archive.tar.gz" "$archive_sha" "$archive_size" <<'PY' \
    >"$proof/manual-backup-public.json"
import hashlib,json,sys,tarfile
from pathlib import Path
archive=Path(sys.argv[1]); expected=sys.argv[2]; size=int(sys.argv[3])
assert archive.stat().st_size==size
assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==expected
with tarfile.open(archive,'r:gz') as content:
    names={member.name for member in content.getmembers()}
    assert './database.sql' in names and './manifest.json' in names
    manifest_bytes=content.extractfile('./manifest.json').read()
    manifest=json.loads(manifest_bytes)
assert manifest['wayfindr_version']=='v1.7.1'
assert manifest['wayfindr_commit']=='c47a3d6f342d4ba98c11b1e7353942320b45f0ec'
assert manifest['local_attachment_disks']==['attachments']
assert manifest['external_attachment_disks']==['attachments-s3']
print(json.dumps({'schema':1,'kind':'ordinary_manual_backup','archive_sha256':expected,
                  'archive_bytes':size,'manifest_sha256':hashlib.sha256(manifest_bytes).hexdigest(),
                  'offsite_exact_bytes_verified':True,
                  'managed_protection_archive':False},sort_keys=True))
PY
trap - ERR
echo 'Ordinary post-refusal backup and exact offsite bytes verified.'
