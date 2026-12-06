#!/usr/bin/env bash
# Guest-local independent restore from a private, integrity-checked source handoff.
set -euo pipefail
umask 077

test "$(id -u)" -eq 0
test "$(uname -m)" = x86_64
harness=/root/m01-amd64
proof=/var/tmp/wayfindr-m01-proof
bundle=/var/tmp/wayfindr-m01-handoff.tar.gz
install -d -m 0700 "$proof" "$proof/logs" "$proof/handoff"

run_step() {
    local name=$1
    shift
    local log="$proof/logs/$name.log"
    test ! -e "$log"
    if "$@" >"$log" 2>&1; then
        printf 'M01 restore stage passed: %s\n' "$name"
        return 0
    else
        local code=$?
    fi
    local category=unknown
    if grep -Eiq 'no space left on device' "$log"; then category=disk_full
    elif grep -Eiq 'connection refused|timed out' "$log"; then category=transport
    elif grep -Eiq 'permission denied|operation not permitted' "$log"; then category=permission
    elif grep -Eiq 'rate.limit|too many requests' "$log"; then category=rate_limited
    elif grep -Eiq '404|not found' "$log"; then category=not_found
    fi
    printf 'M01 restore stage failed: %s (%s, exit %s).\n' "$name" "$category" "$code" >&2
    return "$code"
}

