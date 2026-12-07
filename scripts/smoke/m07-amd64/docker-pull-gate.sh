#!/usr/bin/env bash
# Hold only the published target pull in this disposable source VM. The
# enrolled helper and the original Docker binary remain byte-for-byte intact.
set -euo pipefail
umask 077

[[ $(id -u) == 0 && $(cat /root/m01-amd64/span) == conflict ]]
proof=/var/tmp/wayfindr-m01-proof
gate=/run/wayfindr-updater/m07-pull-gate
docker=/usr/bin/docker
original=/usr/local/lib/wayfindr-updater/m07-docker-original
wrapper=/root/m07-amd64/docker-pull-wrapper.sh
operation=$(cat "$proof/operator/operation-id.txt")
[[ $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]

check_held() {
    [[ -s $gate/observed-ref && ! -e $gate/release && ! -e $gate/released ]]
    [[ $(cat "$gate/observed-ref") == "$(cat "$gate/expected-ref")" ]]
    mountpoint -q "$docker"
    /usr/local/bin/wayfindr-updater status --operation "$operation" --json |
        jq -e --arg operation "$operation" '
            .active_operation == $operation and
            .operation.operation_id == $operation and
            .operation.phase == "downloading" and
            .operation.checkpoint == "target_download_intent" and
            .operation.mutation_started == false and
            .operation.protection.hold_owned == false' >/dev/null
    [[ ! -e /var/lib/wayfindr-updater/protection/$operation ]]
}

case ${1:-} in
    arm)
        [[ $# == 2 && $2 =~ ^sha256:[0-9a-f]{64}$ ]]
        [[ -f $docker && -x $docker && ! -L $docker ]]
        ! mountpoint -q "$docker"
        [[ ! -e $gate ]]
        [[ ! -e $original && ! -L $original ]]
        [[ -f $wrapper && -x $wrapper && ! -L $wrapper ]]
        # SCP stages this script as the evidence user. The published helper
        # refuses a Docker executable whose bind-mounted inode is not root-owned.
        wrapper_sha=$(sha256sum "$wrapper" | cut -d' ' -f1)
        chown --no-dereference 0:0 "$wrapper"
        chmod 0500 "$wrapper"
        [[ $(sha256sum "$wrapper" | cut -d' ' -f1) == "$wrapper_sha" ]]
        [[ $(stat -c '%u:%g:%a' "$wrapper") == 0:0:500 ]]
        install -d -m 0700 "$gate"
        # The helper executes this byte-matched copy from its existing code
        # directory; the runtime directory retains only gate control files.
        install -o 0 -g 0 -m 0500 "$docker" "$original"
        [[ $(sha256sum "$docker" | cut -d' ' -f1) == "$(sha256sum "$original" | cut -d' ' -f1)" ]]
        printf 'ghcr.io/adamgreenwell/wayfindr@%s\n' "$2" >"$gate/expected-ref"
        mount --bind "$wrapper" "$docker"
        mountpoint -q "$docker"
        # The published service uses PrivateTmp=true. Prove the gate and the
        # original Docker binary are visible in its actual mount namespace
        # before any authenticated Start can be sent.
        python3 /root/m07-amd64/verify-pull-gate.py
        printf 'M07 target-pull gate armed on disposable source guest.\n'
        ;;
    held)
        [[ $# == 1 && -d $gate ]]
        for attempt in {1..900}; do
            [[ -s $gate/observed-ref ]] && break
            sleep 0.2
        done
        if [[ ! -s $gate/observed-ref ]]; then
            # Keep helper output private. Only fixed phase and namespace codes
            # from this timeout may leave the guest through run_step.
            python3 /root/m07-amd64/diagnose-pull-gate.py
            exit 1
        fi
        check_held
        printf 'M07 published target pull held before protection.\n'
        ;;
    release)
        [[ $# == 1 && -d $gate ]]
        check_held
        for receipt in conflict-refusal.json source-roles-after_fault.json \
                native-after_fault.json support-loop-refused_source.json refused-source-wss.json; do
            [[ -s $proof/$receipt ]]
        done
        printf 'release\n' >"$gate/release"
        for attempt in {1..100}; do
            [[ -s $gate/released ]] && break
            sleep 0.1
        done
        [[ $(cat "$gate/released") == "$(cat "$gate/expected-ref")" ]]
        umount "$docker"
        ! mountpoint -q "$docker"
        original_sha=$(sha256sum "$original" | cut -d' ' -f1)
        [[ $(sha256sum "$docker" | cut -d' ' -f1) == "$original_sha" ]]
        python3 - "$proof/pull-gate.json" "$operation" "$(cat "$gate/expected-ref")" "$original_sha" <<'PY'
import json
from pathlib import Path
import sys

path = Path(sys.argv[1])
assert not path.exists()
path.write_text(json.dumps({
    'schema': 1, 'kind': 'pre_protection_pull_gate',
    'operation_id': sys.argv[2], 'target_reference': sys.argv[3],
    'original_docker_sha256': sys.argv[4],
    'pull_wait_observed': True, 'source_probes_before_release': True,
    'phase_before_release': 'downloading',
    'checkpoint_before_release': 'target_download_intent',
    'mutation_started_before_release': False,
    'release_requested': True, 'docker_binary_restored': True,
}, sort_keys=True, indent=2) + '\n')
path.chmod(0o600)
PY
        printf 'M07 target-pull gate released; original Docker binary restored.\n'
        ;;
    *)
        printf 'M07 target-pull gate action invalid.\n' >&2
        exit 2
        ;;
esac
