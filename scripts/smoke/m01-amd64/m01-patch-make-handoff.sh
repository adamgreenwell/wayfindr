#!/bin/bash
# Run as root on the SOURCE VM only after the ordinary operation has ended and
# the post-snapshot erasure has been observed. The output is private custody.
set -euo pipefail
umask 077

operation=${1:-}
suffix=${2:-}
[[ $(id -u) == 0 && $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
[[ -z $suffix || $suffix =~ ^[a-z0-9][a-z0-9-]{0,31}$ ]]
proof=/var/tmp/wayfindr-m01-proof
protection=/var/lib/wayfindr-updater/protection/$operation
handoff=/var/tmp/wayfindr-m01-patch-handoff-$operation${suffix:+-$suffix}
web=wayfindr-self-hosting-web-1
[[ ! -e $handoff && ! -e $handoff.tar.gz && ! -e $handoff.tar.gz.sha256 ]]
[[ -s $protection/archive.tar.gz && -s $protection/receipt.json && -s $protection/keys.json ]]
for stage in before after post_erasure; do
    [[ -s $proof/native-$stage.json ]]
done
[[ -s $proof/source-caddy-private-before.tar.gz && -s $proof/source-image.json ]]
[[ -s $proof/seaweedfs-4.55-linux-amd64.tar.gz ]]
[[ -s /etc/caddy/Caddyfile && -s /usr/local/share/ca-certificates/wayfindr-m01-lab.crt ]]
[[ -s /root/wayfindr-v1.7.0-distribution/scripts/self-host/protection_archive.py ]]
install -d -m 0700 "$handoff"
cp "$protection/archive.tar.gz" "$handoff/archive.tar.gz"
cp "$protection/receipt.json" "$handoff/receipt.json"
cp "$protection/keys.json" "$handoff/keys.json"
cp /root/wayfindr-v1.7.0-distribution/scripts/self-host/protection_archive.py "$handoff/protection_archive.py"
cp "$proof/source-image.json" "$handoff/source-image.json"
for stage in before after post_erasure; do
    cp "$proof/native-$stage.json" "$handoff/native-$stage.json"
done
cp "$proof/source-caddy-private-before.tar.gz" "$handoff/source-caddy-private-before.tar.gz"
cp "$proof/seaweedfs-4.55-linux-amd64.tar.gz" "$handoff/seaweedfs-4.55-linux-amd64.tar.gz"
cp "$proof/operator/password.txt" "$handoff/operator-password.txt"
cp /etc/caddy/Caddyfile "$handoff/source-Caddyfile"
cp /usr/local/share/ca-certificates/wayfindr-m01-lab.crt "$handoff/source-host-root.crt"
docker cp "$web:/app/apps/server/storage/app/m01-private.json" "$handoff/m01-private.json"
receipt=$(python3 - "$handoff/m01-private.json" <<'PY'
import json,sys,uuid
with open(sys.argv[1], encoding='utf-8') as stream:
    value=json.load(stream)
receipt=value.get('erasure_receipt')
assert isinstance(receipt,str) and str(uuid.UUID(receipt))==receipt
print(receipt)
PY
)
docker cp "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json" "$handoff/erasure-ledger.json"
chmod 0600 "$handoff"/*
python3 - "$handoff" <<'PY'
import hashlib,json,os,sys
from pathlib import Path
root=Path(sys.argv[1])
files={path.name:hashlib.sha256(path.read_bytes()).hexdigest()
       for path in root.iterdir() if path.is_file() and not path.is_symlink()}
assert len(files)==15, files.keys()
path=root/'handoff-files.json'
fd=os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
with os.fdopen(fd,'w') as stream:
    json.dump({'schema':1,'files':files},stream,sort_keys=True)
    stream.write('\n')
PY
PYTHONDONTWRITEBYTECODE=1 python3 /root/m01-amd64/m01-patch-handoff-check.py "$handoff" "$operation" >/dev/null
files=(archive.tar.gz receipt.json keys.json protection_archive.py source-image.json \
    native-before.json native-after.json native-post_erasure.json \
    source-caddy-private-before.tar.gz source-Caddyfile source-host-root.crt \
    m01-private.json erasure-ledger.json seaweedfs-4.55-linux-amd64.tar.gz \
    operator-password.txt \
    handoff-files.json)
tar -C "$handoff" -czf "$handoff.tar.gz" -- "${files[@]}"
chmod 0600 "$handoff.tar.gz"
sha256sum "$handoff.tar.gz" >"$handoff.tar.gz.sha256"
chmod 0600 "$handoff.tar.gz.sha256"
echo 'Private handoff checked and packed. Keep bundle and checksum off public artifacts.'
