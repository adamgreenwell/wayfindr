#!/usr/bin/env bash
# One fresh AMD64 guest, one real non-installer Docker owner.
set -euo pipefail
umask 077
test "$(id -u)" -eq 0
test "$(uname -m)" = x86_64
harness=/root/m04-amd64
m01=/root/m01-amd64
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
owner=$(cat "$harness/owner")
[[ $owner == external-docker || $owner == source-build || $owner == deployment-platform ]]
install -d -m 0700 "$proof/logs" "$public"
run_step() {
  local label=$1; shift
  local log="$proof/logs/$label.log"
  test ! -e "$log"
  if "$@" >"$log" 2>&1; then
    printf 'M04 source stage passed: %s\n' "$label"
  else
    local code=$?
    printf 'M04 source stage failed: %s (exit %s).\n' "$label" "$code" >&2
    if [[ $label == owner_install ]]; then
      local detail
      detail=$(sed -n 's/^M04_OWNER_INSTALL_STAGE //p' "$log" | tail -n 1)
      if [[ $detail =~ ^(preflight|packages|public_checkout|environment|source_build_inputs|source_build|source_image|published_image|storage_init|portainer_stack|compose_stack|service_roles|baked_identity|origin_health|public_receipt)$ ]]; then
        printf 'M04 owner install detail: %s.\n' "$detail" >&2
        if [[ $detail == compose_stack ]]; then
          local role ids state
          for role in web queue backup-queue scheduler reverb postgres redis; do
            if ! ids=$(docker ps -aq --no-trunc \
                --filter label=com.docker.compose.project=wayfindr-self-hosting \
                --filter "label=com.docker.compose.service=$role" 2>/dev/null); then
              printf 'M04_OWNER_ROLE %s inspect_unavailable\n' "$role" >&2
            elif [[ -z $ids ]]; then
              printf 'M04_OWNER_ROLE %s missing\n' "$role" >&2
            elif [[ $ids == *$'\n'* || ! $ids =~ ^[a-f0-9]{64}$ ]]; then
              printf 'M04_OWNER_ROLE %s ambiguous\n' "$role" >&2
            elif state=$(docker inspect --format \
                '{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}} {{if .State.Health}}{{.State.Health.Status}}{{else}}unconfigured{{end}}' \
                "$ids" 2>/dev/null) &&
                [[ $state =~ ^(created|running|restarting|exited|dead|paused|removing)[[:space:]]([0-9]{1,3})[[:space:]](true|false)[[:space:]](healthy|unhealthy|starting|unconfigured)$ ]]; then
              printf 'M04_OWNER_ROLE %s %s %s %s %s\n' "$role" \
                "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" \
                "${BASH_REMATCH[3]}" "${BASH_REMATCH[4]}" >&2
            else
              printf 'M04_OWNER_ROLE %s inspect_unavailable\n' "$role" >&2
            fi
          done
          if [[ $owner == source-build ]]; then
            python3 "$harness/classify_source_build_failure.py" ||
              printf 'M04_SOURCE_BUILD_REVERB_DIAG unavailable\n' >&2
          fi
        fi
      fi
    elif [[ $label == both_refusals ]]; then
      local detail reason wait_reason wait_outcome
      detail=$(sed -n 's/^M04_REFUSAL_STAGE //p' "$log" | tail -n 1)
      reason=$(sed -n 's/^M04_REFUSAL_DETAIL //p' "$log" | tail -n 1)
      wait_reason=$(sed -n '/^M04_METADATA_WAIT /{s/^M04_METADATA_WAIT //;p;q;}' "$log")
      wait_outcome=$(sed -n 's/^M04_METADATA_WAIT //p' "$log" | tail -n 1)
      if [[ $detail =~ ^(preflight|cli_refusal|cli_contract|authenticated_refusal|public_receipt)$ ]]; then
        printf 'M04 refusal stage: %s.\n' "$detail" >&2
      fi
      if [[ $reason == metadata_rate_limited ]]; then
        printf 'M04 refusal detail: metadata_rate_limited.\n' >&2
      fi
      if [[ $wait_reason =~ ^(reset_unverified|budget_available|core_reset|retry_after|retry_permitted)$ ]]; then
        printf 'M04 metadata wait: %s.\n' "$wait_reason" >&2
      fi
      if [[ $wait_outcome != "$wait_reason" && $wait_outcome == retry_permitted ]]; then
        printf 'M04 metadata wait: retry_permitted.\n' >&2
      fi
    fi
    return "$code"
  fi
}
run_step runtime bash "$m01/setup-runtime-classic.sh"
run_step owner_install bash "$harness/setup-docker-owner.sh" source
run_step published_chains bash "$harness/verify-public.sh"
run_step s3_binary bash "$m01/download-s3.sh"
run_step attachment_s3 bash "$m01/configure-s3-patch.sh"
run_step backup_s3 bash /root/m03-amd64/configure-backup-s3.sh
if [[ $owner == deployment-platform ]]; then
  run_step portainer_reconcile bash "$harness/portainer/reconcile.sh"
fi
run_step operator_setup python3 "$m01/m01-patch-operator.py" setup \
  --base "https://$(cat "$proof/guest-ip"):8443" --work "$proof/operator"
web=wayfindr-self-hosting-web-1
for script in m01-fixture.php m01-verify.php m01-erase.php m01-snapshot.php; do
  run_step "copy_${script%.php}" docker cp "$m01/$script" "$web:/tmp/$script"
done
run_step fixture_create docker exec -w /app/apps/server "$web" php /tmp/m01-fixture.php
if [[ $owner != source-build ]]; then
  run_step support_loop bash "$m01/run-support-loop-patch.sh" refused_source \
    "$proof/operator/password.txt" v1.7.1
fi
run_step private_wss bash "$m01/verify-restored-wss.sh" refused_source
run_step fixture_before docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php before
run_step caddy_custody tar -C /var/lib/caddy -czf \
  "$proof/source-caddy-private-before.tar.gz" .local/share/caddy
run_step snapshot_before python3 "$m01/collect-stage.py" before
run_step both_refusals bash "$harness/plan-refusal.sh"
run_step fixture_after docker exec -w /app/apps/server "$web" php /tmp/m01-verify.php after
run_step snapshot_after python3 "$m01/collect-stage.py" after
run_step ordinary_backup bash "$harness/ordinary-backup.sh"
run_step erase_victim docker exec -w /app/apps/server "$web" \
  php /tmp/m01-erase.php after-snapshot
run_step fixture_post_erasure docker exec -w /app/apps/server "$web" \
  php /tmp/m01-verify.php post_erasure
run_step snapshot_post_erasure python3 "$m01/collect-stage.py" post_erasure
run_step handoff bash "$harness/make-handoff.sh"
run_step bounded_source python3 "$harness/project-source.py"
test -s "$public/source.json"
test -s /var/tmp/wayfindr-m04-handoff.tar.gz
echo 'M04 source refusal, ordinary backup, erasure and sealed handoff passed.'
