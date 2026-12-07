#!/usr/bin/env bash
# Source on a guest after the harness has been copied and its span selected.
release_span=$(cat /root/m01-amd64/span)
[[ $release_span == patch || $release_span == minor || $release_span == skipped || $release_span == identity || $release_span == failures || $release_span == disk || $release_span == backup || $release_span == network || $release_span == restart || $release_span == long || $release_span == duplicate || $release_span == conflict || $release_span == reboot || $release_span == migration || $release_span == m14 || $release_span == m15 || $release_span == stale || $release_span == origin || $release_span == realtime ]]
release_pair=$release_span
if [[ $release_span == m15 ]]; then release_pair=minor; fi
if [[ $release_span == failures || $release_span == disk || $release_span == backup || $release_span == network || $release_span == duplicate || $release_span == conflict ]]; then release_pair=patch; fi
if [[ $release_span == restart || $release_span == long || $release_span == reboot || $release_span == migration || $release_span == m14 || $release_span == stale || $release_span == origin || $release_span == realtime ]]; then release_pair=identity; fi
release_values=$(jq -er --arg span "$release_pair" '.[$span]' /root/m01-amd64/release-pairs.json)
release_field() { jq -er --arg field "$1" '.[$field]' <<<"$release_values"; }
source_tag=$(release_field source_tag)
source_commit=$(release_field source_commit)
source_index=$(release_field source_index)
target_tag=$(release_field target_tag)
target_commit=$(release_field target_commit)
target_index=$(release_field target_index)
target_platform=$(release_field target_amd64_manifest)
target_config=$(release_field target_amd64_config)
if [[ $release_span == identity ]]; then
  recorded_conflict_commit=$(release_field recorded_conflict_commit)
fi
if [[ $release_span == skipped ]]; then
  skipped_tag=$(release_field skipped_tag)
  skipped_commit=$(release_field skipped_commit)
  skipped_index=$(release_field skipped_index)
  skipped_platform=$(release_field skipped_amd64_manifest)
  skipped_config=$(release_field skipped_amd64_config)
  skipped_ref=ghcr.io/adamgreenwell/wayfindr:${skipped_tag#v}@${skipped_index}
fi
source_version=${source_tag#v}
target_version=${target_tag#v}
source_ref=ghcr.io/adamgreenwell/wayfindr:${source_version}@${source_index}
target_ref=ghcr.io/adamgreenwell/wayfindr:${target_version}@${target_index}
