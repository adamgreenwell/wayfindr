#!/usr/bin/env bash
# Source on a guest after the harness has been copied and its span selected.
release_span=$(cat /root/m01-amd64/span)
[[ $release_span == patch || $release_span == minor ]]
release_values=$(jq -er --arg span "$release_span" '.[$span]' /root/m01-amd64/release-pairs.json)
release_field() { jq -er --arg field "$1" '.[$field]' <<<"$release_values"; }
source_tag=$(release_field source_tag)
source_commit=$(release_field source_commit)
source_index=$(release_field source_index)
target_tag=$(release_field target_tag)
target_commit=$(release_field target_commit)
target_index=$(release_field target_index)
target_platform=$(release_field target_amd64_manifest)
target_config=$(release_field target_amd64_config)
source_version=${source_tag#v}
target_version=${target_tag#v}
source_ref=ghcr.io/adamgreenwell/wayfindr:${source_version}@${source_index}
target_ref=ghcr.io/adamgreenwell/wayfindr:${target_version}@${target_index}
