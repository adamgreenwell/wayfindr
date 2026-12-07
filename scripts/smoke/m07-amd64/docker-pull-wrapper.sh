#!/usr/bin/env bash
# Guest-only bind mount over /usr/bin/docker; all commands exec the original.
set -euo pipefail
gate=/run/wayfindr-updater/m07-pull-gate
real=/usr/local/lib/wayfindr-updater/m07-docker-original
[[ -x $real ]]

if [[ $# == 7 && $1 == --host && $2 == unix:///var/run/docker.sock &&
      $3 == --config && $4 == /etc/wayfindr-updater/docker &&
      $5 == pull && $6 == --platform=linux/amd64 &&
      $7 == "$(cat "$gate/expected-ref")" ]]; then
    [[ ! -e $gate/observed-ref ]]
    printf '%s\n' "$7" >"$gate/observed-ref"
    for attempt in {1..1500}; do
        if [[ -s $gate/release ]]; then
            printf '%s\n' "$7" >"$gate/released"
            exec "$real" "$@"
        fi
        sleep 0.2
    done
    printf 'M07 target-pull gate timed out.\n' >&2
    exit 124
fi

exec "$real" "$@"
