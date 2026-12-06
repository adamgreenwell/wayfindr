#!/usr/bin/env bash
# Confirm that the clean operation, and no earlier setup stage, pulled the target.
set -euo pipefail
umask 077

source /root/m01-amd64/release-config.sh
test "$release_span" = failures
proof=/var/tmp/wayfindr-m01-proof
test ! -e "$proof/target-image.json"
store=$(cat /root/m01-amd64/store)
[[ $store == classic || $store == containerd ]]
manifest=$(docker buildx imagetools inspect --raw "$target_ref" |
    jq -er '[.manifests[] | select(.platform.os=="linux" and .platform.architecture=="amd64") | .digest] | unique | if length==1 then .[0] else empty end')
config=$(docker buildx imagetools inspect --raw "ghcr.io/adamgreenwell/wayfindr@$manifest" |
    jq -er '.config.digest | select(test("^sha256:[0-9a-f]{64}$"))')
[[ $manifest == "$target_platform" && $config == "$target_config" ]]
docker image inspect "$target_ref" | jq -e --arg index "$target_index" \
    --arg config "$config" --arg revision "$target_commit" --arg store "$store" '
    .[0] | select(.Id == (if $store=="classic" then $config else $index end) and
      .Os == "linux" and .Architecture == "amd64" and
      .Config.Labels["org.opencontainers.image.revision"] == $revision and
      .Config.Labels["org.opencontainers.image.source"] == "https://github.com/adamgreenwell/wayfindr" and
      (.RepoDigests | index("ghcr.io/adamgreenwell/wayfindr@"+$index)))' >/dev/null
descriptor=$(docker image inspect "$target_ref" | jq -c '.[0].Descriptor // null')
if [[ $store == containerd ]]; then
    jq -e --arg index "$target_index" '.digest==$index and .mediaType=="application/vnd.oci.image.index.v1+json" and (.size|type)=="number" and .size>0' <<<"$descriptor" >/dev/null
else
    [[ $descriptor == null ]]
fi
jq -cn --arg index "$target_index" --arg manifest "$manifest" --arg config "$config" \
    --arg revision "$target_commit" --arg store "$store" --argjson descriptor "$descriptor" '
    {index_digest:$index,platform_manifest_digest:$manifest,config_digest:$config,
     local_image_id:(if $store=="classic" then $config else $index end),
     local_image_descriptor:$descriptor,platform:"linux/amd64",revision:$revision,
     store:(if $store=="classic" then "classic overlay2" else "containerd" end)}' \
    >"$proof/target-image.json"
echo 'Exact published AMD64 target first appeared after clean Start.'
