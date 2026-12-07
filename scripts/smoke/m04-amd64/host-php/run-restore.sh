#!/usr/bin/env bash
# Restore half of the AMD64 M04 host-PHP owner drill. Run on a different fresh VM.
set -euo pipefail
umask 077
source /root/m04-amd64/host-php/common.sh

step() {
    local label=$1
    shift
    if "$@" >"$HOST_PROOF/logs/$label.log" 2>&1; then
        printf 'M04 host restore passed: %s\n' "$label"
    else
        printf 'M04 host restore failed: %s\n' "$label" >&2
        if [[ $label == s3_data ]]; then
            local side reason
            side=$(sed -n 's/^M04_S3_DATA_SIDE //p' "$HOST_PROOF/logs/$label.log" | tail -n 1)
            reason=$(grep -E '^(restore_input_invalid|payload_path_invalid|payload_type_invalid|payload_size_invalid|payload_missing|payload_short|payload_empty|restore_payload_unavailable)$' "$HOST_PROOF/logs/$label.log" | tail -n 1 || true)
            if [[ $side == attachments || $side == backups ]]; then
                printf 'M04 host S3 restore side: %s.\n' "$side" >&2
            fi
            if [[ -n $reason ]]; then
                printf 'M04 host S3 restore detail: %s.\n' "$reason" >&2
            fi
        fi
        return 1
    fi
}

check_handoff() {
    python3 "$HOST_HARNESS/handoff.py" check "$HOST_PROOF/handoff" \
        >"$HOST_PROOF/handoff-summary.json" || return
    local handoff=$HOST_PROOF/handoff
    grep -Fxq 'WAYFINDR_VERSION=1.7.1' "$handoff/source.env" || return
    grep -Fxq "WAYFINDR_COMMIT=$HOST_COMMIT" "$handoff/source.env" || return
    grep -Fxq 'WAYFINDR_INSTALLATION_OWNERSHIP=host-php' "$handoff/source.env" || return
    grep -Fxq "APP_URL=$HOST_ORIGIN" "$handoff/source.env" || return
    jq -e '((.status=="blocked" and .planner_exit==78) or
           (.status=="update_available" and .planner_exit==0)) and
           .reported_owner=="host-php"' \
        "$handoff/source-plan.json" >/dev/null || return
    jq -e '.ordinary_command_exit==0 and .archive_version=="1.7.1" and
      .local_remote_bytes_equal==true and (.archive_sha256|test("^[0-9a-f]{64}$"))' \
        "$handoff/source-backup.json" >/dev/null || return
    local archive_sha expected_sha before_id erased_id guest_id
    archive_sha=$(sha256sum "$handoff/archive.tar.gz" | cut -d' ' -f1) || return
    expected_sha=$(jq -er .archive_sha256 "$handoff/source-backup.json") || return
    [[ $archive_sha == "$expected_sha" ]] || return 1
    before_id=$(jq -er .machine_id "$handoff/native-before.json") || return
    erased_id=$(jq -er .machine_id "$handoff/native-post_erasure.json") || return
    [[ $before_id == "$erased_id" ]] || return 1
    guest_id=$(cat /etc/machine-id) || return
    [[ $before_id != "$guest_id" ]]
}

restore_env() {
    cp "$HOST_PROOF/handoff/source.env" "$HOST_APP/.env" || return
    chown www-data:www-data "$HOST_APP/.env" || return
    chmod 0600 "$HOST_APP/.env"
}

restore_s3_data() {
    local name
    for name in attachments backups; do
        install -d -m 0700 "/var/lib/wayfindr-m04-s3-$name" || return
        if ! python3 "$HOST_HARNESS/restore-data.py" s3 \
            "$HOST_PROOF/handoff/$name-s3-data.tar.gz" "/var/lib/wayfindr-m04-s3-$name"; then
            printf 'M04_S3_DATA_SIDE %s\n' "$name" >&2
            return 1
        fi
    done
}

restore_caddy_data() {
    systemctl stop caddy || return
    rm -rf -- /var/lib/caddy/.local/share/caddy || return
    python3 "$HOST_HARNESS/restore-data.py" caddy \
        "$HOST_PROOF/handoff/source-caddy-private.tar.gz" /var/lib/caddy || return
    chown -R caddy:caddy /var/lib/caddy/.local || return
    cp "$HOST_PROOF/handoff/source-Caddyfile" /etc/caddy/Caddyfile || return
    chmod 0644 /etc/caddy/Caddyfile || return
    install -m 0644 "$HOST_PROOF/handoff/source-root.crt" \
        /usr/local/share/ca-certificates/wayfindr-m04-lab.crt || return
    update-ca-certificates >/dev/null || return
    caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null || return
    systemctl start caddy
}

