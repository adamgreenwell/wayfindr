#!/usr/bin/env bash
# Sourced by run-source.sh after published adoption and before the clean Plan.
set -euo pipefail

[[ $release_span == failures && -n $origin && -n $web ]]
m05=/root/m05-amd64

clone_operator() {
    local destination=$1
    test ! -e "$destination"
    install -d -m 0700 "$destination"
    install -m 0600 "$proof/operator/password.txt" "$destination/password.txt"
    install -m 0600 "$proof/operator/cookies.txt" "$destination/cookies.txt"
}

run_step m05_source_roles_before python3 "$m05/collect-source-roles.py" before
clone_operator "$proof/operator-metadata"
run_step m05_metadata_fault_enable bash "$m05/metadata-hosts.sh" enable
run_step m05_metadata_direct_denial bash "$m05/metadata-hosts.sh" direct
run_step m05_metadata_plan python3 "$harness/m01-patch-operator.py" metadata \
    --base "$origin" --work "$proof/operator-metadata"
metadata_operation=$(cat "$proof/operator-metadata/operation-id.txt")
run_step m05_metadata_fault_clear bash "$m05/metadata-hosts.sh" clear
run_step m05_roles_after_metadata python3 "$m05/collect-source-roles.py" after_metadata
run_step m05_metadata_source_support bash "$harness/run-support-loop-patch.sh" \
    refused_metadata "$proof/operator/password.txt" "$source_tag"
run_step m05_metadata_source_wss bash "$harness/verify-restored-wss.sh" refused_metadata
run_step m05_fixture_after_metadata docker exec -w /app/apps/server "$web" \
    php /tmp/m01-verify.php after_metadata
run_step m05_snapshot_after_metadata python3 "$harness/collect-stage.py" after_metadata
run_step m05_capture_metadata python3 "$m05/capture-fault.py" metadata "$metadata_operation"

clone_operator "$proof/operator-pull"
run_step m05_pull_plan python3 "$harness/m01-patch-operator.py" plan \
    --base "$origin" --work "$proof/operator-pull"
pull_operation=$(cat "$proof/operator-pull/operation-id.txt")
run_step m05_pull_proxy_enable bash "$m05/docker-proxy.sh" enable
run_step m05_roles_after_proxy python3 "$m05/collect-after-proxy.py"
run_step m05_direct_pull_denial bash "$m05/docker-proxy.sh" direct
# The published helper requires healthy dependencies and the complete writer
# set after Docker's proxy restart. Wait for those read-only source predicates
# while the target remains uncached; the one original Start still checks them.
m05_store=$(cat /root/m01-amd64/store)
[[ $m05_store == classic || $m05_store == containerd ]]
if [[ $m05_store == classic ]]; then
    run_step m05_source_readiness_before_start python3 "$m05/source-readiness.py"
fi
run_step m05_pull_start python3 "$harness/m01-patch-operator.py" start \
    --base "$origin" --work "$proof/operator-pull"

pull_terminal=false
for _ in {1..180}; do
    status=$(/usr/local/bin/wayfindr-updater status --operation "$pull_operation" --json)
    phase=$(jq -r '.operation.phase // ""' <<<"$status")
    if [[ $phase == failed_safe ]]; then pull_terminal=true; break; fi
    if [[ $phase == succeeded || $phase == recovery_required || $phase == cancelled || $phase == rejected ]]; then
        # Only fixed state codes leave the guest; preserve the full status there.
        python3 "$m05/terminal-diagnostic.py" <<<"$status" >&2
        exit 1
    fi
    sleep 5
done
[[ $pull_terminal == true ]]
run_step m05_target_uncached_after_failed_start bash "$m05/docker-proxy.sh" after_start "$pull_operation"
run_step m05_pull_proxy_clear bash "$m05/docker-proxy.sh" clear
run_step m05_roles_after_pull python3 "$m05/collect-after-proxy.py" after_pull
run_step m05_fixture_after_pull docker exec -w /app/apps/server "$web" \
    php /tmp/m01-verify.php after_pull
run_step m05_snapshot_after_pull python3 "$harness/collect-stage.py" after_pull
run_step m05_capture_pull python3 "$m05/capture-fault.py" pull "$pull_operation"
run_step m05_roles_after python3 "$m05/collect-source-roles.py" after
run_step m05_source_support bash "$harness/run-support-loop-patch.sh" \
    refused_source "$proof/operator/password.txt" "$source_tag"
run_step m05_source_wss bash "$harness/verify-restored-wss.sh" refused_source
echo 'M05 metadata and uncached pull refused; source remains verified for a new clean Plan.'
# Published reauthentication, Plan, and Start share the operator's 60-second
# throttle counter. Let the fault traffic expire before clean reauthentication.
run_step m05_clean_auth_window sleep 61
if [[ $m05_store == containerd ]]; then
    run_step m05_clean_metadata_budget python3 "$m05/clean-metadata-budget.py"
fi
