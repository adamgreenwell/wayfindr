#!/usr/bin/env bash
# Guest-local source half of one populated, published AMD64 M01 patch.
# All command output stays on the disposable VM; only bounded receipts leave it.
set -euo pipefail
umask 077

test "$(id -u)" -eq 0
test "$(uname -m)" = x86_64
harness=/root/m01-amd64
proof=/var/tmp/wayfindr-m01-proof
install -d -m 0700 "$proof" "$proof/logs" "$proof/operator"
origin=""

run_step() {
    local name=$1
    shift
    local log="$proof/logs/$name.log"
    test ! -e "$log"
    if "$@" >"$log" 2>&1; then
        printf 'M01 source stage passed: %s\n' "$name"
        return 0
    else
        local code=$?
    fi
    local category=unknown
    if [[ "$name" == m05_clean_metadata_budget || "$name" == m06_metadata_budget ||
          "$name" == m07_metadata_budget ]]; then category=budget_unverified
    elif grep -Eiq 'no space left on device' "$log"; then category=disk_full
    elif grep -Eiq 'connection refused|timed out' "$log"; then category=transport
    elif grep -Eiq 'permission denied|operation not permitted' "$log"; then category=permission
    elif grep -Eiq 'rate.limit|too many requests' "$log"; then category=rate_limited
    elif grep -Eiq '404|not found' "$log"; then category=not_found
    fi
    if [[ "$name" == observer_adopt || "$name" == observer_plan ]]; then
        # The published observer emits fixed refusal codes as JSON. Keep its
        # private log in the guest and expose only these non-sensitive codes.
        local observer_reason
        observer_reason=$(python3 - "$log" <<'PY'
import json
import re
import sys

allowed = {
    'published_artifacts_unavailable', 'source_identity_mismatch',
    'operation_already_active', 'helper_identity_unverified',
    'helper_provenance_unverified', 'disposable_marker_invalid',
    'observation_unavailable', 'installation_mismatch',
    'operation_mismatch', 'private_receipt_directory_required',
    'receipt_invalid', 'receipt_write_refused', 'service_identity_unknown',
}
with open(sys.argv[1], 'rb') as source:
    source.seek(0, 2)
    source.seek(max(0, source.tell() - 8192))
    lines = source.read().decode('utf-8', errors='replace').splitlines()
for line in reversed(lines):
    try:
        result = json.loads(line)
    except ValueError:
        continue
    if (isinstance(result, dict) and result.get('schema') == 1
            and result.get('qualification') is False
            and result.get('status') == 'blocked'
            and isinstance(result.get('reason'), str)
            and result['reason'] in allowed):
        if result['reason'] == 'published_artifacts_unavailable':
            gate_codes = {
                'public_url_refused', 'public_redirect_refused',
                'public_metadata_unavailable', 'public_rate_limited',
                'public_response_too_large', 'public_fetch_timeout',
                'public_artifact_not_found', 'public_metadata_invalid',
                'public_fetch_limit', 'tag_identity_invalid',
                'tag_chain_invalid', 'release_asset_invalid',
                'release_asset_missing', 'release_asset_checksum_invalid',
                'release_manifest_invalid', 'source_tree_invalid',
                'source_blob_invalid', 'helper_protocol_unpublished',
                'published_release_invalid', 'image_digest_invalid',
                'helper_not_published', 'helper_bundle_unpublished',
            }
            reasons = result.get('gate_reasons')
            if isinstance(reasons, list) and len(reasons) <= 3:
                for item in reasons:
                    if (isinstance(item, dict) and set(item) == {'role', 'code'}
                            and item['role'] in {'source', 'target', 'helper', 'pair'}
                            and item['code'] in gate_codes):
                        print(f"M01 published gate: {item['role']} {item['code']}.", file=sys.stderr)
        if result['reason'] == 'observation_unavailable':
            kind = result.get('exception_class')
            site = result.get('site')
            if (kind in {'AttributeError', 'ConnectionError', 'Exception',
                         'FileNotFoundError', 'IndexError', 'KeyError', 'OSError',
                         'PermissionError', 'RuntimeError', 'TimeoutError',
                         'TypeError', 'UnicodeError', 'ValueError'}
                    and isinstance(site, str)
                    and re.fullmatch(r'scripts/(?:smoke|self-host)/[a-z0-9_-]+\.py:[1-9][0-9]{0,5}', site)):
                print(f'M01 observer exception: {kind} at {site}.', file=sys.stderr)
        print(result['reason'])
        break
PY
        )
        if [[ -n "$observer_reason" ]]; then category=$observer_reason; fi
        if [[ "$name" == observer_plan && ${release_span:-} == long &&
              "$category" == service_identity_unknown ]]; then
            local role_diagnostics
            role_diagnostics=$(python3 /root/m08-amd64/diagnose-service-identity.py 2>/dev/null || true)
            grep -E '^M08_SERVICE_ROLE (web|queue|backup-queue|scheduler|reverb) (compose_unavailable|missing|multiple|id_malformed|inspect_unavailable|inspect_invalid|id_mismatch|project_mismatch|service_mismatch|running_invalid|image_invalid|valid_running|valid_stopped)$' \
                <<<"$role_diagnostics" >&2 || true
        fi
        if [[ "$name" == observer_plan &&
              ( ${release_span:-} == disk || ${release_span:-} == backup ) &&
              "$category" == service_identity_unknown ]]; then
            local m06_role_diagnostics
            m06_role_diagnostics=$(python3 /root/m06-amd64/diagnose-service-identity.py "$release_span" 2>/dev/null || true)
            grep -E '^M06_SERVICE_ROLE (web|queue|backup-queue|scheduler|reverb) (regular_unavailable|regular_none|regular_multiple|regular_one_source_running|regular_one_other) (oneoff_unavailable|oneoff_none|oneoff_multiple|oneoff_one_expected_backup_exited_zero|oneoff_one_expected_backup_exited_nonzero|oneoff_one_other)$' \
                <<<"$m06_role_diagnostics" >&2 || true
        fi
    fi
    if [[ "$name" == origin_preflight ]]; then
        # The full probe log remains on the guest. Export only a fixed stage
        # and exit status so a failed disposable VM can be diagnosed safely.
        grep -E '^M01_PREFLIGHT_STAGE (release_config|source_identity|host_tls|source_service_identity|source_php_tls|source_wss|target_cache_state|target_php_tls|final_receipt) exit=[1-9][0-9]{0,2}$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m05_clean_metadata_budget ]]; then
        grep -aE '^M05_CLEAN_METADATA_CONTEXT (initial|before_probe|after_probe) (lane|source_image|pull_receipts|helper_status|pull_custody|recorded_roles|running_roles|web_hosts|daemon_proxy|context_changed)$' \
            "$log" | tail -1 >&2 || true
        grep -aE '^M05_CLEAN_METADATA_BUDGET (context_unverified|first_probe_invalid|reset_wait_failed|first_low_second_invalid|first_low_second_low|budget_unverified)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m06_metadata_budget ]]; then
        # Export only the fixed gate outcome. The probe never writes raw
        # headers or counters to this log and discards curl diagnostics.
        grep -aE '^M06_METADATA_BUDGET (context_unverified|first_probe_invalid|reset_wait_failed|first_low_second_invalid|first_low_second_low|budget_unverified)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m05_source_readiness_before_start ]]; then
        # The helper's Docker observations stay private. A failed prerequisite
        # exports only one fixed phase, without any container or config data.
        grep -aE '^M05_SOURCE_READINESS (source_unverified|source_changed|fault_unverified|roles_unready|dependencies_unready|writers_unready|web_unready|observation_timeout|observation_unavailable)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m06_ordinary_backup_before || "$name" == m06_ordinary_backup_after_fault ]]; then
        # The backup command and offsite details remain in the guest log.
        grep -aE '^M06_ORDINARY_BACKUP_STAGE (inputs|backup_command|completion_marker|remote_key|archive_copy|archive_digest|offsite_probe|offsite_match|archive_manifest)$' \
            "$log" | tail -1 >&2 || true
        grep -aE '^M06_BACKUP_REASON (offsite_upload|managed_update_busy|database_dump|destination|archive|attachment|post_archive|backup_body_unclassified|backup_preflight|command_failure)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == backup_s3_start && ${release_span:-} == backup ]]; then
        grep -aE '^M06_BACKUP_S3_PREFLIGHT (config=(match|mismatch|unknown) prefix=(match|mismatch|unknown) write=(true|false|unknown) exists=(present|missing|unknown) read=(match|mismatch|skipped) cleanup=(removed|left|not_needed|unknown)|unavailable)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m07_metadata_budget ]]; then
        grep -aE '^M07_METADATA_BUDGET (context_unverified|first_probe_invalid|reset_wait_failed|first_low_second_invalid|first_low_second_low|budget_unverified)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m13_arm ]]; then
        grep -E '^M13_ARM_STAGE (inputs|source_custody|queue_gate_inputs|queue_gate_mount|helper_preflight|route_fault|receipt_write)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m13_held ]]; then
        # Keep the traceback on the guest. Export only fixed stage, status
        # outcome, exception-class, and queue-gate-state codes.
        grep -E '^M13_HELD_STAGE (inputs|status_poll|operation_state|protection_custody|migration_state|target_roles|fault_state|route_refusal|fixture|receipt_write)$' \
            "$log" | tail -1 >&2 || true
        grep -E '^M13_HELD_DIAG reason=(status_call_error|status_shape_error|terminal_succeeded|terminal_failed_safe|terminal_cancelled|terminal_rejected|held_timeout|unexpected) class=(AssertionError|CalledProcessError|FileNotFoundError|JSONDecodeError|KeyError|OSError|RuntimeError|TimeoutExpired|TypeError|ValueError|Other) gate=(absent|armed|intent|stopped)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == operator_plan || "$name" == m08_timeout_plan ||
          "$name" == m05_metadata_plan || "$name" == m05_pull_plan ||
          "$name" == m15_old_plan ]]; then
        # Only a fixed, whitelisted state tuple may leave the guest log.
        local plan_state plan_step plan_http
        plan_state=$(grep -E '^M01_PLAN_STATE (accepted|preparing|blocked|reconciliation_required|unknown)/(accepted|prepare_started|plan_reported|unknown)/(prepare_failed|prepare_timeout|prepare_unavailable|prepare_output_invalid|prerequisites_unmet|identity_unverified|no_update_required|configuration_changed|execution_not_available|reconciliation_required|interrupted_prepare|other)$' "$log" | tail -1 || true)
        if [[ -n "$plan_state" ]]; then
            printf '%s\n' "$plan_state" >&2
            category=plan_unsettled
        fi
        plan_step=$(grep -E '^M01_PLAN_STEP (workdir|csrf|reauthenticate|capabilities|submit|settle|review)$' "$log" | tail -1 || true)
        if [[ -n "$plan_step" ]]; then printf '%s\n' "$plan_step" >&2; fi
        plan_http=$(grep -E '^M01_PLAN_HTTP (console|reauthenticate|capabilities|submit|status|review)/(400|401|403|404|409|419|422|429|500|502|503|504|other)/(installation_ineligible|managed_update_busy|metadata_rate_limited|metadata_unavailable|operation_already_active|reauthentication_required|plan_not_ready|identity_unverified|configuration_changed|execution_not_available|other)$' "$log" | tail -1 || true)
        if [[ -n "$plan_http" ]]; then
            printf '%s\n' "$plan_http" >&2
            category=plan_http_refused
        fi
        if [[ "$name" == m05_pull_plan && ${release_span:-} == failures &&
              $(cat /root/m01-amd64/store) == containerd ]]; then
            python3 /root/m05-amd64/plan_failure.py filter "$log" 2>/dev/null || true
        fi
        if [[ "$name" == operator_plan && ${release_span:-} == m15 &&
              $(cat /root/m01-amd64/store) == containerd ]]; then
            # Keep the newer Plan and old journal private; export one fixed code.
            python3 /root/m15-amd64/plan_failure.py filter "$log" 2>/dev/null || true
        fi
        if [[ "$name" == m15_old_plan && ${WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC:-} == 1 ]]; then
            python3 /root/m15-amd64/plan_failure.py filter-old "$log" 2>/dev/null || true
        fi
        if [[ "$name" == operator_plan &&
              ( ${release_span:-} == stale || ${release_span:-} == origin ||
                ${release_span:-} == realtime ) ]]; then
            # A failed M13 preparation may hide the public-metadata reason.
            # The guest classifier checks operation custody around one
            # read-only published CLI Plan; only its fixed code leaves here.
            python3 /root/m13-amd64/plan_failure.py filter "$log" 2>/dev/null || true
        fi
        if [[ "$name" == operator_plan && ${release_span:-} == m14 ]]; then
            # The same guarded read-only classifier emits an M14-only code.
            python3 /root/m01-amd64/plan_failure.py filter-m14 "$log" 2>/dev/null || true
        fi
    fi
    if [[ "$name" == operator_start || "$name" == m06_fault_start ]]; then
        # The request ID, URL, body, and private response remain on the guest.
        # These fixed codes distinguish a local route throttle from public
        # release metadata refusal without replaying an ambiguous Start.
        grep -E '^M01_START_STEP (console|reauthenticate|review|submit|settle)$' \
            "$log" | tail -1 >&2 || true
        grep -E '^M01_START_HTTP (console|reauthenticate|review|submit)/(400|401|403|404|409|419|422|429|500|502|503|504|other)/(installation_ineligible|managed_update_busy|metadata_rate_limited|metadata_unavailable|operation_already_active|reauthentication_required|plan_not_ready|stale_plan|identity_unverified|configuration_changed|execution_not_available|other)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m05_roles_after_proxy || "$name" == m05_roles_after_pull ]]; then
        # The strict role assertion still fails. A read-only guest probe emits
        # only fixed role and Docker live-restore states for the next replay.
        local role_diagnostics
        role_diagnostics=$(python3 /root/m05-amd64/diagnose-source-roles.py 2>/dev/null || true)
        grep -E '^M05_DOCKER_LIVE_RESTORE (enabled|disabled|unavailable|invalid)$' \
            <<<"$role_diagnostics" | head -1 >&2 || true
        if grep -E '^M05_ROLE_DIAG role=(all|web|queue|backup-queue|scheduler|reverb) reason=(reference_unavailable|diagnostic_unavailable|compose_unavailable|missing|id_malformed|id_changed|inspect_unavailable|inspect_invalid|image_mismatch|stopped|pid_invalid|process_unavailable|process_mismatch|valid_running)$' \
            <<<"$role_diagnostics" | head -6 >&2; then
            category=source_roles_unverified
        fi
    fi
    if [[ "$name" == m10_early_restarts ]]; then
        # The private controller log may include operation IDs and subprocess
        # detail. Let its own fixed-code filters emit bounded Plan and stage reasons.
        local early_diagnostic plan_diagnostics
        plan_diagnostics=$(python3 /root/m10-amd64/diagnostics.py filter-plan "$log" 2>/dev/null || true)
        if [[ -n "$plan_diagnostics" ]]; then
            printf '%s\n' "$plan_diagnostics" >&2
        fi
        early_diagnostic=$(python3 /root/m10-amd64/diagnostics.py filter "$log" 2>/dev/null || true)
        if [[ -n "$early_diagnostic" ]]; then
            printf '%s\n' "$early_diagnostic" >&2
            category=m10_early_failure
        fi
    fi
    if [[ "$name" == m10_oneoff_cleanup ]]; then
        grep -E '^M10_ONEOFF_CLEANUP_REASON (proof_unavailable|operation_changed|oneoff_unverified|backup_oneoff_unverified|archive_custody_unverified|source_roles_unverified|other_oneoff_present|remove_unverified|source_data_unverified|early_receipt_changed|unexpected)$' \
            "$log" | tail -1 >&2 || true
        category=m10_oneoff_cleanup_unverified
    fi
    if [[ "$name" == m07_arm_pull ]]; then
        # The preflight itself sees the full private namespace result. Only
        # its fixed reason is allowed into the public workflow log.
        local gate_preflight
        gate_preflight=$(grep -E '^M07_GATE_PREFLIGHT (gate_directory|expected_ref|original_binary|helper_pid|helper_expected_ref|helper_docker_wrapper|helper_original_binary|helper_gate_writable|helper_original_exec|helper_wrapper_exec|probe_unavailable)$' "$log" | tail -1 || true)
        if [[ -n "$gate_preflight" ]]; then
            printf '%s\n' "$gate_preflight" >&2
            category=pull_gate_preflight
        fi
    fi
    if [[ "$name" == m07_pull_held ]]; then
        local gate_diagnostic
        gate_diagnostic=$(grep -E '^M07_PULL_GATE_DIAG observed=(present|absent) host_docker=(wrapper|original|other|unmounted|unavailable) helper_docker=(wrapper|original|other|unmounted|unavailable) helper_gate=(visible|hidden|unavailable) phase=(downloading|succeeded|failed_safe|blocked|other|unavailable) checkpoint=(target_download_intent|serving_verified|other|unavailable) error=(none|download_failed|source_changed|other|unavailable)$' "$log" | tail -1 || true)
        if [[ -n "$gate_diagnostic" ]]; then
            printf '%s\n' "$gate_diagnostic" >&2
            if [[ $gate_diagnostic == *'observed=absent '* ]]; then
                category=pull_not_observed
            else
                category=pull_gate_unheld
            fi
        fi
    fi
    if [[ "$name" == m07_final_requests ]]; then
        grep -aE '^M07_FINAL_STAGE (inputs|initial_status|start_replay|terminal_status|terminal_proof|history|archive|receipt)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == identity_guidance ]]; then
        grep -E '^M03_PLAN_DIAG (exit=[0-9]{1,3} status=(failed|identity_conflict|other|unreadable) reason=[a-z_]{1,60}|shape( status=(true|false) runtime=(true|false) recorded=(true|false) target=(true|false) managed=(true|false) blockers=(true|false) manual=(true|false)| unreadable))$' "$log" | tail -1 >&2 || true
        grep -E '^M03_PLAN_IDENTITY version=[0-9A-Za-z.+-]{1,40} commit=([0-9a-fA-F]{40}|unknown)$' "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == backup_s3_start || "$name" == ordinary_backup ]]; then
        grep -E '^M03_BACKUP_S3_PROBE mode=(preflight|failed) config=(match|mismatch|unknown) archive=(not_checked|local_missing|remote_missing|remote_size_match|remote_size_mismatch|unknown) write=(true|false|unknown) exists=(present|missing|unknown) read=(match|mismatch|skipped) cleanup=(removed|left|not_needed|unknown)$' "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == ordinary_backup ]]; then
        grep -E '^M03_BACKUP_STAGE (refusal|backup_command|success_marker|remote_key|archive_copy|offsite_readback|archive_manifest) failed \([0-9]{1,3}\)$' "$log" | tail -1 >&2 || true
        grep -E '^M03_BACKUP_REASON (offsite_upload|managed_update_busy|database_dump|destination|archive|attachment|post_archive|backup_body_unclassified|backup_preflight|command_failure)$' "$log" | tail -1 >&2 || true
        grep -E '^M03_BACKUP_DETAIL cause=(partial_upload|incomplete_upload|local_archive_open|bucket_missing|authorization|name_resolution|connection_refused|transport_timeout|server_response|client_response|unclassified) gateway=(active|inactive|unknown) tcp=(reachable|unreachable|unknown)$' "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m08_final ]]; then
        grep -E '^M08_FINAL_REASON (status|operation_state|apply|protection|gate_release|writer_order|archive_files|backup_state|backup_order|timeout_history|writer_rows|fixture|projection|receipt_write)$' "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m14_http_pre_plan || "$name" == m14_http_refusals ]]; then
        # The failed HTTP body and traceback stay guest-local. Export one
        # strictly bounded case, check, status category, and setup class.
        grep -E '^M14_HTTP_DIAG case=(source_state|csrf|guest_status|no_reauthentication|missing_csrf|wrong_password|forbidden_plan_field|forbidden_actor|final_state|receipt|post_state|reauthenticate_before_refusals|post_refusals|stale_plan|forbidden_start_command|forbidden_start_path|forbidden_start_image|forbidden_start_force|forbidden_start_actor|missing_start_csrf|cross_operation_request_id|role_off|wrong_role|role_on|mfa_on|mfa_required|mfa_off|proof_cleared|reauthenticate_before_expiry|naturally_expired_reauthentication|post_final_state|post_receipt) check=(setup|transport|status|body|reason|redirect|redaction|cache) expected=(none|200|302|401|403|409|419|422|428) actual=(none|other|[1-5][0-9]{2})$' \
            "$log" | tail -1 >&2 || true
        grep -E '^M14_CSRF_SETUP phase=(request|open|read|cookie_save|cookie_mode|body_limit|token_parse|other) exception=(AssertionError|AttributeError|FileNotFoundError|OSError|PermissionError|RuntimeError|TypeError|ValueError|Other)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m08_timeout_held ]]; then
        grep -E '^M08_HELD_REASON (status_poll|unexpected_terminal|checkpoint_timeout|operation_state|protection|apply|active_operation|source_roles|gate_marker|archive_absent|backup_state|writer_probe|writer_active|http_fence|receipt_write)$' "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m12_interrupted_migration ]]; then
        # The traceback and Docker output stay on the guest. Export one fixed
        # stage/reason pair after this step has already failed.
        grep -E '^M12_DIAG stage=(preflight|postgres_probe|gate_arm|operator_start|gate_wait|held_state|archive_intent|relation_lock|oneoff_wait|helper_interrupt|post_interrupt|cleanup|migration_settle|explicit_recovery|final_receipt) reason=(operation_identity|published_pair_identity|postgres_identity|docker_gate_preflight|docker_already_mounted|docker_copy_ownership|docker_copy_mismatch|docker_gate_not_mounted|helper_pid_invalid|helper_docker_visibility_unverified|helper_gate_restart_failed|helper_docker_gate_not_visible|migration_call_not_observed|migration_call_not_held|command_failed_docker|command_failed_mount|command_failed_mountpoint|command_failed_nsenter|command_failed_systemctl|command_failed_python3|command_failed_umount|command_timeout|unexpected_error|other)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m06_capture_fault ]]; then
        grep -E '^M06_CAPTURE_STAGE (inputs|proof_inputs|source_roles|source_snapshot|support_wss|fault_injection|ordinary_backups|operation_status|operation_identity|protection|apply|start_receipt|receipt_write)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m05_capture_metadata || "$name" == m05_capture_pull ]]; then
        grep -E '^M05_CAPTURE_STAGE (inputs|source_snapshot|source_roles|operation_status|operation_identity|archive_absent|metadata_denial|start_receipt|pull_denial|pull_generation|pull_operation|protection|apply|receipt_write) exception=(AssertionError|AttributeError|CalledProcessError|FileNotFoundError|JSONDecodeError|KeyError|OSError|PermissionError|TimeoutExpired|TypeError|ValueError|Other)$' \
            "$log" | tail -1 >&2 || true
    fi
    if [[ "$name" == m10_metadata_budget ]]; then category=budget_unverified; fi
    printf 'M01 source stage failed: %s (%s, exit %s).\n' "$name" "$category" "$code" >&2
    return "$code"
}