restore_private_state() {
    local ledger receipt
    install -d -m 0700 "$HOST_PROOF/operator" || return
    cp "$HOST_PROOF/handoff/m01-private.json" "$HOST_APP/storage/app/m01-private.json" || return
    receipt=$(jq -er '.erasure_receipt | select(test("^[0-9a-f-]{36}$"))' \
        "$HOST_PROOF/handoff/m01-private.json") || return
    ledger="$HOST_APP/storage/app/erasure-ledger/$receipt.json"
    install -d -o www-data -g www-data -m 0770 "$HOST_APP/storage/app/erasure-ledger" || return
    cp "$HOST_PROOF/handoff/erasure-ledger.json" "$ledger" || return
    chown www-data:www-data "$ledger" "$HOST_APP/storage/app/m01-private.json" || return
    chmod 0600 "$ledger" "$HOST_APP/storage/app/m01-private.json" || return
    cp "$HOST_PROOF/handoff/operator-password.txt" "$HOST_PROOF/operator/password.txt" || return
    chmod 0600 "$HOST_PROOF/operator/password.txt"
}

ordinary_restore() {
    local accessible_archive=$HOST_APP/storage/app/backups/m04-restore-input.tar.gz
    install -o www-data -g www-data -m 0600 \
        "$HOST_PROOF/handoff/archive.tar.gz" "$accessible_archive" || return
    local archive_sha expected_sha
    archive_sha=$(sha256sum "$accessible_archive" | cut -d' ' -f1) || return
    expected_sha=$(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json") || return
    [[ $archive_sha == "$expected_sha" ]] || return 1
    cd "$HOST_APP" || return
    runuser -u www-data -- php8.4 artisan wayfindr:restore \
        "$accessible_archive" --no-interaction \
        >"$HOST_PROOF/logs/ordinary-restore-private.log" 2>&1 || return
    grep -Fq 'Database restored.' "$HOST_PROOF/logs/ordinary-restore-private.log" || return
    grep -Fq 'Wayfindr version: 1.7.1' "$HOST_PROOF/logs/ordinary-restore-private.log"
}

verify_offsite_archive() {
    local key expected_sha
    key=$(cat "$HOST_PROOF/handoff/backup-key.txt") || return
    [[ $key =~ ^[a-zA-Z0-9_./-]+$ ]] || return 1
    cd "$HOST_APP" || return
    php8.4 "$HOST_HARNESS/verify-backup.php" \
        "$HOST_PROOF/handoff/archive.tar.gz" "$key" \
        >"$HOST_PROOF/restore-backup-readback.json" || return
    expected_sha=$(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json") || return
    jq -e --arg expected "$expected_sha" \
        '.local_remote_bytes_equal==true and .archive_sha256==$expected' \
        "$HOST_PROOF/restore-backup-readback.json" >/dev/null
}

host_preflight
step handoff_check check_handoff
step packages host_packages
step public_checkout host_source_checkout
step source_env restore_env
step postgres host_postgres
step s3_binary host_weed_binary "$HOST_PROOF/handoff/seaweedfs-4.55-linux-amd64.tar.gz"
step s3_data restore_s3_data
step s3_services host_s3_services
step app_install host_app_install
step caddy host_caddy
step caddy_custody restore_caddy_data
step workers host_workers
step origin_health host_health
step fixture_scripts host_fixture_scripts
step private_state restore_private_state
step s3_buckets runuser -u www-data -- php8.4 "$HOST_FIXTURE/ensure-s3.php"
step offsite_archive_readback verify_offsite_archive
step ordinary_restore ordinary_restore
step restored_data python3 "$HOST_HARNESS/observe.py" restored
step restored_owner_login python3 "$HOST_HARNESS/operator.py" login
step restored_owner_refusal python3 "$HOST_HARNESS/operator.py" refuse
host_docker_absent
step bounded_preboot python3 "$HOST_HARNESS/receipt.py" restore-preboot
printf 'M04 host restore succeeded; cold boot verification remains.\n'
