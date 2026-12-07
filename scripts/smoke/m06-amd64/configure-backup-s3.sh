#!/usr/bin/env bash
# A separate disposable S3 endpoint for the ordinary and protective backups.
set -euo pipefail
umask 077

test "$(id -u)" -eq 0
test "$(cat /root/m01-amd64/span)" = backup
proof=/var/tmp/wayfindr-m01-proof
cd /opt/wayfindr
test -s "$proof/s3.json"
test ! -e "$proof/backup-s3.json"
! grep -q '^WAYFINDR_BACKUP_S3_' .env
gateway=$(docker network inspect wayfindr-self-hosting_default --format '{{json .IPAM.Config}}' | jq -er '.[0].Gateway')
[[ $gateway =~ ^172\.[0-9]+\.[0-9]+\.1$ ]]
secret=$(openssl rand -hex 20)
cat >>.env <<ENV
WAYFINDR_BACKUP_DISK=backups
WAYFINDR_BACKUP_S3_KEY=wayfindr-m06-backup
WAYFINDR_BACKUP_S3_SECRET=$secret
WAYFINDR_BACKUP_S3_REGION=us-east-1
WAYFINDR_BACKUP_S3_BUCKET=wayfindr-m06-backup
WAYFINDR_BACKUP_S3_ENDPOINT=http://$gateway:8334
WAYFINDR_BACKUP_S3_USE_PATH_STYLE=true
WAYFINDR_BACKUP_S3_ROOT=backups
WAYFINDR_BACKUP_S3_ACL=private
ENV
chmod 0600 .env
python3 - "$proof/backup-s3.json" "$secret" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1]); secret=sys.argv[2]
config={'identities':[{'name':'m06-backup','credentials':[
    {'accessKey':'wayfindr-m06-backup','secretKey':secret}],
    'actions':['Admin','Read','List','Tagging','Write']}]}
path.write_text(json.dumps(config)+'\n')
path.chmod(0o600)
PY
unset secret
cat >/etc/systemd/system/wayfindr-m06-backup-s3.service <<UNIT
[Unit]
Description=Disposable Wayfindr M06 ordinary backup gateway
After=wayfindr-m01-s3.service
Requires=wayfindr-m01-s3.service

[Service]
Type=simple
ExecStart=/usr/local/bin/weed s3 -filer=127.0.0.1:8888 -ip.bind=$gateway -port=8334 -config=$proof/backup-s3.json
Restart=no

[Install]
WantedBy=multi-user.target
UNIT
chmod 0644 /etc/systemd/system/wayfindr-m06-backup-s3.service
systemctl daemon-reload
systemctl enable --now wayfindr-m06-backup-s3.service
for attempt in {1..30}; do
    if bash -c "echo >/dev/tcp/$gateway/8334" 2>/dev/null; then break; fi
    sleep 1
done
systemctl is-active --quiet wayfindr-m06-backup-s3.service
docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 120 --no-deps \
    --force-recreate web queue backup-queue scheduler reverb >/dev/null
docker compose --env-file .env -f compose.yml exec -T web php -r '
    require "/app/apps/server/vendor/autoload.php";
    $app=require "/app/apps/server/bootstrap/app.php";
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    $disk=config("filesystems.disks.backups");
    if (!is_array($disk) || $disk["bucket"]!=="wayfindr-m06-backup") exit(1);
    $client=new Aws\S3\S3Client([
        "version"=>"latest", "region"=>$disk["region"],
        "endpoint"=>$disk["endpoint"], "use_path_style_endpoint"=>true,
        "credentials"=>new Aws\Credentials\Credentials($disk["key"],$disk["secret"]),
    ]);
    if (!$client->doesBucketExistV2($disk["bucket"])) {
        $client->createBucket(["Bucket"=>$disk["bucket"]]);
    }
    exit($client->doesBucketExistV2($disk["bucket"]) ? 0 : 1);
' </dev/null
# HeadBucket only proves the endpoint accepts bucket metadata. Exercise the
# published Laravel backup disk's exact stream/write/read/delete adapter before
# either ordinary or protective backup. The shared M03 library uses one fresh,
# bounded disposable object and never reads an existing backup on this path.
web=wayfindr-self-hosting-web-1
docker cp /root/m06-amd64/backup-disk-preflight.php "$web:/tmp/backup-disk-preflight.php"
docker cp /root/m06-amd64/probe-backup-s3-lib.php "$web:/tmp/probe-backup-s3-lib.php"
docker exec -u 0:0 "$web" chmod 0644 /tmp/backup-disk-preflight.php /tmp/probe-backup-s3-lib.php
if probe=$(docker exec -w /app/apps/server "$web" php /tmp/backup-disk-preflight.php "$gateway" \
    2>"$proof/backup-s3-preflight-private.log"); then
    probe_status=0
else
    probe_status=$?
fi
if [[ $probe =~ ^M06_BACKUP_S3_PREFLIGHT\ config=(match|mismatch|unknown)\ prefix=(match|mismatch|unknown)\ write=(true|false|unknown)\ exists=(present|missing|unknown)\ read=(match|mismatch|skipped)\ cleanup=(removed|left|not_needed|unknown)$ ]]; then
    printf '%s\n' "$probe"
else
    printf '%s\n' 'M06_BACKUP_S3_PREFLIGHT unavailable'
fi
test "$probe_status" -eq 0
test "$probe" = 'M06_BACKUP_S3_PREFLIGHT config=match prefix=match write=true exists=present read=match cleanup=removed'
echo 'Separate ordinary backup S3 endpoint ready.'