if [[ ${1:-} == resume ]]; then
    [[ $(cat "$harness/span") == reboot ]]
    source "$harness/release-config.sh"
    origin="https://$(cat "$proof/guest-ip"):8443"
    web=wayfindr-self-hosting-web-1
    operation=$(cat "$proof/operator/operation-id.txt")
    run_step m11_reboot_recovery python3 /root/m11-amd64/reboot.py recover "$operation"
else
run_step runtime bash "$harness/setup-runtime-classic.sh"
source "$harness/release-config.sh"
origin="https://$(cat "$proof/guest-ip"):8443"
run_step source_install bash "$harness/setup-source-patch.sh"
run_step s3_binary bash "$harness/download-s3.sh"
run_step s3_start bash "$harness/configure-s3-patch.sh"
if [[ $release_span == identity ]]; then
    run_step backup_s3_start bash /root/m03-amd64/configure-backup-s3.sh
elif [[ $release_span == backup ]]; then
    run_step backup_s3_start bash /root/m06-amd64/configure-backup-s3.sh
fi
run_step origin_preflight bash "$harness/verify-preflight-patch.sh"
run_step helper_enrollment bash "$harness/provision-helper.sh"
helper_args=(--helper-release "$source_tag")
if [[ $release_span == skipped || $release_span == identity || $release_span == restart || $release_span == long || $release_span == reboot || $release_span == migration || $release_span == m14 || $release_span == stale || $release_span == origin || $release_span == realtime ]]; then
    run_step helper_upgrade bash "$harness/upgrade-helper-skipped.sh"
    helper_args=(--helper-release "$target_tag" --helper-upgrade-transaction "$(cat "$proof/helper-upgrade-transaction")")
