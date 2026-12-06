#!/usr/bin/env bash
# Seal only private restore inputs; no handoff bytes enter public artifacts.
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
base=/var/tmp/wayfindr-m04-handoff
web=wayfindr-self-hosting-web-1
[[ ! -e $base && ! -e $base.tar.gz ]]
install -d -m 0700 "$base"
for name in archive.tar.gz native-before.json native-after.json native-post_erasure.json \
    source-caddy-private-before.tar.gz seaweedfs-4.55-linux-amd64.tar.gz \
    source-public.json target-public.json; do
  test -s "$proof/$name"
  cp "$proof/$name" "$base/$name"
done
cp "$public/backup.json" "$base/backup.json"
cp "$public/plan.json" "$base/plan.json"
cp "$proof/operator/password.txt" "$base/operator-password.txt"
cp /etc/caddy/Caddyfile "$base/source-Caddyfile"
cp /usr/local/share/ca-certificates/wayfindr-m01-lab.crt "$base/source-host-root.crt"
docker cp "$web:/app/apps/server/storage/app/m01-private.json" "$base/m01-private.json"
receipt=$(jq -er .erasure_receipt "$base/m01-private.json")
[[ $receipt =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
docker cp "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json" \
  "$base/erasure-ledger.json"
python3 - "$base" /opt/wayfindr/.env <<'PY'
import base64,hashlib,json,sys,tarfile
from pathlib import Path
base=Path(sys.argv[1]); env=Path(sys.argv[2])
lines=dict(line.split('=',1) for line in env.read_text().splitlines()
            if '=' in line and not line.startswith('#'))
current=lines['APP_KEY']; previous=lines['APP_PREVIOUS_KEYS'].split(',')
assert len(previous)==1
def digest(value):
    assert value.startswith('base64:')
    raw=base64.b64decode(value[7:],validate=True)
    assert len(raw)==32
    return hashlib.sha256(raw).hexdigest()
fingerprints=sorted(map(digest,(current,*previous)))
keys={'schema':1,'current':current,'previous':previous,'cipher':'AES-256-CBC',
      'fingerprints':fingerprints}
(base/'keys.json').write_text(json.dumps(keys,sort_keys=True)+'\n')
with tarfile.open(base/'archive.tar.gz','r:gz') as archive:
    manifest=json.loads(archive.extractfile('./manifest.json').read())
assert manifest['app_key_fingerprints']==fingerprints
PY
chmod 0600 "$base"/*
python3 /root/m04-amd64/check-handoff.py create "$base" >"$proof/handoff-check-private.json"
tar -C "$base" -czf "$base.tar.gz" -- .
sha256sum "$base.tar.gz" | cut -d' ' -f1 >"$base.tar.gz.sha256"
chmod 0600 "$base.tar.gz" "$base.tar.gz.sha256"
cp "$base.tar.gz.sha256" "$public/handoff.sha256"
echo 'M04 private handoff sealed and checked.'
