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
        >"$HOST_PROOF/handoff-summary.json"
    local handoff=$HOST_PROOF/handoff
    grep -Fxq 'WAYFINDR_VERSION=1.7.1' "$handoff/source.env"
    grep -Fxq "WAYFINDR_COMMIT=$HOST_COMMIT" "$handoff/source.env"
    grep -Fxq 'WAYFINDR_INSTALLATION_OWNERSHIP=host-php' "$handoff/source.env"
    grep -Fxq "APP_URL=$HOST_ORIGIN" "$handoff/source.env"
    jq -e '.status=="blocked" and .planner_exit==78 and .reported_owner=="host-php"' \
        "$handoff/source-plan.json" >/dev/null
    jq -e '.ordinary_command_exit==0 and .archive_version=="1.7.1" and
      .local_remote_bytes_equal==true and (.archive_sha256|test("^[0-9a-f]{64}$"))' \
        "$handoff/source-backup.json" >/dev/null
    [[ $(sha256sum "$handoff/archive.tar.gz" | cut -d' ' -f1) == \
        $(jq -er .archive_sha256 "$handoff/source-backup.json") ]]
    [[ $(jq -er .machine_id "$handoff/native-before.json") == \
        $(jq -er .machine_id "$handoff/native-post_erasure.json") ]]
    [[ $(jq -er .machine_id "$handoff/native-before.json") != $(cat /etc/machine-id) ]]
}

restore_env() {
    cp "$HOST_PROOF/handoff/source.env" "$HOST_APP/.env"
    chown www-data:www-data "$HOST_APP/.env"
    chmod 0600 "$HOST_APP/.env"
}

restore_s3_data() {
    local name
    for name in attachments backups; do
        install -d -m 0700 "/var/lib/wayfindr-m04-s3-$name"
        if ! python3 "$HOST_HARNESS/restore-data.py" s3 \
            "$HOST_PROOF/handoff/$name-s3-data.tar.gz" "/var/lib/wayfindr-m04-s3-$name"; then
            printf 'M04_S3_DATA_SIDE %s\n' "$name" >&2
            return 1
        fi
    done
}

restore_caddy_data() {
    systemctl stop caddy
    rm -rf -- /var/lib/caddy/.local/share/caddy
    python3 "$HOST_HARNESS/restore-data.py" caddy \
        "$HOST_PROOF/handoff/source-caddy-private.tar.gz" /var/lib/caddy
    chown -R caddy:caddy /var/lib/caddy/.local
    cp "$HOST_PROOF/handoff/source-Caddyfile" /etc/caddy/Caddyfile
    chmod 0644 /etc/caddy/Caddyfile
    install -m 0644 "$HOST_PROOF/handoff/source-root.crt" \
        /usr/local/share/ca-certificates/wayfindr-m04-lab.crt
    update-ca-certificates >/dev/null
    caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null
    systemctl start caddy
}

restore_private_state() {
    local ledger receipt
    install -d -m 0700 "$HOST_PROOF/operator"
    cp "$HOST_PROOF/handoff/m01-private.json" "$HOST_APP/storage/app/m01-private.json"
    receipt=$(jq -er '.erasure_receipt | select(test("^[0-9a-f-]{36}$"))' \
        "$HOST_PROOF/handoff/m01-private.json")
    ledger="$HOST_APP/storage/app/erasure-ledger/$receipt.json"
    install -d -o www-data -g www-data -m 0770 "$HOST_APP/storage/app/erasure-ledger"
    cp "$HOST_PROOF/handoff/erasure-ledger.json" "$ledger"
    chown www-data:www-data "$ledger" "$HOST_APP/storage/app/m01-private.json"
    chmod 0600 "$ledger" "$HOST_APP/storage/app/m01-private.json"
    cp "$HOST_PROOF/handoff/operator-password.txt" "$HOST_PROOF/operator/password.txt"
    chmod 0600 "$HOST_PROOF/operator/password.txt"
}

ordinary_restore() {
    local accessible_archive=$HOST_APP/storage/app/backups/m04-restore-input.tar.gz
    install -o www-data -g www-data -m 0600 \
        "$HOST_PROOF/handoff/archive.tar.gz" "$accessible_archive"
    [[ $(sha256sum "$accessible_archive" | cut -d' ' -f1) == \
        $(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json") ]]
    cd "$HOST_APP"
    runuser -u www-data -- php8.4 artisan wayfindr:restore \
        "$accessible_archive" --no-interaction \
        >"$HOST_PROOF/logs/ordinary-restore-private.log" 2>&1
    grep -Fq 'Database restored.' "$HOST_PROOF/logs/ordinary-restore-private.log"
    grep -Fq 'Wayfindr version: 1.7.1' "$HOST_PROOF/logs/ordinary-restore-private.log"
}

verify_offsite_archive() {
    local key
    key=$(cat "$HOST_PROOF/handoff/backup-key.txt")
    [[ $key =~ ^[a-zA-Z0-9_./-]+$ ]]
    cd "$HOST_APP"
    php8.4 /tmp/wayfindr-m04-fixture/verify-backup.php \
        "$HOST_PROOF/handoff/archive.tar.gz" "$key" \
        >"$HOST_PROOF/restore-backup-readback.json"
    jq -e --arg expected "$(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json")" \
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
step s3_buckets runuser -u www-data -- php8.4 /tmp/wayfindr-m04-fixture/ensure-s3.php
step offsite_archive_readback verify_offsite_archive
step ordinary_restore ordinary_restore
step restored_data python3 "$HOST_HARNESS/observe.py" restored
step restored_owner_login python3 "$HOST_HARNESS/operator.py" login
step restored_owner_refusal python3 "$HOST_HARNESS/operator.py" refuse
host_docker_absent
step bounded_preboot python3 "$HOST_HARNESS/receipt.py" restore-preboot
printf 'M04 host restore succeeded; cold boot verification remains.\n'