fi
run_step operator_setup python3 "$harness/m01-patch-operator.py" setup --base "$origin" --work "$proof/operator"
if [[ $release_span != m15 ]]; then
    run_step enrolled_source bash "$harness/verify-enrolled-patch.sh"
fi

web=wayfindr-self-hosting-web-1
for script in m01-fixture.php m01-verify.php m01-erase.php m01-snapshot.php; do
    run_step "copy_${script%.php}" docker cp "$harness/$script" "$web:/tmp/$script"
done
run_step fixture_create docker exec -w /app/apps/server "$web" php /tmp/m01-fixture.php
run_step fixture_before docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php before
if [[ $release_span == m14 ]]; then
    run_step m14_policy_copy docker cp /root/m14-amd64/policy.php "$web:/tmp/m14-policy.php"
    run_step m14_foreign_setup docker exec -w /app/apps/server "$web" php /tmp/m14-policy.php foreign_setup
fi
run_step source_caddy_custody tar -C /var/lib/caddy -czf "$proof/source-caddy-private-before.tar.gz" .local/share/caddy
run_step snapshot_before python3 "$harness/collect-stage.py" before
if [[ $release_span == m14 ]]; then
    run_step m14_roles_before python3 /root/m14-amd64/collect-source-roles.py before
    run_step m14_http_pre_plan python3 /root/m14-amd64/operator-probe.py pre_plan --base "$origin"