check_bundle() {
    python3 - "$bundle" "$bundle.sha256" "$proof/handoff" <<'PY' || return
import hashlib, os, pathlib, re, sys, tarfile
bundle, checksum, out = map(pathlib.Path, sys.argv[1:])
expected = checksum.read_text().strip()
assert re.fullmatch(r'[0-9a-f]{64}', expected)
assert hashlib.file_digest(bundle.open('rb'), 'sha256').hexdigest() == expected
with tarfile.open(bundle, 'r:gz') as archive:
    members = archive.getmembers()
    assert len(members) == 16
    assert all(m.isfile() and '/' not in m.name and m.name not in ('.', '..')
               and 0 < m.size <= 128 * 1024 * 1024 for m in members)
    assert len({m.name for m in members}) == len(members)
    for member in members:
        source = archive.extractfile(member)
        assert source is not None
        fd = os.open(out / member.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with source, os.fdopen(fd, 'wb') as dest:
            while data := source.read(1024 * 1024):
                dest.write(data)
PY
    operation=$(python3 - "$proof/handoff/receipt.json" <<'PY'
import json,sys,uuid
value=json.load(open(sys.argv[1],encoding='utf-8'))['operation_id']
assert str(uuid.UUID(value)) == value
print(value)
PY
) || return
    PYTHONDONTWRITEBYTECODE=1 python3 "$harness/m01-patch-handoff-check.py" "$proof/handoff" "$operation" >/dev/null || return
    printf '%s\n' "$operation" >"$proof/operation-id.txt"
}

restore_caddy_custody() {
    systemctl stop caddy || return
    rm -rf /var/lib/caddy/.local/share/caddy || return
    tar -C /var/lib/caddy -xzf "$proof/handoff/source-caddy-private-before.tar.gz" || return
    chown -R caddy:caddy /var/lib/caddy/.local || return
    install -m 0644 "$proof/handoff/source-Caddyfile" /etc/caddy/Caddyfile || return
    install -m 0644 "$proof/handoff/source-host-root.crt" /usr/local/share/ca-certificates/wayfindr-m01-lab.crt || return
    update-ca-certificates >/dev/null || return
    caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null || return
    systemctl start caddy || return
    local expected observed ip
    expected=$(jq -er .host_leaf_der_sha256 "$proof/handoff/native-before.json") || return
    ip=$(cat "$proof/guest-ip") || return
    observed=$(openssl s_client -connect "$ip:8443" -verify_ip "$ip" -verify_return_error </dev/null 2>/dev/null | openssl x509 -outform der | sha256sum | cut -d' ' -f1) || return
    [[ "$observed" == "$expected" ]]
}

restore_keys() {
    python3 - "$proof/handoff/keys.json" /opt/wayfindr/.env <<'PY' || return
import json,pathlib,sys
keys=json.loads(pathlib.Path(sys.argv[1]).read_text())
assert keys['schema']==1 and len(keys['previous'])==1
path=pathlib.Path(sys.argv[2])
lines=path.read_text().splitlines()
values={'APP_KEY':keys['current'], 'APP_PREVIOUS_KEYS':','.join(keys['previous'])}
assert all(value.startswith('base64:') and '\n' not in value for value in values.values())
for key,value in values.items():
    matching=[i for i,line in enumerate(lines) if line.startswith(key+'=')]
    assert len(matching)==1
    lines[matching[0]]=key+'='+value
path.write_text('\n'.join(lines)+'\n')
path.chmod(0o600)
PY
    cd /opt/wayfindr || return
    docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 120 --no-deps --force-recreate web queue backup-queue scheduler reverb >/dev/null
}

copy_restore_inputs() {
    local web=wayfindr-self-hosting-web-1
    for script in m01-verify.php m01-snapshot.php m01-seed-restore-s3.php; do
        docker cp "$harness/$script" "$web:/tmp/$script" || return
    done
    docker exec -u 0:0 -w /app/apps/server "$web" install -d -m 0770 -o 1000 -g 1000 storage/app/erasure-ledger || return
    docker cp "$proof/handoff/m01-private.json" "$web:/app/apps/server/storage/app/m01-private.json" || return
    local receipt
    receipt=$(jq -er .erasure_receipt "$proof/handoff/m01-private.json") || return
    [[ $receipt =~ ^[0-9a-f-]{36}$ ]] || return 1
    docker cp "$proof/handoff/erasure-ledger.json" "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json" || return
    docker exec -u 0:0 -w /app/apps/server "$web" chown 1000:1000 "storage/app/erasure-ledger/$receipt.json" storage/app/m01-private.json || return
    docker cp "$proof/handoff/archive.tar.gz" "$web:/tmp/m01-protective-archive.tar.gz" || return
    docker exec -u 0:0 "$web" chown 1000:1000 /tmp/m01-protective-archive.tar.gz
}

restore_archive() {
    local web=wayfindr-self-hosting-web-1
    docker exec -w /app/apps/server "$web" php /tmp/m01-seed-restore-s3.php || return
    docker exec -w /app/apps/server "$web" php artisan wayfindr:restore /tmp/m01-protective-archive.tar.gz --no-interaction
}

run_step handoff_check check_bundle
run_step runtime bash "$harness/setup-runtime-classic.sh"
source "$harness/release-config.sh"
run_step caddy_custody restore_caddy_custody
cp "$proof/handoff/seaweedfs-4.55-linux-amd64.tar.gz" "$proof/seaweedfs-4.55-linux-amd64.tar.gz"
run_step source_install bash "$harness/setup-restore-source-patch.sh"
run_step s3_start bash "$harness/configure-s3-patch.sh"
run_step original_keys restore_keys
run_step restore_inputs copy_restore_inputs
run_step archive_restore restore_archive
run_step fixture_restored docker exec -w /app/apps/server wayfindr-self-hosting-web-1 php /tmp/m01-verify.php restored
run_step snapshot_restored python3 "$harness/collect-stage.py" restored
run_step restored_roles python3 "$harness/collect-restored-roles.py"
run_step restored_support bash "$harness/run-support-loop-patch.sh" independent_restore "$proof/handoff/operator-password.txt" "$source_tag"
run_step restored_wss bash "$harness/verify-restored-wss.sh"
run_step compare_source_restore python3 "$harness/compare-restored.py"
if [[ $release_span == long ]]; then
    run_step m08_restored_writers python3 /root/m08-amd64/writer.py restored
fi
printf 'M01 independent restore passed; cold boot remains.\n'
