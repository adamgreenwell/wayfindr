#!/usr/bin/env bash
# Fresh, separate guest: check private handoff and run ordinary restore.
set -euo pipefail
umask 077
test "$(id -u)" -eq 0
test "$(uname -m)" = x86_64
harness=/root/m04-amd64
m01=/root/m01-amd64
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
bundle=/var/tmp/wayfindr-m04-handoff.tar.gz
owner=$(cat "$harness/owner")
[[ $owner == external-docker || $owner == source-build || $owner == deployment-platform ]]
install -d -m 0700 "$proof/logs" "$proof/handoff" "$public"
run_step() {
  local label=$1; shift
  local log="$proof/logs/$label.log"
  test ! -e "$log"
  if "$@" >"$log" 2>&1; then printf 'M04 restore stage passed: %s\n' "$label"
  else
    local code=$?
    printf 'M04 restore stage failed: %s (exit %s).\n' "$label" "$code" >&2
    if [[ $label == source_install ]]; then
      local detail
      detail=$(sed -n 's/^M04_OWNER_INSTALL_STAGE //p' "$log" | tail -n 1)
      if [[ $detail =~ ^(preflight|packages|public_checkout|environment|source_build_inputs|source_build|source_image|published_image|storage_init|portainer_stack|compose_stack|service_roles|baked_identity|origin_health|public_receipt)$ ]]; then
        printf 'M04 owner install detail: %s.\n' "$detail" >&2
        if [[ $owner == source-build && $detail == compose_stack ]]; then
          python3 "$harness/classify_source_build_failure.py" ||
            printf 'M04_SOURCE_BUILD_REVERB_DIAG unavailable\n' >&2
        fi
      fi
    fi
    return "$code"
  fi
}
check_bundle() {
  python3 "$harness/extract-handoff.py" "$bundle" "$bundle.sha256" "$proof/handoff" || return
  python3 "$harness/check-handoff.py" check "$proof/handoff" \
    >"$proof/handoff-verified.json"
}
restore_caddy() {
  systemctl stop caddy || return
  rm -rf /var/lib/caddy/.local/share/caddy || return
  tar -C /var/lib/caddy -xzf "$proof/handoff/source-caddy-private-before.tar.gz" || return
  chown -R caddy:caddy /var/lib/caddy/.local || return
  install -m 0644 "$proof/handoff/source-Caddyfile" /etc/caddy/Caddyfile || return
  install -m 0644 "$proof/handoff/source-host-root.crt" \
    /usr/local/share/ca-certificates/wayfindr-m01-lab.crt || return
  update-ca-certificates >/dev/null || return
  caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null || return
  systemctl start caddy
}
restore_keys() {
  python3 - "$proof/handoff/keys.json" /opt/wayfindr/.env <<'PY' || return
import json,sys
from pathlib import Path
keys=json.loads(Path(sys.argv[1]).read_text()); path=Path(sys.argv[2])
lines=path.read_text().splitlines()
values={'APP_KEY':keys['current'],'APP_PREVIOUS_KEYS':','.join(keys['previous'])}
for key,value in values.items():
    matching=[i for i,line in enumerate(lines) if line.startswith(key+'=')]
    assert len(matching)<=1 and value.startswith('base64:')
    if matching: lines[matching[0]]=key+'='+value
    else: lines.append(key+'='+value)
path.write_text('\n'.join(lines)+'\n'); path.chmod(0o600)
PY
  cd /opt/wayfindr || return
  docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 180 \
    --no-deps --force-recreate web queue backup-queue scheduler reverb >/dev/null
}
copy_restore_inputs() {
  local web=wayfindr-self-hosting-web-1
  for script in m01-verify.php m01-snapshot.php m01-seed-restore-s3.php; do
    docker cp "$m01/$script" "$web:/tmp/$script" || return
  done
  docker exec -u 0:0 -w /app/apps/server "$web" \
    install -d -m 0770 -o 1000 -g 1000 storage/app/erasure-ledger || return
  docker cp "$proof/handoff/m01-private.json" \
    "$web:/app/apps/server/storage/app/m01-private.json" || return
  local receipt
  receipt=$(jq -er .erasure_receipt "$proof/handoff/m01-private.json") || return
  [[ $receipt =~ ^[0-9a-f-]{36}$ ]] || return 1
  docker cp "$proof/handoff/erasure-ledger.json" \
    "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json" || return
  docker exec -u 0:0 -w /app/apps/server "$web" chown 1000:1000 \
    "storage/app/erasure-ledger/$receipt.json" storage/app/m01-private.json || return
  docker cp "$proof/handoff/archive.tar.gz" "$web:/tmp/m04-ordinary-archive.tar.gz" || return
  docker exec -u 0:0 "$web" chown 1000:1000 /tmp/m04-ordinary-archive.tar.gz
}
restore_archive() {
  local web=wayfindr-self-hosting-web-1
  docker exec -w /app/apps/server "$web" php /tmp/m01-seed-restore-s3.php || return
  docker exec -w /app/apps/server "$web" php artisan wayfindr:restore \
    /tmp/m04-ordinary-archive.tar.gz --no-interaction \
    >"$proof/ordinary-restore-private.log" 2>&1 || return
  if [[ $owner == source-build ]]; then
    grep -Fq 'Versions could NOT be verified' "$proof/ordinary-restore-private.log"
  else
    local scan_status
    grep -Fq 'Versions could NOT be verified' "$proof/ordinary-restore-private.log" &&
      scan_status=0 || scan_status=$?
    [[ $scan_status -eq 1 ]]
  fi
}
run_step handoff_check check_bundle
run_step runtime bash "$m01/setup-runtime-classic.sh"
run_step caddy_custody restore_caddy
cp "$proof/handoff/seaweedfs-4.55-linux-amd64.tar.gz" \
  "$proof/seaweedfs-4.55-linux-amd64.tar.gz"
run_step source_install bash "$harness/setup-docker-owner.sh" restore
run_step attachment_s3 bash "$m01/configure-s3-patch.sh"
run_step backup_s3 bash /root/m03-amd64/configure-backup-s3.sh
run_step backup_s3_autostart systemctl enable --now wayfindr-m03-backup-s3.service
run_step original_keys restore_keys
if [[ $owner == deployment-platform ]]; then
  run_step portainer_reconcile bash "$harness/portainer/reconcile.sh"
fi
run_step restore_inputs copy_restore_inputs
run_step ordinary_restore restore_archive
run_step fixture_restored docker exec -w /app/apps/server \
  wayfindr-self-hosting-web-1 php /tmp/m01-verify.php restored
run_step snapshot_restored python3 "$m01/collect-stage.py" restored
run_step source_restore_compare python3 "$m01/compare-restored.py"
run_step private_wss bash "$m01/verify-restored-wss.sh"
echo 'M04 independent ordinary restore and nine-invariant comparison passed.'
