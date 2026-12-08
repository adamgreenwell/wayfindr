#!/usr/bin/env bash
# Source half of the AMD64 M04 host-PHP owner drill. Run as root in a fresh VM.
set -euo pipefail
umask 077
source /root/m04-amd64/host-php/common.sh

step() {
    local label=$1
    shift
    if "$@" >"$HOST_PROOF/logs/$label.log" 2>&1; then
        printf 'M04 host source passed: %s\n' "$label"
    else
        printf 'M04 host source failed: %s\n' "$label" >&2
        if [[ $label == plan_cli ]]; then
            grep -aE '^(M04_HOST_PLAN_QUOTA metadata_rate_limited|M04_METADATA_WAIT (reset_unverified|budget_available|core_reset|retry_after|retry_permitted))$' \
                "$HOST_PROOF/logs/$label.log" | tail -n 3 >&2 || true
            grep -aE '^M04_HOST_PLAN_DIAG stage=(command_exit|receipt_shape|plan_contract) exit=(0|1|2|78|126|127|other) status=(blocked|failed|identity_conflict|identity_unknown|downgrade_refused|requirements_outstanding|up_to_date|update_available|unknown) reason=(assessment_failed|asset_integrity_mismatch|history_coverage_unverifiable|identity_mismatch|malformed_digest|malformed_history|malformed_manifest|malformed_release|metadata_forbidden|metadata_http_error|metadata_missing|metadata_rate_limited|metadata_too_large|metadata_unavailable|none|other)$' \
                "$HOST_PROOF/logs/$label.log" | tail -n 1 >&2 || true
        fi
        return 1
    fi
}

plan_rate_limited() {
    [[ $1 == 1 ]] &&
        jq -e '.schema==1 and .status=="failed" and .reason=="metadata_rate_limited"' \
            "$HOST_PROOF/plan-raw.json" >/dev/null 2>&1
}

cli_plan() {
    local code=0 status
    cd "$HOST_APP" || return
    runuser -u www-data -- php8.4 artisan wayfindr:update-plan --ref=v1.7.2 --json \
        >"$HOST_PROOF/plan-raw.json" 2>"$HOST_PROOF/logs/plan-command.stderr" || code=$?
    # The published planner is read-only and uses the anonymous GitHub budget.
    # Probe that budget as the same host user only after an explicit rate limit,
    # then allow one fresh Plan. The probe itself cannot prove owner refusal.
    if plan_rate_limited "$code" && python3 /root/m04-amd64/metadata-reset.py --host-php; then
        code=0
        runuser -u www-data -- php8.4 artisan wayfindr:update-plan --ref=v1.7.2 --json \
            >"$HOST_PROOF/plan-raw.json" 2>"$HOST_PROOF/logs/plan-command.stderr" || code=$?
    fi
    if plan_rate_limited "$code"; then
        printf 'M04_HOST_PLAN_QUOTA metadata_rate_limited\n' >&2
    fi
    if ! jq -e --arg commit "$HOST_COMMIT" --argjson exit "$code" '
      .schema==1
      and ((.status=="blocked" and $exit==78)
           or (.status=="update_available" and $exit==0))
      and .source.runtime_version=="1.7.1" and .source.runtime_commit==$commit
      and .source.runtime_profile=="host" and .target.tag=="v1.7.2"
      and .installation.ownership=="host-php" and .installation.runtime_profile=="host"
      and .installation.enrolled==false and .installation.managed_update_eligible==false
      and ((.installation.managed_blockers | index("ownership_not_installer_managed")) != null)
      and ((.installation.managed_blockers | index("runtime_profile_not_image")) != null)
      and .managed.eligible==false and .managed.execution_available==false
      and .manual.guidance=="Use your host deployment command to update source, dependencies, assets, migrations, caches, and services."
      and .manual.helper_required==false and .manual.new_backup_setup_required==false
    ' "$HOST_PROOF/plan-raw.json" >/dev/null; then
        python3 /root/m04-amd64/host-plan-diagnostics.py "$HOST_PROOF/plan-raw.json" "$code" >&2 || true
        return 1
    fi
    status=$(jq -er '.status' "$HOST_PROOF/plan-raw.json") || return 1
    jq -n --arg status "$status" --argjson exit "$code" \
      '{status:$status,planner_exit:$exit,reported_owner:"host-php",
      helper_enrolled:false,managed_eligible:false,managed_execution_available:false,
      ownership_blocker_present:true,manual_guidance_verified:true}' \
        >"$HOST_PROOF/source-plan.json"
}

