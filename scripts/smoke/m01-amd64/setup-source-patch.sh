#!/bin/bash
set -euo pipefail
umask 077

proof_dir=/var/tmp/wayfindr-m01-proof
store=$(cat /root/m01-amd64/store)
[[ $store == classic || $store == containerd ]]
source /root/m01-amd64/release-config.sh
guest_ca=/usr/local/share/ca-certificates/wayfindr-m01-lab.crt
trust_dir=/app/apps/server/storage/wayfindr-lab-pki
app_url="https://$(cat "$proof_dir/guest-ip"):8443"

[[ -s $proof_dir/runtime.json && -s $guest_ca ]]
[[ -z $(docker ps -aq) && ! -e /opt/wayfindr && ! -e /etc/wayfindr-updater ]]
curl --proto '=https' --tlsv1.2 -fsSL "https://raw.githubusercontent.com/adamgreenwell/wayfindr/$source_commit/scripts/self-host/install.sh" -o "$proof_dir/install.sh"
printf '%s  %s\n' a5482b90df3e3ecd9a7c46e66522c7c338568fd90b3d54145863abd8dcbd9465 "$proof_dir/install.sh" | sha256sum -c -

WAYFINDR_IMAGE=$source_ref bash "$proof_dir/install.sh" --ref "$source_tag" --dir /opt/wayfindr --app-url "$app_url" --behind-proxy --no-start
cd /opt/wayfindr
printf '%s  %s\n' 0fbb264ebd52094b8cfb20866cd7382733b4e0c9775aaa7e52de7b14c7111f01 compose.yml | sha256sum -c -
grep -Fxq 'WAYFINDR_LOCAL_BIND=127.0.0.1:8000' .env
grep -Fxq "WAYFINDR_IMAGE=$source_ref" .env
if grep -q '^PHP_INI_SCAN_DIR=' .env; then exit 1; fi
printf '\nPHP_INI_SCAN_DIR=:%s\n' "$trust_dir" >>.env

docker pull --platform linux/amd64 "$source_ref"
if [[ $release_span == skipped ]]; then docker pull --platform linux/amd64 "$skipped_ref"; fi
if [[ $release_span != failures ]]; then
    docker pull --platform linux/amd64 "$target_ref"
fi
versions=(source target)
if [[ $release_span == skipped ]]; then versions=(source skipped target); fi
for version in "${versions[@]}"; do
    declare -n ref="${version}_ref" commit="${version}_commit"
    index="${ref##*@}"
    manifest=$(docker buildx imagetools inspect --raw "$ref" |
        jq -er '[.manifests[] | select(.platform.os=="linux" and .platform.architecture=="amd64") | .digest] | unique | if length==1 then .[0] else empty end')
    config=$(docker buildx imagetools inspect --raw "ghcr.io/adamgreenwell/wayfindr@$manifest" |
        jq -er '.config.digest | select(test("^sha256:[0-9a-f]{64}$"))')
    if [[ $version == target ]]; then [[ $manifest == "$target_platform" && $config == "$target_config" ]]; fi
    if [[ $version == source && $release_span == long ]]; then
        [[ $manifest == "$(release_field source_amd64_manifest)" && $config == "$(release_field source_amd64_config)" ]]
    fi
    if [[ $version == skipped ]]; then [[ $manifest == "$skipped_platform" && $config == "$skipped_config" ]]; fi
    if [[ $version == target && $release_span == failures ]]; then
        # M05 must start with an uncached target. The public registry descriptors
        # are checked above; local image identity is checked after clean recovery.
        if docker image inspect "$ref" >/dev/null 2>&1; then exit 1; fi
        continue
    fi
    docker image inspect "$ref" | jq -e --arg index "$index" --arg config "$config" --arg revision "$commit" --arg store "$store"         '.[0] | select(.Id == (if $store=="classic" then $config else $index end) and .Os == "linux" and .Architecture == "amd64" and
        .Config.Labels["org.opencontainers.image.revision"] == $revision and
        .Config.Labels["org.opencontainers.image.source"] == "https://github.com/adamgreenwell/wayfindr" and
        (.RepoDigests | index("ghcr.io/adamgreenwell/wayfindr@"+$index)))' >/dev/null
    descriptor=$(docker image inspect "$ref" | jq -c '.[0].Descriptor // null')
    if [[ $store == containerd ]]; then
        jq -e --arg index "$index" '.digest==$index and .mediaType=="application/vnd.oci.image.index.v1+json" and (.size|type)=="number" and .size>0' <<<"$descriptor" >/dev/null
    else
        [[ $descriptor == null ]]
    fi
    jq -cn --arg index "$index" --arg manifest "$manifest" --arg config "$config" --arg revision "$commit" --arg store "$store" --argjson descriptor "$descriptor"         '{index_digest:$index,platform_manifest_digest:$manifest,config_digest:$config,local_image_id:(if $store=="classic" then $config else $index end),local_image_descriptor:$descriptor,platform:"linux/amd64",revision:$revision,store:(if $store=="classic" then "classic overlay2" else "containerd" end)}' |
        tee "$proof_dir/$version-image.json"
done

# Use the canonical storage service to write the lab's public trust files only.
docker compose --env-file .env -f compose.yml run --rm --no-deps -T --entrypoint sh storage-init -ceu '
    trust_dir=/app/apps/server/storage/wayfindr-lab-pki
    mkdir -m 0755 "$trust_dir"
    cat /etc/ssl/certs/ca-certificates.crt - > "$trust_dir/ca-bundle.pem"
    printf "openssl.cafile=%s/ca-bundle.pem\ncurl.cainfo=%s/ca-bundle.pem\n" "$trust_dir" "$trust_dir" > "$trust_dir/99-wayfindr-lab-ca.ini"
    chmod 0644 "$trust_dir"/*
    sha256sum "$trust_dir/ca-bundle.pem"
' <"$guest_ca" | tee "$proof_dir/ca-bundle.sha256"

WAYFINDR_IMAGE=$source_ref bash "$proof_dir/install.sh" --ref "$source_tag" --dir /opt/wayfindr --app-url "$app_url" --behind-proxy
docker compose --env-file .env -f compose.yml ps --format json | jq -cs '[.[] | {Service,State,Health}]' | tee "$proof_dir/source-services.json"
