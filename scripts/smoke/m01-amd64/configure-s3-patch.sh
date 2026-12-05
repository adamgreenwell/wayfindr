#!/bin/bash
set -euo pipefail
umask 077

proof=/var/tmp/wayfindr-m01-proof
cd /opt/wayfindr
[[ -s "$proof/seaweedfs-4.55-linux-amd64.tar.gz" && -s "$proof/source-services.json" ]]
[[ ! -e /etc/wayfindr-updater && ! -e .updater-enrolled ]]
! grep -q '^APP_PREVIOUS_KEYS=' .env
! grep -q '^WAYFINDR_ATTACHMENT_S3_' .env
gateway=$(docker network inspect wayfindr-self-hosting_default --format '{{json .IPAM.Config}}' | jq -er '.[0].Gateway')
[[ $gateway =~ ^172\.[0-9]+\.[0-9]+\.1$ ]]
previous_key=$(openssl rand -base64 32 | tr -d '\n')
s3_secret=$(openssl rand -hex 20)
cat >>.env <<ENV
APP_PREVIOUS_KEYS=base64:$previous_key
WAYFINDR_ATTACHMENT_S3_KEY=wayfindr-m01
WAYFINDR_ATTACHMENT_S3_SECRET=$s3_secret
WAYFINDR_ATTACHMENT_S3_REGION=us-east-1
WAYFINDR_ATTACHMENT_S3_BUCKET=wayfindr-m01
WAYFINDR_ATTACHMENT_S3_ENDPOINT=http://$gateway:8333
WAYFINDR_ATTACHMENT_S3_USE_PATH_STYLE=true
WAYFINDR_ATTACHMENT_S3_ROOT=attachments
WAYFINDR_ATTACHMENT_S3_ACL=private
ENV
chmod 0600 .env
printf 'MINIO_ROOT_USER=wayfindr-m01\nMINIO_ROOT_PASSWORD=%s\n' "$s3_secret" >"$proof/s3-credentials.env"
chmod 0600 "$proof/s3-credentials.env"
python3 - "$proof/s3.json" "$s3_secret" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1]); secret=sys.argv[2]
config={'identities':[{'name':'m01-amd64','credentials':[{'accessKey':'wayfindr-m01','secretKey':secret}],
        'actions':['Admin','Read','List','Tagging','Write']}]}
path.write_text(json.dumps(config)+'\n')
path.chmod(0o600)
PY
printf '%s  %s\n' f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c "$proof/seaweedfs-4.55-linux-amd64.tar.gz" | sha256sum -c - >/dev/null
tar -C /usr/local/bin -xzf "$proof/seaweedfs-4.55-linux-amd64.tar.gz" weed
chmod 0755 /usr/local/bin/weed
install -d -m 0700 /var/lib/wayfindr-m01-s3
cat >/etc/systemd/system/wayfindr-m01-s3.service <<UNIT
[Unit]
Description=Disposable Wayfindr M01 stable-patch S3 fixture
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/local/bin/weed server -dir=/var/lib/wayfindr-m01-s3 -ip=127.0.0.1 -ip.bind=127.0.0.1 -filer -s3 -s3.ip.bind=$gateway -s3.port=8333 -s3.config=$proof/s3.json -master.volumeSizeLimitMB=128 -volume.max=8 -volume.port=8081 -master.telemetry=false
Restart=no

[Install]
WantedBy=multi-user.target
UNIT
chmod 0644 /etc/systemd/system/wayfindr-m01-s3.service
systemctl daemon-reload
systemctl enable --now wayfindr-m01-s3.service
for attempt in {1..30}; do
    if bash -c "echo >/dev/tcp/$gateway/8333" 2>/dev/null; then break; fi
    sleep 1
done
systemctl is-active --quiet wayfindr-m01-s3.service
docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 120 --no-deps --force-recreate web queue backup-queue scheduler reverb >/dev/null
web_id=$(docker compose --env-file .env -f compose.yml ps -q web)
docker exec "$web_id" php -r 'exit(strlen(getenv("APP_PREVIOUS_KEYS") ?: "")>40 && getenv("WAYFINDR_ATTACHMENT_S3_BUCKET")==="wayfindr-m01"?0:1);'
echo 'Fresh source services healthy with previous key and private signed S3 endpoint.'