fi
if [[ $release_span == skipped ]]; then
    run_step skipped_publication python3 "$harness/verify-skipped-published.py"
fi
if [[ $release_span == m15 ]]; then
    # A real, pre-Start Plan leaves a durable blocked record without applying
    # or interrupting the source. A separate session keeps the later Start's
    # request identity independent of this old-helper journal record.
    install -d -m 0700 "$proof/operator-old"
    install -m 0600 "$proof/operator/password.txt" "$proof/operator-old/password.txt"
    install -m 0600 "$proof/operator/cookies.txt" "$proof/operator-old/cookies.txt"
    run_step m15_old_plan python3 "$harness/m01-patch-operator.py" plan --base "$origin" --work "$proof/operator-old"
    run_step m15_old_journal_before python3 /root/m15-amd64/journal.py before --base "$origin"
    run_step helper_upgrade bash "$harness/upgrade-helper-skipped.sh"
    run_step m15_old_journal_after python3 /root/m15-amd64/journal.py after --base "$origin"
    run_step m15_fixture_after_upgrade docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php after_fault
    run_step m15_snapshot_after_upgrade python3 "$harness/collect-stage.py" after_fault
    run_step enrolled_source bash "$harness/verify-enrolled-patch.sh"
    helper_args=(--helper-release v1.7.2 --helper-upgrade-transaction "$(cat "$proof/helper-upgrade-transaction")")
