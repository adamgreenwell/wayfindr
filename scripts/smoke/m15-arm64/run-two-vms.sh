#!/usr/bin/env bash
# Native Apple Silicon M15 qualification: one disposable source VM and one
# distinct, empty restore VM. GitHub Actions and local runs use merged main.
set -euo pipefail
umask 077

if (( BASH_VERSINFO[0] < 4 )); then
  echo 'ARM64 M15 qualification requires Bash 4 or newer.' >&2
  exit 1
fi

case "$#:${1:-}" in
  0:) execution_source=github_actions ;;
  1:--local) execution_source=local ;;
  *) echo 'Usage: run-two-vms.sh [--local]' >&2; exit 2 ;;
esac

store=${WAYFINDR_M15_ARM64_STORE:?select classic or containerd}
[[ $store == classic || $store == containerd ]]
[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]]
command -v limactl >/dev/null
command -v python3 >/dev/null
command -v shasum >/dev/null
harness_commit=$(git rev-parse --verify HEAD)
if [[ $execution_source == local ]]; then
  [[ ${GITHUB_ACTIONS:-} != true ]]
  unset WAYFINDR_M01_GITHUB_API_TOKEN
  changes=$(git status --porcelain=v1 --untracked-files=all --ignored=matching)
  if [[ -n $changes ]]; then
    echo 'Local qualification requires a clean checkout.' >&2
    exit 1
  fi
  official_main=$(git ls-remote --exit-code https://github.com/adamgreenwell/wayfindr.git refs/heads/main)
  if [[ $official_main != "$harness_commit"$'\trefs/heads/main' ]]; then
    echo 'Local qualification requires the current published main commit.' >&2
    exit 1
  fi
else
  [[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_OS:-} == macOS && ${RUNNER_ARCH:-} == ARM64 ]]
  if [[ -z ${WAYFINDR_M01_GITHUB_API_TOKEN:-} || ${#WAYFINDR_M01_GITHUB_API_TOKEN} -gt 1024 ]]; then
    echo 'Scoped GitHub API token unavailable.' >&2
    exit 1
  fi
fi

workdir=${WAYFINDR_M15_ARM64_DIR:-$(mktemp -d)}
mkdir -p -m 0700 "$workdir/public"
workdir=$(cd "$workdir" && pwd -P)
python3 scripts/smoke/m15-arm64/materialize.py --source-root "$PWD" --output "$workdir/harness"
cp scripts/smoke/support-loop.sh "$workdir/harness/m01-arm64/support-loop.sh"
cp scripts/self-host/update_vm_preflight.py "$workdir/harness/m01-arm64/scoped-public-fetch.py"

token_file="$workdir/github-api-token"
(set -C; printf '%s' "${WAYFINDR_M01_GITHUB_API_TOKEN:-}" >"$token_file")
unset WAYFINDR_M01_GITHUB_API_TOKEN

instance=''
cleanup() {
  local status=$?
  if [[ -n $instance ]]; then
    limactl stop --force --tty=false "$instance" >/dev/null 2>&1 || true
    if ! limactl delete --force --tty=false "$instance" >/dev/null 2>&1; then
      echo 'M15 ARM64 disposable VM deletion failed.' >&2
      status=1
    fi
    instance=''
  fi
  rm -f -- "$token_file" "$workdir/m01-handoff.tar.gz" "$workdir/m01-handoff.sha256"
  rm -rf -- "$workdir/harness"
  exit "$status"
}
trap cleanup EXIT
run_suffix=$(python3 -c 'import secrets; print(secrets.token_hex(5))')
guest_ssh() { limactl shell --tty=false --workdir=/tmp "$instance" bash -c "$1"; }
guest_copy() { limactl copy --backend=scp "$@"; }
check_cloud_init() {
  local status=0 record
  record=$(guest_ssh 'cloud-init status --wait --format json') || status=$?
  if ! python3 scripts/smoke/m15-arm64/cloud_init_status.py "$status" <<<"$record"; then
    echo 'ARM64 guest cloud-init did not finish cleanly.' >&2
    return 1
  fi
}
start_guest() {
  local role=$1
  [[ -z $instance ]]
  instance="wayfindr-m15-$store-$run_suffix-$role"
  limactl start --tty=false --timeout=10m --name="$instance" --arch=aarch64 \
    --vm-type=vz --cpus=2 --memory=4 --disk=25 --mount-none --containerd=none \
    scripts/smoke/m15-arm64/lima.yaml >/dev/null
  check_cloud_init
  guest_ssh 'test -s /etc/machine-id'
}
stop_guest() {
  [[ -n $instance ]]
  limactl stop --force --tty=false "$instance" >/dev/null
  limactl delete --force --tty=false "$instance" >/dev/null
  instance=''
}
check_guest() {
  local version arch virt machine_id
  version=$(guest_ssh '. /etc/os-release; printf %s "$VERSION_ID"')
  arch=$(guest_ssh 'uname -m')
  virt=$(guest_ssh 'systemd-detect-virt --vm')
  machine_id=$(guest_ssh 'cat /etc/machine-id')
  if [[ $version != 24.04 || $arch != aarch64 || -z $virt || $virt == none ||
        ! $machine_id =~ ^[0-9a-f]{32}$ ]]; then
    echo 'ARM64 guest identity check failed.' >&2
    return 1
  fi
  guest_ssh 'test -z "$(findmnt -rn -t virtiofs,9p,fuse.sshfs -o TARGET)"'
  printf '%s\n' "$machine_id"
}
check_docker_guest() {
  guest_ssh "sudo env WAYFINDR_M01_STORE=$store bash -s" <<'GUEST'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
test "$(uname -m)" = aarch64
test "$(df --output=avail -B1 /var/lib | tail -1)" -ge 8589934592
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl
install -d -m 0755 /etc/apt/keyrings
curl --proto '=https' --tlsv1.2 -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod 0644 /etc/apt/keyrings/docker.asc
cat >/etc/apt/sources.list.d/docker.sources <<'EOF'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: arm64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
apt-get update -qq
docker_version='5:29.1.3-1~ubuntu.24.04~noble'
apt-cache madison docker-ce | awk '{print $3}' | grep -Fqx "$docker_version"
install -d -m 0755 /etc/docker
if [[ $WAYFINDR_M01_STORE == classic ]]; then
  printf '%s\n' '{"features":{"containerd-snapshotter":false},"storage-driver":"overlay2"}' >/etc/docker/daemon.json
else
  printf '%s\n' '{"features":{"containerd-snapshotter":true}}' >/etc/docker/daemon.json
fi
apt-get install -y -qq --no-install-recommends "docker-ce=$docker_version" "docker-ce-cli=$docker_version" containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker.service
systemctl restart docker.service
test "$(systemctl is-active docker)" = active
docker info --format '{{json .}}' | python3 -c 'import json,os,sys; info=json.load(sys.stdin); status=dict(info["DriverStatus"] or ()); store=os.environ["WAYFINDR_M01_STORE"]; assert (info["Driver"]=="overlay2" and "driver-type" not in status) if store=="classic" else status.get("driver-type")=="io.containerd.snapshotter.v1"'
test -z "$(docker ps -aq)"
python3 - <<'PY'
import json,os,shutil,subprocess
print(json.dumps({
    "engine": subprocess.check_output(["docker","version","--format","{{.Server.Version}}"],text=True).strip(),
    "compose": subprocess.check_output(["docker","compose","version","--short"],text=True).strip(),
    "store": "classic overlay2" if os.environ["WAYFINDR_M01_STORE"]=="classic" else "containerd",
    "free_bytes": shutil.disk_usage("/var/lib").free,
    "empty": True,
},sort_keys=True))
PY
GUEST
}
copy_harness() {
  guest_copy -r "$workdir/harness/m01-arm64" "$instance:/tmp/"
  guest_copy -r "$workdir/harness/m15-arm64" "$instance:/tmp/"
  guest_ssh 'sudo install -d -m 0700 /root/m01-arm64 /root/m15-arm64 && sudo cp -a /tmp/m01-arm64/. /root/m01-arm64/ && sudo cp -a /tmp/m15-arm64/. /root/m15-arm64/ && sudo chown -R root:root /root/m01-arm64 /root/m15-arm64 && sudo chmod -R go-rwx /root/m01-arm64 /root/m15-arm64'
  # Docker copies these checked-in PHP scripts with their mode intact. The
  # unprivileged app user needs read access to the copies inside the container.
  guest_ssh 'sudo chmod 0644 /root/m01-arm64/m01-{fixture,verify,erase,snapshot,seed-restore-s3}.php'
  guest_ssh "sudo sh -c 'printf %s $store > /root/m01-arm64/store; printf %s m15 > /root/m01-arm64/span'"
}
public_receipt() {
  local name=$1
  local scratch
  [[ $name =~ ^[a-z0-9_-]+\.json$ ]]
  scratch=$(mktemp "$workdir/receipt.XXXXXXXX")
  if ! guest_ssh "sudo cat /var/tmp/wayfindr-m01-proof/$name" >"$scratch"; then
    rm -f -- "$scratch"
    return 1
  fi
  if ! python3 scripts/smoke/m01-amd64/stage-public-receipt.py "$scratch" "$workdir/public/$name"; then
    rm -f -- "$scratch"
    return 1
  fi
}

start_guest source
source_id=$(check_guest)
source_docker=$(check_docker_guest | tail -1)
copy_harness
# Actions pass a short-lived API credential in a root-only file. The empty
# file in local mode tells the same observer to fetch public data anonymously.
guest_ssh 'sudo bash -c "set -C; umask 077; cat > /root/m01-arm64/github-api-token"' <"$token_file"
rm -f -- "$token_file"
guest_ssh 'sudo bash /root/m01-arm64/run-source.sh'
operation=$(guest_ssh 'sudo cat /var/tmp/wayfindr-m01-proof/operator/operation-id.txt')
[[ $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
source_receipts=(source-image.json target-image.json source-projection.json
  native-before.json native-after_fault.json native-after.json native-post_erasure.json
  helper-upgrade.json m15-old-journal-before.json m15-upgrade-complete.json
  m15-old-journal-after.json m15-helper-provenance.json support-loop-updated_source.json
  updated-source-wss.json)
for name in "${source_receipts[@]}"; do public_receipt "$name"; done

handoff_source="/var/tmp/wayfindr-m01-patch-handoff-$operation.tar.gz"
guest_ssh "sudo cp '$handoff_source' /tmp/m01-handoff.tar.gz && sudo sha256sum /tmp/m01-handoff.tar.gz | cut -d' ' -f1 | sudo tee /tmp/m01-handoff.sha256 >/dev/null && sudo chown \$(id -u):\$(id -g) /tmp/m01-handoff.tar.gz /tmp/m01-handoff.sha256 && sudo chmod 0600 /tmp/m01-handoff.tar.gz /tmp/m01-handoff.sha256"
guest_copy "$instance:/tmp/m01-handoff.tar.gz" "$workdir/m01-handoff.tar.gz"
guest_copy "$instance:/tmp/m01-handoff.sha256" "$workdir/m01-handoff.sha256"
handoff_sha=$(cat "$workdir/m01-handoff.sha256")
[[ $handoff_sha =~ ^[0-9a-f]{64}$ ]]
[[ $(shasum -a 256 "$workdir/m01-handoff.tar.gz" | cut -d' ' -f1) == "$handoff_sha" ]]
stop_guest

start_guest restore
restore_id=$(check_guest)
[[ $restore_id != "$source_id" ]]
restore_docker=$(check_docker_guest | tail -1)
copy_harness
guest_copy "$workdir/m01-handoff.tar.gz" "$instance:/tmp/m01-handoff.tar.gz"
guest_copy "$workdir/m01-handoff.sha256" "$instance:/tmp/m01-handoff.sha256"
guest_ssh 'sudo install -m 0600 /tmp/m01-handoff.tar.gz /var/tmp/wayfindr-m01-handoff.tar.gz && sudo install -m 0600 /tmp/m01-handoff.sha256 /var/tmp/wayfindr-m01-handoff.tar.gz.sha256'
guest_ssh 'sudo bash /root/m01-arm64/run-restore.sh'
for name in native-restored.json support-loop-independent_restore.json restored-roles.json restored-wss.json compare-restored.json; do
  public_receipt "$name"
done
restore_boot_before=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id')
reboot_requested_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
guest_ssh 'sudo systemctl reboot' >/dev/null 2>&1 || true
rebooted=false
for _ in {1..180}; do
  if boot_now=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id' 2>/dev/null); then
    if [[ $boot_now =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ &&
          $boot_now != "$restore_boot_before" ]] && check_cloud_init 2>/dev/null; then
      reboot_observed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      rebooted=true
      break
    fi
  fi
  sleep 2
done
[[ $rebooted == true && $(check_guest) == "$restore_id" ]]
guest_ssh 'sudo bash /root/m01-arm64/verify-restore-after-boot.sh'
public_receipt restore-post-restart-boot.json
python3 - "$workdir/public/restore-post-restart-boot.json" "$reboot_requested_at" "$reboot_observed_at" "$restore_boot_before" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1]); record=json.loads(path.read_text())
assert sys.argv[2] <= sys.argv[3] and record["boot_id"] != sys.argv[4]
record["reboot_requested_at"]=sys.argv[2]
record["reboot_observed_at"]=sys.argv[3]
path.write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
PY
stop_guest

template="docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-minor-arm64-classic-schema2.json"
if [[ $store == containerd ]]; then
  template="docs/self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json"
fi
case_file="$workdir/public/m15-arm64-$store-old-app-new-helper-schema2.json"
python3 "$workdir/harness/m01-arm64/build-schema2-patch.py" \
  --evidence-dir "$workdir/public" --template "$template" --store "$store" \
  --span m15 --output "$case_file"
set +e
validation=$(python3 scripts/self-host/update_vm_evidence.py "$case_file" 2>&1)
validation_code=$?
set -e
if [[ $validation_code != 2 ]] || ! python3 - "$validation" <<'PY'
import json,sys
value=json.loads(sys.argv[1])
assert value["schema"]==2 and value["scenario_count"]==1
assert set(value["issues"])=={"image_store_matrix_unverified","qualification_limited","scenario_missing","reboot_unverified"}
assert "old_app_new_helper" not in value["missing_scenarios"]
PY
then
  echo 'M15 ARM64 local evidence validation failed.' >&2
  exit 1
fi
python3 - "$workdir/public/report.json" "$case_file" "$source_id" "$restore_id" "$handoff_sha" "$source_docker" "$restore_docker" "$store" "$execution_source" "$harness_commit" <<'PY'
import hashlib,json,sys
from pathlib import Path
report=Path(sys.argv[1]); case=Path(sys.argv[2])
source=json.loads(sys.argv[6]); restore=json.loads(sys.argv[7])
store="classic overlay2" if sys.argv[8]=="classic" else "containerd"
assert all(guest["engine"]=="29.1.3" and guest["store"]==store and guest["empty"]
           for guest in (source,restore))
result={"schema":1,"scope":"m15_old_app_new_helper_arm64_"+sys.argv[8],
        "execution_source":sys.argv[9],"harness_commit":sys.argv[10],
        "source_machine_id":sys.argv[3],"restore_machine_id":sys.argv[4],
        "private_handoff_sha256":sys.argv[5],
        "schema2_sha256":hashlib.sha256(case.read_bytes()).hexdigest(),
        "source_docker":source,"restore_docker":restore,
        "independent_cold_boot":True,"local_case_issues":[],
        "full_matrix_complete":False,"managed_update_cases_added":0,
        "proposed_matrix_cases":1,"evidence_review_pending":True}
report.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print("Published ARM64/"+sys.argv[8]+" M15 and independent restore passed; evidence review pending.")
PY
