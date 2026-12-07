#!/usr/bin/env bash
# Sourced after published adoption, before the separate clean Plan and Start.
set -euo pipefail

[[ $release_span == disk || $release_span == backup ]]
[[ -n $origin && -n $web ]]
m06=/root/m06-amd64
fault_work="$proof/operator-fault"
test ! -e "$fault_work"
install -d -m 0700 "$fault_work"
install -m 0600 "$proof/operator/password.txt" "$fault_work/password.txt"
install -m 0600 "$proof/operator/cookies.txt" "$fault_work/cookies.txt"

run_step m06_roles_before python3 "$m06/collect-source-roles.py" before
if [[ $release_span == backup ]]; then
    run_step m06_ordinary_backup_before bash "$m06/ordinary-backup.sh" before
fi
run_step m06_fault_plan python3 "$harness/m01-patch-operator.py" plan \
    --base "$origin" --work "$fault_work"
fault_operation=$(cat "$fault_work/operation-id.txt")

if [[ $release_span == disk ]]; then
    run_step m06_disk_fault_enable bash "$m06/disk-fault.sh" enable
else
    run_step m06_backup_fault_enable bash "$m06/backup-fault.sh" enable
fi
run_step m06_fault_start python3 "$harness/m01-patch-operator.py" start \
    --base "$origin" --work "$fault_work"
fault_start_finished_ns=$(python3 -c 'import time; print(time.monotonic_ns())')

terminal=false
for _ in {1..180}; do
    status=$(/usr/local/bin/wayfindr-updater status --operation "$fault_operation" --json)
    phase=$(jq -r '.operation.phase // ""' <<<"$status")
    if [[ $phase == failed_safe ]]; then terminal=true; break; fi
    if [[ $phase == succeeded || $phase == recovery_required || $phase == cancelled || $phase == rejected ]]; then
        printf 'M06 %s operation reached unexpected phase %s.\n' "$release_span" "$phase" >&2
        exit 1
    fi
    sleep 5
done
[[ $terminal == true ]]
if [[ $release_span == disk ]]; then
    run_step m06_disk_fault_clear bash "$m06/disk-fault.sh" clear
else
    run_step m06_backup_fault_clear bash "$m06/backup-fault.sh" clear
    run_step m06_ordinary_backup_after_fault bash "$m06/ordinary-backup.sh" after_fault
fi
run_step m06_roles_after_fault python3 "$m06/collect-source-roles.py" after_fault
run_step m06_fixture_after_fault docker exec -w /app/apps/server "$web" \
    php /tmp/m01-verify.php after_fault
run_step m06_snapshot_after_fault python3 "$harness/collect-stage.py" after_fault
run_step m06_source_support bash "$harness/run-support-loop-patch.sh" \
    refused_source "$proof/operator/password.txt" "$source_tag"
run_step m06_source_wss bash "$harness/verify-restored-wss.sh" refused_source
run_step m06_capture_fault python3 "$m06/capture-fault.py" "$release_span" "$fault_operation"
run_step m06_roles_after python3 "$m06/collect-source-roles.py" after
run_step m06_oneoff_cleanup python3 "$m06/cleanup-fault-oneoff.py" "$release_span"
run_step m06_roles_after_cleanup python3 "$m06/collect-source-roles.py" after_cleanup
# Numeric Laravel throttles share one signed-in operator bucket across Plan,
# Start, and reauthentication. Let the fault operation's minute expire before
# the separate clean Plan; neither Start is replayed on a 429.
run_step m06_clean_plan_pacing python3 "$m06/pace-clean-plan.py" "$fault_start_finished_ns"
echo "M06 $release_span failure preserved the published source; clean Plan remains separate."