fi

installation_id=$(cat /opt/wayfindr/.updater-enrolled)
run_step observer_adopt python3 "$harness/observer-diagnostic.py" adopt --installation-id "$installation_id" \
    --source "$source_tag" --target "$target_tag" "${helper_args[@]}" --ack-disposable
if [[ $release_span == disk || $release_span == backup ]]; then
    # Adoption removes the scoped token. Check the same guest's anonymous core
    # budget before either M06 Plan; the published planner still verifies all
    # release metadata itself and no Start is retried after an unknown outcome.
    run_step m06_metadata_budget python3 /root/m06-amd64/metadata-budget.py
fi
if [[ $release_span == conflict ]]; then
    # The published planner uses this web container's anonymous core bucket.
    # Verify a bounded reserve before the first M07 Plan or Start; neither
    # request is retried when its outcome is refused or unknown.
    run_step m07_metadata_budget python3 /root/m07-amd64/metadata-budget.py
fi
if [[ $release_span == m15 ]]; then
    run_step m15_helper_provenance python3 /root/m15-amd64/helper-proof.py
fi
if [[ $release_span == restart ]]; then
    # Adoption removes the scoped token. Probe anonymous GitHub core quota
    # from the web container before the first of M10's three Plans.
    run_step m10_metadata_budget python3 /root/m10-amd64/metadata-budget.py
    run_step m10_early_restarts python3 /root/m10-amd64/run-restarts.py early
    run_step m10_oneoff_cleanup python3 /root/m10-amd64/run-restarts.py cleanup
