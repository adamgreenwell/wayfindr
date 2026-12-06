#!/usr/bin/env bash
# Fresh AMD64 VM: ordinary no-force restore of the refused source's archive.
set -euo pipefail
umask 077

test "$(id -u)" -eq 0
test "$(uname -m)" = x86_64
test "$(cat /root/m01-amd64/span)" = identity
proof=/var/tmp/wayfindr-m01-proof
bundle=/var/tmp/wayfindr-m03-handoff.tar.gz
install -d -m 0700 "$proof" "$proof/logs" "$proof/handoff"

run_step() {
    local name=$1
    shift
    local log="$proof/logs/$name.log"
    test ! -e "$log"
    if "$@" >"$log" 2>&1; then
        printf 'M03 restore stage passed: %s\n' "$name"
    else
        local code=$?
        if [[ $name == caddy_custody ]]; then
            grep -E '^M03_CADDY_STAGE (stop|remove|extract|ownership|install_config|install_ca|refresh_trust|validate|start|expected_leaf|leaf_readback|leaf_verify) failed \([0-9]{1,3}\)$' "$log" | tail -1 >&2 || true
            grep -E '^M03_CADDY_EXTRACT_REASON (archive_unavailable|destination_missing|archive_corrupt|no_space|permission_denied|path_conflict|read_only|metadata_restore|path_missing|unclassified)$' "$log" | tail -1 >&2 || true
        fi
        printf 'M03 restore stage failed: %s (exit %s).\n' "$name" "$code" >&2
        return "$code"
    fi
}

caddy_step() {
    local stage=$1 code
    shift
    if [[ $stage == extract ]]; then
        local private_log="$proof/logs/caddy-extract-private.log" reason=unclassified
        if "$@" >"$private_log" 2>&1; then
            return 0
        else
            code=$?
        fi
        if [[ ! -r "$proof/handoff/source-caddy-private-before.tar.gz" ]]; then
            reason=archive_unavailable
        elif [[ ! -d /var/lib/caddy ]]; then
            reason=destination_missing
        elif ! tar -tzf "$proof/handoff/source-caddy-private-before.tar.gz" \
            >/dev/null 2>"$proof/logs/caddy-list-private.log"; then
            reason=archive_corrupt
        elif grep -Eq 'No space left on device|Disk quota exceeded' "$private_log"; then
            reason=no_space
        elif grep -Eq 'Cannot utime|Cannot change ownership|Cannot change permissions' "$private_log"; then
            reason=metadata_restore
        elif grep -Eq 'Permission denied|Operation not permitted' "$private_log"; then
            reason=permission_denied
        elif grep -Eq 'Read-only file system' "$private_log"; then
            reason=read_only
        elif grep -Eq 'File exists|Is a directory|Not a directory' "$private_log"; then
            reason=path_conflict
        elif grep -Eq 'No such file or directory' "$private_log"; then
            reason=path_missing
        fi
        printf 'M03_CADDY_EXTRACT_REASON %s\n' "$reason" >&2
        printf 'M03_CADDY_STAGE %s failed (%s)\n' "$stage" "$code" >&2
        return "$code"
    elif "$@"; then
        return 0
    else
        code=$?
        printf 'M03_CADDY_STAGE %s failed (%s)\n' "$stage" "$code" >&2
        return "$code"
    fi
}

