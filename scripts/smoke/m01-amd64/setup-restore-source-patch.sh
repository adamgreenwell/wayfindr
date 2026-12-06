#!/bin/bash
set -euo pipefail
umask 077

proof=/var/tmp/wayfindr-m01-proof
source_commit=4b9c621da22c8528173fb585d324ba4afd958f19
source_index=sha256:d7e7903b0cbfcc6e7f5c29f72cd673e73baca136c4940c049083f7aa6e2c2840
source_config=sha256:4d5f2251fc39b699bef7e870aefeb4db7bee98d76e6693394d7df5a0a4606efb
source_ref=ghcr.io/adamgreenwell/wayfindr:1.7.0@$source_index
trust_dir=/app/apps/server/storage/wayfindr-lab-pki
[[ $(id -u) == 0 && -s $proof/runtime.json && -s $proof/guest-ip ]]
[[ ! -e /opt/wayfindr && ! -e /etc/wayfindr-updater && -z $(docker ps -aq) ]]
curl --proto '=https' --tlsv1.2 -fsSL \
    "https://raw.githubusercontent.com/adamgreenwell/wayfindr/$source_commit/scripts/self-host/install.sh" \
    -o "$proof/install-v1.7.0.sh"
printf '%s  %s\n' a5482b90df3e3ecd9a7c46e66522c7c338568fd90b3d54145863abd8dcbd9465 \
    "$proof/install-v1.7.0.sh" | sha256sum -c - >/dev/null
WAYFINDR_IMAGE="$source_ref" bash "$proof/install-v1.7.0.sh" --ref v1.7.0 \
    --dir /opt/wayfindr --app-url "https://$(cat "$proof/guest-ip"):8443" --behind-proxy --no-start
cd /opt/wayfindr
printf '%s  %s\n' 0fbb264ebd52094b8cfb20866cd7382733b4e0c9775aaa7e52de7b14c7111f01 compose.yml | sha256sum -c - >/dev/null
grep -Fxq "WAYFINDR_IMAGE=$source_ref" .env
printf '\nPHP_INI_SCAN_DIR=:%s\n' "$trust_dir" >>.env
[[ -z $(docker ps -aq) ]]
docker pull --platform linux/amd64 "$source_ref" >/dev/null
store=$(cat /root/m01-amd64/store)
docker image inspect "$source_ref" | jq -e --arg digest "$source_index" --arg config "$source_config" --arg store "$store" --arg revision "$source_commit" \
    '.[0] | select(.Id==(if $store=="classic" then $config else $digest end) and .Os=="linux" and .Architecture=="amd64" and
       .Config.Labels["org.opencontainers.image.revision"]==$revision and
       (.RepoDigests | index("ghcr.io/adamgreenwell/wayfindr@"+$digest)))' >/dev/null
docker compose --env-file .env -f compose.yml run --rm --no-deps -T --entrypoint sh storage-init -ceu '
    trust_dir=/app/apps/server/storage/wayfindr-lab-pki
    mkdir -m 0755 "$trust_dir"
    cat /etc/ssl/certs/ca-certificates.crt - > "$trust_dir/ca-bundle.pem"
    printf "openssl.cafile=%s/ca-bundle.pem\ncurl.cainfo=%s/ca-bundle.pem\n" "$trust_dir" "$trust_dir" > "$trust_dir/99-wayfindr-lab-ca.ini"
    chmod 0644 "$trust_dir"/*
' </usr/local/share/ca-certificates/wayfindr-m01-lab.crt
WAYFINDR_IMAGE="$source_ref" bash "$proof/install-v1.7.0.sh" --ref v1.7.0 \
    --dir /opt/wayfindr --app-url "https://$(cat "$proof/guest-ip"):8443" --behind-proxy
docker compose --env-file .env -f compose.yml ps --format json |
    jq -cs '[.[] | {Service,State,Health}]' >"$proof/source-services.json"
[[ -s "$proof/source-services.json" ]]
echo "Pinned public v1.7.0 restore stack started with source Caddy trust and exact AMD64/$store image."
