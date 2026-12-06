#!/usr/bin/env bash
# Observe both exact published OCI chains without pulling or starting target.
set -euo pipefail
umask 077
source /root/m01-amd64/release-config.sh
proof=/var/tmp/wayfindr-m01-proof
store=$(cat /root/m01-amd64/store)
[[ $store == classic || $store == containerd ]]
pair=/root/m01-amd64/release-pairs.json
[[ $(git -C /opt/wayfindr-public rev-parse HEAD) == "$source_commit" ]]
git init -q /opt/wayfindr-target-public
git -C /opt/wayfindr-target-public remote add origin https://github.com/adamgreenwell/wayfindr.git
git -C /opt/wayfindr-target-public fetch -q --depth 1 origin "refs/tags/$target_tag"
[[ $(git -C /opt/wayfindr-target-public rev-parse FETCH_HEAD^{commit}) == "$target_commit" ]]

verify_one() {
  local label=$1 ref=$2 commit=$3 index=$4 manifest=$5 config=$6
  local raw="$proof/$label-index-private.json" amd64="$proof/$label-manifest-private.json"
  docker buildx imagetools inspect --raw "$ref" >"$raw"
  [[ $(sha256sum "$raw" | cut -d' ' -f1) == "${index#sha256:}" ]]
  [[ $(jq -er '[.manifests[] | select(.platform.os=="linux" and .platform.architecture=="amd64") | .digest] | unique | if length==1 then .[0] else empty end' "$raw") == "$manifest" ]]
  docker buildx imagetools inspect --raw "ghcr.io/adamgreenwell/wayfindr@$manifest" >"$amd64"
  [[ $(sha256sum "$amd64" | cut -d' ' -f1) == "${manifest#sha256:}" ]]
  [[ $(jq -er .config.digest "$amd64") == "$config" ]]
  jq -cn --arg tag "${ref#*:}" --arg commit "$commit" \
    --arg index "$index" --arg manifest "$manifest" --arg config "$config" \
    --arg store "$store" \
    '{tag:("v"+($tag|split("@")[0])),commit:$commit,architecture:"amd64",
      index_digest:$index,platform_manifest_digest:$manifest,config_digest:$config,
      image_store:$store,published_chain_verified:true}' >"$proof/$label-public.json"
}
verify_one source "$source_ref" "$source_commit" "$source_index" \
  "$(jq -r .identity.source_amd64_manifest "$pair")" \
  "$(jq -r .identity.source_amd64_config "$pair")"
verify_one target "$target_ref" "$target_commit" "$target_index" \
  "$(jq -r .identity.target_amd64_manifest "$pair")" \
  "$(jq -r .identity.target_amd64_config "$pair")"
echo 'M04 source and target public tag/index/manifest/config chains verified.'