ordinary_backup() {
    local archive key version
    cd "$HOST_APP"
    runuser -u www-data -- php8.4 artisan wayfindr:backup --no-interaction \
        >"$HOST_PROOF/logs/ordinary-backup-private.log" 2>&1
    grep -Fxq 'Backup complete.' "$HOST_PROOF/logs/ordinary-backup-private.log"
    archive=$(sed -n 's/^Backup archive written: //p' "$HOST_PROOF/logs/ordinary-backup-private.log")
    key=$(sed -n 's/^  Offsite copy uploaded to \[backups\]: //p' "$HOST_PROOF/logs/ordinary-backup-private.log")
    version=$(sed -n 's/^  Wayfindr version: //p' "$HOST_PROOF/logs/ordinary-backup-private.log")
    [[ $archive == "$HOST_APP"/storage/app/backups/* && $version == 1.7.1 ]]
    [[ $key =~ ^[a-zA-Z0-9_./-]+$ && -s $archive ]]
    printf '%s\n' "$key" >"$HOST_PROOF/backup-key"
    tar -tzf "$archive" >/dev/null
    printf '%s\n' "$archive" >"$HOST_PROOF/archive-path"
    cd "$HOST_APP"
    runuser -u www-data -- php8.4 "$HOST_FIXTURE/verify-backup.php" "$archive" "$key" \
        >"$HOST_PROOF/source-backup.json"
    jq -e '.local_remote_bytes_equal==true and .archive_bytes>0 and
      (.archive_sha256|test("^[0-9a-f]{64}$"))' "$HOST_PROOF/source-backup.json" >/dev/null
    python3 - "$HOST_PROOF/source-backup.json" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1]); result=json.loads(path.read_text())
result.update({'ordinary_command_exit':0,'archive_version':'1.7.1'})
path.write_text(json.dumps(result,sort_keys=True)+'\n')
PY
}

make_handoff() {
    local dir=$HOST_PROOF/handoff-source
    local archive receipt
    [[ ! -e $dir ]]
    install -d -m 0700 "$dir"
    archive=$(cat "$HOST_PROOF/archive-path")
    cp "$archive" "$dir/archive.tar.gz"
    cp "$HOST_APP/.env" "$dir/source.env"
    cp /etc/caddy/Caddyfile "$dir/source-Caddyfile"
    cp /usr/local/share/ca-certificates/wayfindr-m04-lab.crt "$dir/source-root.crt"
    cp "$HOST_APP/storage/app/m01-private.json" "$dir/m01-private.json"
    receipt=$(jq -er '.erasure_receipt | select(test("^[0-9a-f-]{36}$"))' "$dir/m01-private.json")
    cp "$HOST_APP/storage/app/erasure-ledger/$receipt.json" "$dir/erasure-ledger.json"
    cp "$HOST_PROOF/seaweedfs-4.55-linux-amd64.tar.gz" "$dir/seaweedfs-4.55-linux-amd64.tar.gz"
    cp "$HOST_PROOF/operator/password.txt" "$dir/operator-password.txt"
    cp "$HOST_PROOF/source-plan.json" "$dir/source-plan.json"
    cp "$HOST_PROOF/source-backup.json" "$dir/source-backup.json"
    cp "$HOST_PROOF/backup-key" "$dir/backup-key.txt"
    for stage in before after post_erasure; do
        cp "$HOST_PROOF/native-$stage.json" "$dir/native-$stage.json"
    done
    # Freeze the private Caddy and S3 service data after post-erasure readback.
    systemctl stop caddy wayfindr-m04-s3-attachments wayfindr-m04-s3-backups
    tar -C /var/lib/caddy -czf "$dir/source-caddy-private.tar.gz" .local/share/caddy
    tar -C /var/lib/wayfindr-m04-s3-attachments -czf "$dir/attachments-s3-data.tar.gz" .
    tar -C /var/lib/wayfindr-m04-s3-backups -czf "$dir/backups-s3-data.tar.gz" .
    chmod 0600 "$dir"/*
    python3 "$HOST_HARNESS/handoff.py" pack "$dir" >"$HOST_PROOF/handoff-summary.json"
    jq -e '.handoff_files_verified>=1 and (.handoff_sha256|test("^[0-9a-f]{64}$"))' \
        "$HOST_PROOF/handoff-summary.json" >/dev/null
}

host_preflight
step packages host_packages
step public_checkout host_source_checkout
step source_env host_source_env
step postgres host_postgres
step s3_binary host_weed_binary "$HOST_PROOF/seaweedfs-4.55-linux-amd64.tar.gz"
step s3_services host_s3_services
step app_install host_app_install
step caddy host_caddy
step workers host_workers
step origin_health host_health
step fixture_scripts host_fixture_scripts
step s3_buckets runuser -u www-data -- php8.4 "$HOST_FIXTURE/ensure-s3.php"
step operator_setup python3 "$HOST_HARNESS/operator.py" setup
step synthetic_fixture host_fixture m01-fixture.php
step fixture_before python3 "$HOST_HARNESS/observe.py" before
step snapshot_before_cli python3 "$HOST_HARNESS/observe.py" host-snapshot "$HOST_PROOF/host-before-cli.json"
step plan_cli cli_plan
step snapshot_after_cli python3 "$HOST_HARNESS/observe.py" host-snapshot "$HOST_PROOF/host-after-cli.json"
cmp -s "$HOST_PROOF/host-before-cli.json" "$HOST_PROOF/host-after-cli.json"
step operator_plan python3 "$HOST_HARNESS/operator.py" refuse
step snapshot_after_operator python3 "$HOST_HARNESS/observe.py" host-snapshot "$HOST_PROOF/host-after-operator.json"
cmp -s "$HOST_PROOF/host-before-cli.json" "$HOST_PROOF/host-after-operator.json"
step fixture_after python3 "$HOST_HARNESS/observe.py" after
host_docker_absent
step ordinary_backup ordinary_backup
step synthetic_erasure host_fixture m01-erase.php after-snapshot
step fixture_post_erasure python3 "$HOST_HARNESS/observe.py" post_erasure
step private_handoff make_handoff
step bounded_receipt python3 "$HOST_HARNESS/receipt.py" source
printf 'M04 host source evidence ready; private handoff is guest-local.\n'
