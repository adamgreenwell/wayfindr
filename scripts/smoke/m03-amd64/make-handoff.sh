#!/usr/bin/env bash
# Package the refused source's ordinary backup after visitor erasure.
set -euo pipefail
umask 077

operation=${1:-}
[[ $(id -u) == 0 && $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
test "$(cat /root/m01-amd64/span)" = identity
proof=/var/tmp/wayfindr-m01-proof
handoff="/var/tmp/wayfindr-m03-handoff-$operation"
web=wayfindr-self-hosting-web-1
test ! -e "$handoff"
test ! -e "$handoff.tar.gz"
install -d -m 0700 "$handoff"
for name in archive.tar.gz manual-backup-public.json offsite-backup-verified.json \
    source-image.json target-image.json source-projection.json identity-guidance.json \
    release-state-conflict.json source-roles-before.json source-roles-after.json \
    refused-source-wss.json \
    native-before.json native-after.json native-post_erasure.json \
    source-caddy-private-before.tar.gz seaweedfs-4.55-linux-amd64.tar.gz; do
    test -s "$proof/$name"
    cp "$proof/$name" "$handoff/$name"
done
cp "$proof/operator/identity-refusal-receipt.json" "$handoff/identity-refusal-receipt.json"
cp "$proof/operator/password.txt" "$handoff/operator-password.txt"
cp /etc/caddy/Caddyfile "$handoff/source-Caddyfile"
cp /usr/local/share/ca-certificates/wayfindr-m01-lab.crt "$handoff/source-host-root.crt"
docker cp "$web:/app/apps/server/storage/app/m01-private.json" "$handoff/m01-private.json"
receipt=$(jq -er .erasure_receipt "$handoff/m01-private.json")
[[ $receipt =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
docker cp "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json" \
    "$handoff/erasure-ledger.json"
python3 - "$handoff" /opt/wayfindr/.env <<'PY'
import base64,hashlib,json,os,sys,tarfile
from pathlib import Path
base=Path(sys.argv[1]); env=Path(sys.argv[2])
lines=dict(line.split('=',1) for line in env.read_text().splitlines()
           if '=' in line and not line.startswith('#'))
current=lines['APP_KEY']; previous=lines['APP_PREVIOUS_KEYS'].split(',')
assert current.startswith('base64:') and len(previous)==1 and previous[0].startswith('base64:')
def raw(value):
    data=base64.b64decode(value.removeprefix('base64:'),validate=True)
    assert len(data)==32
    return data
fingerprints=sorted(hashlib.sha256(raw(value)).hexdigest() for value in (current,*previous))
keys={'schema':1,'current':current,'previous':previous,'cipher':'AES-256-CBC',
      'fingerprints':fingerprints}
path=base/'keys.json'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as stream:
    json.dump(keys,stream,sort_keys=True)
    stream.write('\n')
with tarfile.open(base/'archive.tar.gz','r:gz') as archive:
    manifest=json.loads(archive.extractfile('./manifest.json').read())
assert manifest['wayfindr_version']=='v1.7.1'
assert manifest['wayfindr_commit']=='c47a3d6f342d4ba98c11b1e7353942320b45f0ec'
assert manifest['app_key_fingerprints']==fingerprints
files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in base.iterdir() if p.is_file()}
path=base/'handoff-files.json'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as stream:
    json.dump({'schema':1,'files':files},stream,sort_keys=True)
    stream.write('\n')
PY
chmod 0600 "$handoff"/*
PYTHONDONTWRITEBYTECODE=1 python3 /root/m03-amd64/check-handoff.py "$handoff" "$operation" >/dev/null
tar -C "$handoff" -czf "$handoff.tar.gz" -- .
chmod 0600 "$handoff.tar.gz"
sha256sum "$handoff.tar.gz" | cut -d' ' -f1 >"$handoff.tar.gz.sha256"
chmod 0600 "$handoff.tar.gz.sha256"
echo 'Private ordinary-backup handoff verified and packed.'
