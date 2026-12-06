#!/usr/bin/env bash
# Disposable guest bind mount over /usr/bin/docker. Every call runs the
# unchanged original binary; only this operation's migration call waits.
set -euo pipefail

gate=/run/wayfindr-updater/m12-migration-gate
real=/usr/local/bin/wayfindr-m12-docker-original
[[ -x $real ]]
if [[ $# -lt 5 || $1 != --host || $2 != unix:///var/run/docker.sock ||
      $3 != --config || $4 != /etc/wayfindr-updater/docker ]]; then
    exec "$real" "$@"
fi

run_count=0
name_count=0
compose_count=0
php_entrypoint_count=0
migration_command_count=0
expected=$(cat "$gate/expected-name")
operation=${expected#wayfindr-updater-migration-}
previous=''
for argument in "$@"; do
    [[ $argument == run ]] && ((run_count+=1))
    [[ $argument == compose ]] && ((compose_count+=1))
    if [[ $previous == --name && $argument == "$expected" ]]; then
        ((name_count+=1))
    fi
    if [[ $previous == --entrypoint && $argument == php ]]; then
        ((php_entrypoint_count+=1))
    fi
    previous=$argument
done
arguments=("$@")
for ((index=0; index+4<${#arguments[@]}; index++)); do
    if [[ ${arguments[index]} == web && ${arguments[index+1]} == artisan &&
          ${arguments[index+2]} == wayfindr:managed-apply &&
          ${arguments[index+3]} == "$operation" &&
          ${arguments[index+4]} == --action=migrate ]]; then
        ((migration_command_count+=1))
    fi
done

if [[ $run_count == 1 && $name_count == 1 && $compose_count == 1 &&
      $php_entrypoint_count == 1 && $migration_command_count == 1 ]]; then
    [[ ! -e $gate/observed && ! -e $gate/released ]]
    printf '%s\n' "$expected" >"$gate/observed"
    for attempt in {1..900}; do
        if [[ -s $gate/release ]]; then
            printf '%s\n' "$expected" >"$gate/released"
            exec "$real" "$@"
        fi
        sleep 0.2
    done
    printf 'M12 migration gate timed out.\n' >&2
    exit 124
fi

exec "$real" "$@"
