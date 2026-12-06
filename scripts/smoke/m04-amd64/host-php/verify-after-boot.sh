#!/usr/bin/env bash
# Called by the top-level runner only after a real cold boot of the restore VM.
set -euo pipefail
umask 077
source /root/m04-amd64/host-php/common.sh
stage=preflight
on_exit() {
    local code=$?
    if (( code != 0 )); then
        if [[ $stage == offsite_archive_readback ]]; then
            local reason
            reason=$(bash "$HOST_HARNESS/emit-backup-readback-reason.sh" \
                "$HOST_PROOF/logs/boot-backup-readback.log" 2>/dev/null) || \
                reason='M04_BACKUP_READBACK_REASON unknown'
            printf '%s\n' "$reason" >&2
        fi
        printf 'M04 host cold boot failed: %s (exit %s).\n' "$stage" "$code" >&2
    fi
}
trap on_exit EXIT

[[ $(id -u) == 0 ]]
[[ -s $HOST_PROOF/restore-preboot.json && -d $HOST_PROOF/handoff ]]
[[ $(jq -er .machine_id "$HOST_PROOF/restore-preboot.json") == $(cat /etc/machine-id) ]]
[[ $(jq -er .boot_id "$HOST_PROOF/restore-preboot.json") != \
    $(cat /proc/sys/kernel/random/boot_id) ]]
host_docker_absent
stage=runtime_health
healthy=false
read -r uptime _ </proc/uptime
deadline=$(( ${uptime%%.*} + 60 ))
while :; do
    read -r uptime _ </proc/uptime
    remaining=$(( deadline - ${uptime%%.*} ))
    (( remaining > 0 )) || break
    curl_timeout=$(( remaining < 5 ? remaining : 5 ))
    if host_health "$curl_timeout"; then healthy=true; break; fi
    read -r uptime _ </proc/uptime
    remaining=$(( deadline - ${uptime%%.*} ))
    (( remaining > 2 )) || break
    sleep 2
done
[[ $healthy == true ]]
stage=offsite_archive_readback
key=$(cat "$HOST_PROOF/handoff/backup-key.txt" 2>/dev/null)
php8.4 /tmp/wayfindr-m04-fixture/verify-backup.php \
    "$HOST_PROOF/handoff/archive.tar.gz" "$key" \
    >"$HOST_PROOF/boot-backup-readback.json" 2>"$HOST_PROOF/logs/boot-backup-readback.log"
jq -e --arg expected "$(jq -er .archive_sha256 "$HOST_PROOF/handoff/source-backup.json" 2>/dev/null)" \
    '.local_remote_bytes_equal==true and .archive_sha256==$expected' \
    "$HOST_PROOF/boot-backup-readback.json" >/dev/null 2>"$HOST_PROOF/logs/boot-backup-jq.log"
stage=restored_data
python3 "$HOST_HARNESS/observe.py" cold_boot >"$HOST_PROOF/logs/cold-boot-observe.log" 2>&1
stage=fresh_owner_login
rm -f -- "$HOST_PROOF/operator/cookies.txt"
python3 "$HOST_HARNESS/operator.py" login >"$HOST_PROOF/logs/cold-boot-login.log" 2>&1
stage=owner_refusal
python3 "$HOST_HARNESS/operator.py" refuse >"$HOST_PROOF/logs/cold-boot-refusal.log" 2>&1
jq -e '.authenticated_http_status==503 and .authenticated_reason=="installation_ineligible"
  and .reported_owner=="host-php" and .helper_enrolled==false' \
    "$HOST_PROOF/operator/refusal.json" >/dev/null
jq -cn --arg boot "$(cat /proc/sys/kernel/random/boot_id)" \
    '{boot_id:$boot,runtime_services_verified:true,docker_absent:true,
      owner_refusal_verified:true}' >"$HOST_PROOF/boot-verified.json"
stage=final_receipt
python3 "$HOST_HARNESS/receipt.py" restore-final >"$HOST_PROOF/logs/restore-final.log" 2>&1
[[ -s $HOST_PUBLIC/restore.json ]]
printf 'M04 host cold boot, ordinary restore and owner refusal verified.\n'