fi
if [[ $release_span == failures ]]; then
    source /root/m05-amd64/run-faults.sh
elif [[ $release_span == disk || $release_span == backup ]]; then
    source /root/m06-amd64/run-fault.sh
elif [[ $release_span == long ]]; then
    source /root/m08-amd64/run-timeout.sh
elif [[ $release_span == duplicate || $release_span == conflict ]]; then
    run_step m07_roles_before python3 /root/m07-amd64/collect-source-roles.py before
    if [[ $release_span == duplicate ]]; then
        install -d -m 0700 "$proof/operator-cancel"
        install -m 0600 "$proof/operator/password.txt" "$proof/operator-cancel/password.txt"
        install -m 0600 "$proof/operator/cookies.txt" "$proof/operator-cancel/cookies.txt"
        run_step m07_cancelled_requests python3 /root/m07-amd64/operator-requests.py cancelled \
            --base "$origin" --kind duplicate
        run_step m07_roles_after_refusal python3 /root/m07-amd64/collect-source-roles.py after_fault
        run_step m07_fixture_after_refusal docker exec -w /app/apps/server "$web" \
            php /tmp/m01-verify.php after_fault
        run_step m07_snapshot_after_refusal python3 "$harness/collect-stage.py" after_fault
        run_step m07_source_support bash "$harness/run-support-loop-patch.sh" \
            refused_source "$proof/operator/password.txt" "$source_tag"
        run_step m07_source_wss bash "$harness/verify-restored-wss.sh" refused_source
    fi
fi
if [[ $release_span == identity ]]; then
    run_step source_roles_before python3 /root/m03-amd64/collect-source-roles.py before
    run_step copy_identity_fault docker cp /root/m03-amd64/record-identity-conflict.php "$web:/tmp/m03-record-conflict.php"
    run_step identity_fault docker exec -u 0:0 -w /app/apps/server "$web" php /tmp/m03-record-conflict.php \
        "$source_commit" "$recorded_conflict_commit"
    # The bounded fault receipt is recorded separately from the step log.
    cp "$proof/logs/identity_fault.log" "$proof/release-state-conflict.json"
    run_step identity_guidance bash /root/m03-amd64/verify-plan-guidance.sh
