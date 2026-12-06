#!/usr/bin/env bash
# Sourced after published adoption; a separate reviewed Start must time out.
set -euo pipefail
[[ $release_span == long && -n $origin && -n $web ]]
m08=/root/m08-amd64
timeout_work="$proof/operator-timeout"
test ! -e "$timeout_work"
install -d -m 0700 "$timeout_work"
install -m 0600 "$proof/operator/password.txt" "$timeout_work/password.txt"
install -m 0600 "$proof/operator/cookies.txt" "$timeout_work/cookies.txt"

run_step m08_source_roles_before python3 "$m08/collect-source-roles.py"
run_step m08_writer_probe_init python3 "$m08/writer.py" init
run_step m08_timeout_plan python3 "$harness/m01-patch-operator.py" plan \
    --base "$origin" --work "$timeout_work"
timeout_operation=$(cat "$timeout_work/operation-id.txt")
run_step m08_timeout_writer_start python3 "$m08/writer.py" start timeout
run_step m08_timeout_start python3 "$harness/m01-patch-operator.py" start \
    --base "$origin" --work "$timeout_work"
run_step m08_timeout_held python3 "$m08/observe.py" held "$timeout_operation"
run_step m08_timeout_writer_commit python3 "$m08/writer.py" wait timeout
run_step m08_explicit_recovery /usr/local/bin/wayfindr-updater recover-apply \
    --operation "$timeout_operation"
run_step m08_timeout_recovery_wait python3 "$m08/observe.py" recovered_status "$timeout_operation"
run_step m08_fixture_after_timeout docker exec -w /app/apps/server "$web" \
    php /tmp/m01-verify.php after_fault
run_step m08_snapshot_after_timeout python3 "$harness/collect-stage.py" after_fault
run_step m08_source_support bash "$harness/run-support-loop-patch.sh" \
    refused_source "$proof/operator/password.txt" "$source_tag"
run_step m08_source_wss bash "$harness/verify-restored-wss.sh" refused_source
run_step m08_timeout_recovered python3 "$m08/observe.py" recovered "$timeout_operation"
run_step m08_timeout_oneoff_cleanup python3 "$m08/cleanup-retained-backup.py" "$timeout_operation"
echo 'M08 timed-out writer settled; explicit recovery verified the unchanged source.'
