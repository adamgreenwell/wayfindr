#!/usr/bin/env bash
# Source from verify-after-boot.sh so log lifecycle and failure handling stay testable.

m04_readback_fallback=unknown

m04_host_postboot_on_exit() {
    local code=$?
    if (( code != 0 )); then
        if [[ $stage == offsite_archive_readback ]]; then
            local reason
            reason=$(bash "$HOST_HARNESS/emit-backup-readback-reason.sh" \
                "$HOST_PROOF/logs/boot-backup-readback.log" \
                "$m04_readback_fallback" 2>/dev/null) || \
                reason='M04_BACKUP_READBACK_REASON unknown'
            case "$reason" in
                'M04_BACKUP_READBACK_REASON key_unavailable'|\
                'M04_BACKUP_READBACK_REASON verifier_failed_without_marker'|\
                'M04_BACKUP_READBACK_REASON verifier_internal_failure'|\
                'M04_BACKUP_READBACK_REASON source_receipt_invalid'|\
                'M04_BACKUP_READBACK_REASON verifier_output_invalid'|\
                'M04_BACKUP_READBACK_REASON final_bytes_mismatch'|\
                'M04_BACKUP_READBACK_REASON invalid_input'|\
                'M04_BACKUP_READBACK_REASON local_archive_unavailable'|\
                'M04_BACKUP_READBACK_REASON remote_s3_unavailable'|\
                'M04_BACKUP_READBACK_REASON object_missing'|\
                'M04_BACKUP_READBACK_REASON remote_read_failed'|\
                'M04_BACKUP_READBACK_REASON bytes_mismatch'|\
                'M04_BACKUP_READBACK_REASON unknown') ;;
                *) reason='M04_BACKUP_READBACK_REASON unknown' ;;
            esac
            printf '%s\n' "$reason" >&2
        fi
        if [[ $stage == restored_data ]]; then
            local observe_reason
            observe_reason=$(bash "$HOST_HARNESS/emit-observe-reason.sh" \
                "$HOST_PROOF/logs/cold-boot-observe.log" 2>/dev/null) ||
                observe_reason='M04_HOST_OBSERVE_REASON unknown'
            case "$observe_reason" in
                'M04_HOST_OBSERVE_REASON unknown'|\
                'M04_HOST_OBSERVE_REASON preflight_unavailable'|\
                'M04_HOST_OBSERVE_REASON fixture_inputs_unavailable'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_unavailable'|\
                'M04_HOST_OBSERVE_REASON fixture_snapshot_unavailable'|\
                'M04_HOST_OBSERVE_REASON fixture_contract_unavailable'|\
                'M04_HOST_OBSERVE_REASON host_binding_unavailable'|\
                'M04_HOST_OBSERVE_REASON tls_handshake_unavailable'|\
                'M04_HOST_OBSERVE_REASON signed_origin_unavailable'|\
                'M04_HOST_OBSERVE_REASON receipt_unavailable'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_conversations'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_local_attachments'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_remote_attachments'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_encrypted_settings'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_application_key'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_erasure_tombstones'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_installation_identity'|\
                'M04_HOST_OBSERVE_REASON fixture_verify_multiple') ;;
                *) observe_reason='M04_HOST_OBSERVE_REASON unknown' ;;
            esac
            printf '%s\n' "$observe_reason" >&2
        fi
        printf 'M04 host cold boot failed: %s (exit %s).\n' "$stage" "$code" >&2
    fi
}

m04_postboot_backup_readback() {
    local key expected expected_bytes actual actual_bytes size
    local readback_log="$HOST_PROOF/logs/boot-backup-readback.log"
    local source_receipt="$HOST_PROOF/handoff/source-backup.json"
    local verifier_output="$HOST_PROOF/boot-backup-readback.json"
    local jq_log="$HOST_PROOF/logs/boot-backup-jq.log"

    # Drop any marker from an earlier invocation before the stage can emit one.
    (: >"$readback_log") 2>/dev/null || return
    m04_readback_fallback=unknown
    stage=offsite_archive_readback

    if [[ ! -s $HOST_PROOF/handoff/backup-key.txt ]] ||
        ! key=$(cat "$HOST_PROOF/handoff/backup-key.txt" 2>/dev/null) ||
        [[ ! $key =~ ^[a-zA-Z0-9_./-]+$ ]]; then
        m04_readback_fallback=key_unavailable
        return 1
    fi
    size=$(python3 -c 'import os,sys; print(os.stat(sys.argv[1]).st_size)' \
        "$source_receipt" 2>/dev/null) || {
        m04_readback_fallback=source_receipt_invalid
        return 1
    }
    if [[ ! $size =~ ^[0-9]+$ || $size -eq 0 || $size -gt 8192 ]] ||
        ! jq -e -s 'length==1 and (.[0] | type=="object" and
            .ordinary_command_exit==0 and .archive_version=="1.7.1" and
            .local_remote_bytes_equal==true and
            (.archive_sha256 | type=="string" and test("^[0-9a-f]{64}$")) and
            (.archive_bytes | type=="number" and .>0 and .==floor))' \
            "$source_receipt" >/dev/null 2>"$jq_log"; then
        m04_readback_fallback=source_receipt_invalid
        return 1
    fi
    expected=$(jq -er .archive_sha256 "$source_receipt" 2>"$jq_log") || {
        m04_readback_fallback=source_receipt_invalid
        return 1
    }
    expected_bytes=$(jq -er .archive_bytes "$source_receipt" 2>"$jq_log") || {
        m04_readback_fallback=source_receipt_invalid
        return 1
    }

    # The root-owned harness survives the restore VM's cold boot; /tmp does not
    # provide that custody. Match the preboot verifier's application directory.
    (cd "$HOST_APP" && php8.4 "$HOST_HARNESS/verify-backup.php" \
        "$HOST_PROOF/handoff/archive.tar.gz" "$key" \
        >"$verifier_output" 2>"$readback_log") 2>/dev/null || {
        m04_readback_fallback=verifier_failed_without_marker
        return 1
    }
    size=$(python3 -c 'import os,sys; print(os.stat(sys.argv[1]).st_size)' \
        "$verifier_output" 2>/dev/null) || {
        m04_readback_fallback=verifier_output_invalid
        return 1
    }
    if [[ ! $size =~ ^[0-9]+$ || $size -eq 0 || $size -gt 8192 ]] ||
        ! jq -e -s 'length==1 and (.[0] | type=="object" and
            (keys == ["archive_bytes", "archive_sha256", "local_remote_bytes_equal"]) and
            .local_remote_bytes_equal==true and
            (.archive_sha256 | type=="string" and test("^[0-9a-f]{64}$")) and
            (.archive_bytes | type=="number" and .>0 and .==floor))' \
            "$verifier_output" >/dev/null 2>"$jq_log"; then
        m04_readback_fallback=verifier_output_invalid
        return 1
    fi
    actual=$(jq -er .archive_sha256 "$verifier_output" 2>"$jq_log") || {
        m04_readback_fallback=verifier_output_invalid
        return 1
    }
    actual_bytes=$(jq -er .archive_bytes "$verifier_output" 2>"$jq_log") || {
        m04_readback_fallback=verifier_output_invalid
        return 1
    }
    if [[ $actual != "$expected" || $actual_bytes != "$expected_bytes" ]]; then
        m04_readback_fallback=final_bytes_mismatch
        return 1
    fi
}