fi
run_step operator_plan python3 "$harness/m01-patch-operator.py" plan --base "$origin" --work "$proof/operator"
operation=$(cat "$proof/operator/operation-id.txt")
if [[ $release_span == identity ]]; then
    run_step source_roles_after python3 /root/m03-amd64/collect-source-roles.py after
    run_step identity_source python3 /root/m03-amd64/verify-refused-source.py "$operation"
    run_step fixture_after docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php after
    run_step support_loop bash "$harness/run-support-loop-patch.sh" refused_source "$proof/operator/password.txt" "$source_tag"
    run_step refused_wss bash "$harness/verify-restored-wss.sh" refused_source
    run_step snapshot_after python3 "$harness/collect-stage.py" after
    run_step ordinary_backup bash /root/m03-amd64/ordinary-backup.sh
    run_step erase_victim docker exec -w /app/apps/server "$web" php /tmp/m01-erase.php after-snapshot
    run_step fixture_post_erasure docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php post_erasure
    run_step snapshot_post_erasure python3 "$harness/collect-stage.py" post_erasure
    run_step private_handoff bash /root/m03-amd64/make-handoff.sh "$operation"
    echo 'M03 refused source complete; ordinary backup handoff remains private.'
    exit 0
fi
# The published observer requires a root-owned, non-writable ancestor chain;
# /var/tmp is writable by others and the copied harness may retain its owner.
run_step observer_plan python3 "$harness/observer-diagnostic.py" snapshot --installation-id "$installation_id" \
    --operation "$operation" --output /root/m01-observer-plan-private.json
run_step copy_observer_plan cp /root/m01-observer-plan-private.json "$proof/observer-plan-private.json"
if [[ $release_span == migration ]]; then
    run_step m12_interrupted_migration python3 /root/m12-amd64/run-interrupted.py
elif [[ $release_span == restart ]]; then
    run_step m10_migration_restart python3 /root/m10-amd64/run-restarts.py migration
else
    if [[ $release_span == m14 ]]; then
        run_step m14_http_refusals python3 /root/m14-amd64/operator-probe.py post_plan --base "$origin"
        run_step m14_socket_refusals python3 /root/m14-amd64/socket-probe.py
        run_step m14_roles_after_refusals python3 /root/m14-amd64/collect-source-roles.py after_fault
        run_step m14_fixture_after_refusals docker exec -w /app/apps/server "$web" \
            php /tmp/m01-verify.php after_fault
        run_step m14_snapshot_after_refusals python3 "$harness/collect-stage.py" after_fault
        run_step m14_support_before_start bash "$harness/run-support-loop-patch.sh" \
            refused_source "$proof/operator/password.txt" "$source_tag"
        run_step m14_wss_before_start bash "$harness/verify-restored-wss.sh" refused_source
        run_step m14_browser_auth_before_start python3 /root/m14-amd64/browser-auth.py \
            before_start --base "$origin"
    fi
    if [[ $release_span == long ]]; then
        run_step m08_settled_writer_start python3 /root/m08-amd64/writer.py start settled
    fi
    if [[ $release_span == duplicate ]]; then
        run_step m07_replay_plan python3 /root/m07-amd64/operator-requests.py replay_plan \
            --base "$origin" --kind duplicate
    elif [[ $release_span == conflict ]]; then
        run_step m07_arm_conflict python3 /root/m07-amd64/operator-requests.py arm_conflict \
            --base "$origin" --kind conflict
        run_step m07_arm_pull bash /root/m07-amd64/docker-pull-gate.sh arm "$target_index"
    fi
    if [[ $release_span == reboot ]]; then
        python3 /root/m11-amd64/reboot.py watch "$operation" >"$proof/logs/m11_watch.log" 2>&1 &
        watcher=$!
        trap 'kill "$watcher" 2>/dev/null || true' EXIT
    fi
    if [[ $release_span == stale || $release_span == origin || $release_span == realtime ]]; then
        run_step m13_arm python3 /root/m13-amd64/fault.py arm "$operation" "$release_span"
    fi
    if [[ $release_span == network ]]; then
        run_step browser_disconnect python3 /root/m09-amd64/browser-network.py disconnect --base "$origin" --work "$proof/operator"
    else
        run_step operator_start python3 "$harness/m01-patch-operator.py" start --base "$origin" --work "$proof/operator"
    fi
    if [[ $release_span == stale || $release_span == origin || $release_span == realtime ]]; then
        run_step m13_held python3 /root/m13-amd64/fault.py held "$operation" "$release_span"
        run_step m13_repair python3 /root/m13-amd64/fault.py repair "$operation" "$release_span"
        run_step m13_recover /usr/local/bin/wayfindr-updater recover-apply --operation "$operation"
    fi
    if [[ $release_span == reboot ]]; then
        if ! wait "$watcher"; then
            echo 'M11 checkpoint watcher failed; private guest log retained.' >&2
            exit 1
        fi
        trap - EXIT
        test -s "$proof/m11-before-reboot.json"
        echo 'M11 source paused at target restart intent; host reboot required.'
        exit 0
    fi
    if [[ $release_span == long ]]; then
        run_step m08_settled_drained python3 /root/m08-amd64/observe.py drained "$operation"
        run_step m08_settled_writer_commit python3 /root/m08-amd64/writer.py wait settled
    fi
    if [[ $release_span == conflict ]]; then
        run_step m07_pull_held bash /root/m07-amd64/docker-pull-gate.sh held
        run_step m07_conflict python3 /root/m07-amd64/operator-requests.py conflict \
            --base "$origin" --kind conflict
        run_step m07_roles_after_refusal python3 /root/m07-amd64/collect-source-roles.py after_fault
        run_step m07_fixture_after_refusal docker exec -w /app/apps/server "$web" \
            php /tmp/m01-verify.php after_fault
        run_step m07_snapshot_after_refusal python3 "$harness/collect-stage.py" after_fault
        run_step m07_source_support bash "$harness/run-support-loop-patch.sh" \
            refused_source "$proof/operator/password.txt" "$source_tag"
        run_step m07_source_wss bash "$harness/verify-restored-wss.sh" refused_source
        run_step m07_release_pull bash /root/m07-amd64/docker-pull-gate.sh release
    fi
