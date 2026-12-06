#!/usr/bin/env bash
# Ordinary application backup, separate S3 copy, and source archive inspection.
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
web=wayfindr-self-hosting-web-1
owner=$(cat /root/m04-amd64/owner)
source /root/m01-amd64/release-config.sh
test -s "$public/plan.json"
test ! -e "$proof/archive.tar.gz"
docker exec -w /app/apps/server "$web" php artisan wayfindr:backup --path=/tmp/m04-backup \
  >"$proof/ordinary-backup-private.log" 2>&1
grep -Fxq 'Backup complete.' "$proof/ordinary-backup-private.log"
remote_key=$(sed -n 's/^  Offsite copy uploaded to \[backups\]: //p' \
  "$proof/ordinary-backup-private.log")
[[ $remote_key =~ ^wayfindr-backups/[a-f0-9]{16}/wayfindr-backup-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}\.tar\.gz$ ]]
# BackupService writes the local archive below its per-install prefix, which
# is also the offsite key for this ordinary backup.
docker cp "$web:/tmp/m04-backup/$remote_key" "$proof/archive.tar.gz"
archive_sha=$(sha256sum "$proof/archive.tar.gz" | cut -d' ' -f1)
archive_bytes=$(stat -c %s "$proof/archive.tar.gz")
[[ $archive_sha =~ ^[a-f0-9]{64}$ && $archive_bytes -gt 1000 ]]
docker cp /root/m03-amd64/verify-offsite-backup.php "$web:/tmp/m04-verify-offsite.php"
docker exec -w /app/apps/server "$web" php /tmp/m04-verify-offsite.php \
  "$remote_key" "$archive_sha" "$archive_bytes" >"$proof/offsite-backup-verified.json"
jq -e '.offsite_exists==true and .size_and_sha256_match==true' \
  "$proof/offsite-backup-verified.json" >/dev/null
python3 - "$proof/archive.tar.gz" "$archive_sha" "$archive_bytes" \
  "$source_tag" "$source_commit" "$owner" "$public/backup.json" <<'PY'
import hashlib,json,sys,tarfile
from pathlib import Path
archive=Path(sys.argv[1]); digest=sys.argv[2]; size=int(sys.argv[3])
tag,commit,owner=sys.argv[4:7]; out=Path(sys.argv[7])
assert archive.stat().st_size==size
with archive.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest()==digest
with tarfile.open(archive,'r:gz') as content:
    names={member.name for member in content.getmembers()}
    assert {'./database.sql','./manifest.json'} <= names
    manifest_bytes=content.extractfile('./manifest.json').read()
    manifest=json.loads(manifest_bytes)
expected=tag.removeprefix('v')+'-dev' if owner=='source-build' else tag
assert manifest['wayfindr_version']==expected
assert manifest['wayfindr_commit']==commit
assert manifest['local_attachment_disks']==['attachments']
assert manifest['external_attachment_disks']==['attachments-s3']
out.write_text(json.dumps({'ordinary_command_exit':0,'archive_sha256':digest,
    'archive_bytes':size,'archive_version':expected.removeprefix('v'),
    'local_remote_bytes_equal':True,'manifest_sha256':hashlib.sha256(manifest_bytes).hexdigest()},sort_keys=True)+'\n')
PY
echo 'M04 ordinary backup and exact offsite bytes verified.'
