#!/bin/bash
set -euo pipefail
umask 077

proof=/var/tmp/wayfindr-m01-proof
source /root/m01-amd64/release-config.sh
source_config=$(jq -er .config_digest "$proof/handoff/source-image.json")
trust_dir=/app/apps/server/storage/wayfindr-lab-pki
[[ $(id -u) == 0 && -s $proof/runtime.json && -s $proof/guest-ip ]]
[[ ! -e /opt/wayfindr && ! -e /etc/wayfindr-updater && -z $(docker ps -aq) ]]
curl --proto '=https' --tlsv1.2 -fsSL \
    "https://raw.githubusercontent.com/adamgreenwell/wayfindr/$source_commit/scripts/self-host/install.sh" \
    -o "$proof/install-source.sh"
printf '%s  %s\n' a5482b90df3e3ecd9a7c46e66522c7c338568fd90b3d54145863abd8dcbd9465 \
    "$proof/install-source.sh" | sha256sum -c - >/dev/null
WAYFINDR_IMAGE="$source_ref" bash "$proof/install-source.sh" --ref "$source_tag" \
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
WAYFINDR_IMAGE="$source_ref" bash "$proof/install-source.sh" --ref "$source_tag" \
    --dir /opt/wayfindr --app-url "https://$(cat "$proof/guest-ip"):8443" --behind-proxy
docker compose --env-file .env -f compose.yml ps --format json |
    jq -cs '[.[] | {Service,State,Health}]' >"$proof/source-services.json"
[[ -s "$proof/source-services.json" ]]
echo "Pinned public $source_tag restore stack started with source Caddy trust and exact AMD64/$store image."