fi
fi
terminal=false
for attempt in {1..180}; do
    status=$(/usr/local/bin/wayfindr-updater status --operation "$operation" --json)
    phase=$(jq -r '.operation.phase // ""' <<<"$status")
    if [[ "$phase" == succeeded ]]; then terminal=true; break; fi
    if [[ "$phase" == failed_safe || "$phase" == recovery_required || "$phase" == cancelled ]]; then
        if [[ $release_span == disk || $release_span == backup ]]; then
            # The status was already fetched for this operation. Only the
            # classifier's fixed codes leave the disposable guest. If the
            # optional probe fails, preserve the original terminal marker.
            if m06_diagnostic=$(python3 /root/m06-amd64/clean-terminal-diagnostic.py \
                "$operation" <<<"$status" 2>/dev/null); then
                printf '%s\n' "$m06_diagnostic" >&2
            fi
        fi
        printf 'M01 source update ended at %s.\n' "$phase" >&2
        exit 1
    fi
    sleep 5
done
if [[ "$terminal" != true ]]; then
    echo 'M01 source update did not settle in fifteen minutes.' >&2
    exit 1
fi
printf 'M01 source stage passed: managed_update\n'
if [[ $release_span == failures ]]; then
    run_step m05_target_image bash /root/m05-amd64/record-target-image.sh
fi
run_step target_verify bash "$harness/verify-target-patch.sh"
if [[ $release_span == duplicate || $release_span == conflict ]]; then
    run_step m07_final_requests python3 /root/m07-amd64/operator-requests.py final \
        --base "$origin" --kind "$release_span"
fi
for script in m01-verify.php m01-erase.php m01-snapshot.php; do
    run_step "recopy_${script%.php}" docker cp "$harness/$script" "$web:/tmp/$script"
done
run_step fixture_after docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php after
run_step support_loop bash "$harness/run-support-loop-patch.sh" updated_source "$proof/operator/password.txt" "$target_tag"
if [[ $release_span == m14 ]]; then
    run_step m14_policy_recopy docker cp /root/m14-amd64/policy.php "$web:/tmp/m14-policy.php"
    run_step m14_browser_auth_updated python3 /root/m14-amd64/browser-auth.py \
        updated_source --base "$origin"
fi
if [[ $release_span == network || $release_span == stale || $release_span == origin || $release_span == realtime || $release_span == m15 ]]; then
    run_step updated_wss bash "$harness/verify-restored-wss.sh" updated_source
fi
run_step snapshot_after python3 "$harness/collect-stage.py" after
run_step source_projection python3 "$harness/collect-source-evidence.py" "$operation"
if [[ $release_span == stale || $release_span == origin || $release_span == realtime ]]; then
    run_step m13_broadcast_auth python3 /root/m13-amd64/verify-broadcast-auth.py "$operation"
    run_step m13_recovered python3 /root/m13-amd64/fault.py recovered "$operation" "$release_span"
fi
if [[ $release_span == m14 ]]; then
    run_step m14_final python3 /root/m14-amd64/final-check.py "$operation"
fi
if [[ $release_span == reboot ]]; then
    run_step m11_target_wss bash "$harness/verify-restored-wss.sh" updated_source
    run_step m11_reboot_final python3 /root/m11-amd64/reboot.py final "$operation"
fi
if [[ $release_span == network ]]; then
    run_step browser_reconnect python3 /root/m09-amd64/browser-network.py reconnect --base "$origin" --work "$proof/operator"
fi
if [[ $release_span == long ]]; then
    run_step m08_both_committed python3 /root/m08-amd64/writer.py both-committed
    run_step m08_final python3 /root/m08-amd64/observe.py final "$operation"
fi
if [[ $release_span == backup ]]; then
    run_step m06_protective_offsite bash /root/m06-amd64/verify-protective-offsite.sh "$operation"
fi

# The synthetic erasure deliberately occurs after the protective archive.
run_step erase_victim docker exec -w /app/apps/server "$web" php /tmp/m01-erase.php after-snapshot
run_step fixture_post_erasure docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php post_erasure
run_step snapshot_post_erasure python3 "$harness/collect-stage.py" post_erasure
run_step private_handoff bash "$harness/m01-patch-make-handoff.sh" "$operation"
printf 'M01 source half complete; private handoff remains inside the disposable run.\n'