check_bundle() {
    python3 - "$bundle" "$bundle.sha256" "$proof/handoff" <<'PY'
import hashlib,os,pathlib,re,sys,tarfile
bundle,checksum,out=map(pathlib.Path,sys.argv[1:])
expected=checksum.read_text().strip()
assert re.fullmatch(r'[0-9a-f]{64}',expected)
with bundle.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest()==expected
with tarfile.open(bundle,'r:gz') as archive:
    members=archive.getmembers()
    files=[m for m in members if m.name!='./']
    assert len(files)==24 and len(members)==25
    assert all(m.isfile() and re.fullmatch(r'\./[A-Za-z0-9_.-]+',m.name)
               and 0<m.size<=128*1024*1024 for m in files)
    assert len({m.name for m in files})==len(files)
    for member in files:
        source=archive.extractfile(member)
        assert source is not None
        fd=os.open(out/member.name[2:],os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with source,os.fdopen(fd,'wb') as dest:
            while data:=source.read(1024*1024):
                dest.write(data)
PY
    operation=$(jq -er .operation_id "$proof/handoff/identity-refusal-receipt.json")
    [[ $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
    PYTHONDONTWRITEBYTECODE=1 python3 /root/m03-amd64/check-handoff.py \
        "$proof/handoff" "$operation" >/dev/null
    printf '%s\n' "$operation" >"$proof/operation-id.txt"
}

restore_caddy_custody() {
    caddy_step stop systemctl stop caddy || return $?
    caddy_step remove rm -rf /var/lib/caddy/.local/share/caddy || return $?
    caddy_step extract tar -C /var/lib/caddy -xzf \
        "$proof/handoff/source-caddy-private-before.tar.gz" || return $?
    caddy_step ownership chown -R caddy:caddy /var/lib/caddy/.local || return $?
    caddy_step install_config install -m 0644 "$proof/handoff/source-Caddyfile" \
        /etc/caddy/Caddyfile || return $?
    caddy_step install_ca install -m 0644 "$proof/handoff/source-host-root.crt" \
        /usr/local/share/ca-certificates/wayfindr-m01-lab.crt || return $?
    caddy_step refresh_trust update-ca-certificates >/dev/null || return $?
    caddy_step validate caddy validate --config /etc/caddy/Caddyfile \
        --adapter caddyfile >/dev/null || return $?
    caddy_step start systemctl start caddy || return $?
    local expected observed ip ready=false
    expected=$(caddy_step expected_leaf jq -er .host_leaf_der_sha256 \
        "$proof/handoff/native-before.json") || return $?
    ip=$(caddy_step leaf_readback cat "$proof/guest-ip") || return $?
    for _ in {1..15}; do
        if observed=$(timeout 5s openssl s_client -connect "$ip:8443" \
            -verify_ip "$ip" -verify_return_error </dev/null 2>/dev/null |
            openssl x509 -outform der | sha256sum | cut -d' ' -f1); then
            ready=true
            break
        fi
        sleep 1
    done
    if [[ $ready != true ]]; then
        printf 'M03_CADDY_STAGE leaf_readback failed (1)\n' >&2
        return 1
    fi
    if [[ $observed != "$expected" ]]; then
        printf 'M03_CADDY_STAGE leaf_verify failed (1)\n' >&2
        return 1
    fi
}

restore_keys() {
    python3 - "$proof/handoff/keys.json" /opt/wayfindr/.env <<'PY'
import json,pathlib,sys
keys=json.loads(pathlib.Path(sys.argv[1]).read_text())
assert keys['schema']==1 and len(keys['previous'])==1
path=pathlib.Path(sys.argv[2]); lines=path.read_text().splitlines()
values={'APP_KEY':keys['current'],'APP_PREVIOUS_KEYS':','.join(keys['previous'])}
assert all(value.startswith('base64:') and '\n' not in value for value in values.values())
for key,value in values.items():
    matching=[i for i,line in enumerate(lines) if line.startswith(key+'=')]
    if key=='APP_PREVIOUS_KEYS' and not matching:
        lines.append(key+'='+value)
    else:
        assert len(matching)==1
        lines[matching[0]]=key+'='+value
path.write_text('\n'.join(lines)+'\n');path.chmod(0o600)
PY
    cd /opt/wayfindr
    docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 120 \
        --no-deps --force-recreate web queue backup-queue scheduler reverb >/dev/null
}

copy_restore_inputs() {
    local web=wayfindr-self-hosting-web-1
    for script in m01-verify.php m01-snapshot.php m01-seed-restore-s3.php; do
        docker cp "/root/m01-amd64/$script" "$web:/tmp/$script"
    done
    docker exec -u 0:0 -w /app/apps/server "$web" \
        install -d -m 0770 -o 1000 -g 1000 storage/app/erasure-ledger
    docker cp "$proof/handoff/m01-private.json" \
        "$web:/app/apps/server/storage/app/m01-private.json"
    local receipt
    receipt=$(jq -er .erasure_receipt "$proof/handoff/m01-private.json")
    [[ $receipt =~ ^[0-9a-f-]{36}$ ]]
    docker cp "$proof/handoff/erasure-ledger.json" \
        "$web:/app/apps/server/storage/app/erasure-ledger/$receipt.json"
    docker exec -u 0:0 -w /app/apps/server "$web" chown 1000:1000 \
        "storage/app/erasure-ledger/$receipt.json" storage/app/m01-private.json
    docker cp "$proof/handoff/archive.tar.gz" "$web:/tmp/m03-ordinary-archive.tar.gz"
    docker exec -u 0:0 "$web" chown 1000:1000 /tmp/m03-ordinary-archive.tar.gz
}

restore_archive() {
    local web=wayfindr-self-hosting-web-1
    docker exec -w /app/apps/server "$web" php /tmp/m01-seed-restore-s3.php
    docker exec -w /app/apps/server "$web" php artisan wayfindr:restore \
        /tmp/m03-ordinary-archive.tar.gz --no-interaction
}

run_step handoff_check check_bundle
run_step runtime bash /root/m01-amd64/setup-runtime-classic.sh
source /root/m01-amd64/release-config.sh
run_step caddy_custody restore_caddy_custody
cp "$proof/handoff/seaweedfs-4.55-linux-amd64.tar.gz" \
    "$proof/seaweedfs-4.55-linux-amd64.tar.gz"
run_step source_install bash /root/m01-amd64/setup-restore-source-patch.sh
run_step s3_start bash /root/m01-amd64/configure-s3-patch.sh
run_step original_keys restore_keys
run_step restore_inputs copy_restore_inputs
run_step archive_restore restore_archive
run_step fixture_restored docker exec -w /app/apps/server \
    wayfindr-self-hosting-web-1 php /tmp/m01-verify.php restored
run_step snapshot_restored python3 /root/m01-amd64/collect-stage.py restored
run_step restored_roles python3 /root/m01-amd64/collect-restored-roles.py
run_step restored_support bash /root/m01-amd64/run-support-loop-patch.sh \
    independent_restore "$proof/handoff/operator-password.txt" "$source_tag"
run_step restored_wss bash /root/m01-amd64/verify-restored-wss.sh
run_step compare_source_restore python3 /root/m01-amd64/compare-restored.py
echo 'M03 independent ordinary restore passed; cold boot remains.'
