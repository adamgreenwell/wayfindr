#!/usr/bin/env bash
# Source from verify-after-boot.sh so log lifecycle and failure handling stay testable.

m04_host_postboot_on_exit() {
    local code=$?
    if (( code != 0 )); then
        if [[ $stage == offsite_archive_readback ]]; then
            local reason
            reason=$(bash "$HOST_HARNESS/emit-backup-readback-reason.sh" \
                "$HOST_PROOF/logs/boot-backup-readback.log" 2>/dev/null) || \
                reason='M04_BACKUP_READBACK_REASON unknown'
            case "$reason" in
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
        printf 'M04 host cold boot failed: %s (exit %s).\n' "$stage" "$code" >&2
    fi
}

m04_postboot_backup_readback() {
    local key expected
    local readback_log="$HOST_PROOF/logs/boot-backup-readback.log"

    # Drop any marker from an earlier invocation before the stage can emit one.
    (: >"$readback_log") 2>/dev/null || return
    stage=offsite_archive_readback
    key=$(cat "$HOST_PROOF/handoff/backup-key.txt" 2>/dev/null) || return
    (php8.4 /tmp/wayfindr-m04-fixture/verify-backup.php \
        "$HOST_PROOF/handoff/archive.tar.gz" "$key" \
        >"$HOST_PROOF/boot-backup-readback.json" 2>"$readback_log") 2>/dev/null || return
    expected=$(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json" 2>/dev/null) || return
    jq -e --arg expected "$expected" \
        '.local_remote_bytes_equal==true and .archive_sha256==$expected' \
        "$HOST_PROOF/boot-backup-readback.json" >/dev/null 2>"$HOST_PROOF/logs/boot-backup-jq.log" || return
}
