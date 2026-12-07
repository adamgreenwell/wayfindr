#!/usr/bin/env bash
# Keep M05's target uncached until the deliberate failed pull and clean update.
set -euo pipefail

[[ $# == 3 ]]
span=$1
receipt=$2
ref=$3

if [[ $span == failures ]]; then
    [[ ! -e $receipt ]]
    if docker image inspect "$ref" >/dev/null 2>&1; then
        exit 1
    fi
    printf 'deferred\n'
else
    local_id=$(jq -er .local_image_id "$receipt")
    [[ $(docker image inspect "$ref" --format '{{.Id}}') == "$local_id" ]]
    printf 'ready\n'
fi
