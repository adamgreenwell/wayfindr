#!/usr/bin/env bash
# Verify a normal source backup and its exact offsite bytes around the fault.
set -euo pipefail
umask 077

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

docker exec -w /app/apps/server "$web" php artisan wayfindr:backup \
    "--path=/tmp/m06-backup-$stage" >"$proof/ordinary-backup-$stage-private.log" 2>&1
grep -Fxq 'Backup complete.' "$proof/ordinary-backup-$stage-private.log"
remote_key=$(sed -n 's/^  Offsite copy uploaded to \[backups\]: //p' \
    "$proof/ordinary-backup-$stage-private.log")
[[ $remote_key =~ ^wayfindr-backups/[a-f0-9]{16}/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$ ]]
# The local archive is in the same per-install prefix as the offsite key.
docker cp "$web:/tmp/m06-backup-$stage/$remote_key" "$archive"
test -s "$archive"
archive_sha=$(sha256sum "$archive" | cut -d' ' -f1)
archive_size=$(stat -c %s "$archive")
[[ $archive_sha =~ ^[a-f0-9]{64}$ && $archive_size -gt 1000 ]]
docker cp /root/m06-amd64/verify-offsite-backup.php "$web:/tmp/m06-verify-offsite.php"
docker exec -w /app/apps/server "$web" php /tmp/m06-verify-offsite.php \
    "$remote_key" "$archive_sha" "$archive_size" \
    >"$proof/ordinary-backup-$stage-offsite-private.json"
jq -e '.offsite_exists==true and .size_and_sha256_match==true' \
    "$proof/ordinary-backup-$stage-offsite-private.json" >/dev/null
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
