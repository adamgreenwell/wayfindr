#!/usr/bin/env bash
# Execute one M04 owner in separate fresh Ubuntu 24.04 AMD64 KVM guests.
set -euo pipefail
umask 077
owner=${WAYFINDR_M04_OWNER:?owner required}
store=${WAYFINDR_M04_STORE:-classic}
[[ $owner == external-docker || $owner == source-build || $owner == deployment-platform || $owner == host-php ]]
[[ $store == classic || $store == containerd ]]
if [[ $owner == host-php ]]; then [[ $store == classic ]]; fi
[[ ${GITHUB_ACTIONS:-} == true && $(uname -m) == x86_64 ]]
[[ -c /dev/kvm && -r /dev/kvm && -w /dev/kvm ]]
workdir=${WAYFINDR_M04_DIR:-$(mktemp -d)}
install -d -m 0700 "$workdir" "$workdir/public"
pair_started_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
base_url=https://cloud-images.ubuntu.com/noble/current
image=noble-server-cloudimg-amd64.img
curl --fail --location --retry 3 --silent --show-error "$base_url/SHA256SUMS" -o "$workdir/SHA256SUMS"
expected_sha=$(awk '$2 == "*noble-server-cloudimg-amd64.img" || $2 == "noble-server-cloudimg-amd64.img" {print $1}' "$workdir/SHA256SUMS")
[[ $expected_sha =~ ^[0-9a-f]{64}$ ]]
curl --fail --location --retry 3 --silent --show-error "$base_url/$image" -o "$workdir/$image"
printf '%s  %s\n' "$expected_sha" "$workdir/$image" | sha256sum --check --status
ssh-keygen -q -t ed25519 -N '' -f "$workdir/guest_key"
ssh_options=(-q -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=no
  -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -i "$workdir/guest_key" -p 2222)
scp_options=(-q -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=no
  -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -i "$workdir/guest_key" -P 2222)
guest_ssh() { ssh "${ssh_options[@]}" evidence@127.0.0.1 "$@"; }
guest_pid=''
stop_guest() {
  if [[ -n "$guest_pid" ]] && kill -0 "$guest_pid" 2>/dev/null; then
    guest_ssh 'sudo poweroff' >/dev/null 2>&1 || true
    for _ in {1..30}; do
      kill -0 "$guest_pid" 2>/dev/null || break
      sleep 1
    done
    if kill -0 "$guest_pid" 2>/dev/null; then
      kill "$guest_pid" 2>/dev/null || true
      for _ in {1..10}; do
        kill -0 "$guest_pid" 2>/dev/null || break
        sleep 1
      done
    fi
  fi
  guest_pid=''
}
trap 'stop_guest' EXIT

start_guest() {
  local name=$1
  qemu-img create -q -f qcow2 -b "$workdir/$image" -F qcow2 "$workdir/$name.qcow2"
  # Cloud-init grows the root filesystem on first boot. The overlay remains
  # sparse on the runner, while the guest has room for published OCI images.
  guest_disk=20G
  guest_ram=4096
  if [[ $owner == source-build ]]; then guest_disk=36G; guest_ram=6144; fi
  qemu-img resize -q "$workdir/$name.qcow2" "$guest_disk"
  cat > "$workdir/$name-user-data" <<EOF
#cloud-config
hostname: $name
ssh_pwauth: false
users:
  - name: evidence
    shell: /bin/bash
    groups: [sudo]
    sudo: ["ALL=(ALL) NOPASSWD:ALL"]
    lock_passwd: true
    ssh_authorized_keys:
      - $(cat "$workdir/guest_key.pub")
EOF
  printf 'instance-id: wayfindr-%s\nlocal-hostname: %s\n' "$name" "$name" > "$workdir/$name-meta-data"
  cloud-localds "$workdir/$name-seed.img" "$workdir/$name-user-data" "$workdir/$name-meta-data"
  qemu-system-x86_64 -daemonize -pidfile "$workdir/$name.pid" \
    -machine q35,accel=kvm -cpu host -smp 2 -m "$guest_ram" -display none -monitor none \
    -serial "file:$workdir/$name-boot.log" \
    -drive "file=$workdir/$name.qcow2,if=virtio,format=qcow2" \
    -drive "file=$workdir/$name-seed.img,if=virtio,format=raw,readonly=on" \
    -netdev 'user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22' \
    -device virtio-net-pci,netdev=net0
  guest_pid=$(cat "$workdir/$name.pid")
  local ready=false
  for _ in {1..180}; do
    if ! kill -0 "$guest_pid" 2>/dev/null; then
      echo "$name exited before SSH became ready." >&2
      return 1
    fi
    if guest_ssh 'test -s /etc/machine-id && cloud-init status --wait >/dev/null' 2>/dev/null; then
      ready=true
      break
    fi
    sleep 2
  done
  if [[ "$ready" != true ]]; then
    echo "$name did not finish first boot within six minutes." >&2
    return 1
  fi
}

check_docker_guest() {
  guest_ssh "sudo env WAYFINDR_M01_STORE=$store bash -s" <<'GUEST'
set -euo pipefail
[[ $WAYFINDR_M01_STORE == classic || $WAYFINDR_M01_STORE == containerd ]]
export DEBIAN_FRONTEND=noninteractive
stage=guest_disk
trap 'printf "Docker guest preflight failed at %s.\n" "$stage" >&2' ERR
test "$(df --output=avail -B1 /var/lib | tail -1)" -ge 8589934592
stage=ubuntu_packages
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl
stage=docker_repository
install -d -m 0755 /etc/apt/keyrings
curl --proto '=https' --tlsv1.2 -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod 0644 /etc/apt/keyrings/docker.asc
cat >/etc/apt/sources.list.d/docker.sources <<'EOF'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
apt-get update -qq
docker_version='5:29.1.3-1~ubuntu.24.04~noble'
stage=docker_version
apt-cache madison docker-ce | awk '{print $3}' | grep -Fqx "$docker_version"
stage=docker_install
install -d -m 0755 /etc/docker
if [[ $WAYFINDR_M01_STORE == classic ]]; then
  printf '%s\n' '{"features":{"containerd-snapshotter":false},"storage-driver":"overlay2"}' >/etc/docker/daemon.json
else
  printf '%s\n' '{"features":{"containerd-snapshotter":true}}' >/etc/docker/daemon.json
fi
apt-get install -y -qq --no-install-recommends "docker-ce=$docker_version" "docker-ce-cli=$docker_version" containerd.io docker-buildx-plugin docker-compose-plugin
stage=docker_service
systemctl enable --now docker.service
systemctl restart docker.service
test "$(systemctl is-active docker)" = active
stage=image_store
docker info --format '{{json .}}' | python3 -c 'import json,os,sys; info=json.load(sys.stdin); status=dict(info["DriverStatus"] or ()); store=os.environ["WAYFINDR_M01_STORE"]; assert (info["Driver"]=="overlay2" and "driver-type" not in status) if store=="classic" else status.get("driver-type")=="io.containerd.snapshotter.v1"'
stage=empty_inventory
test -z "$(docker ps -aq)"
stage=report
python3 - <<'PY'
import json
import os
import shutil
import subprocess
print(json.dumps({
    'engine': subprocess.check_output(['docker', 'version', '--format', '{{.Server.Version}}'], text=True).strip(),
    'compose': subprocess.check_output(['docker', 'compose', 'version', '--short'], text=True).strip(),
    'store': 'classic overlay2' if os.environ['WAYFINDR_M01_STORE']=='classic' else 'containerd',
    'free_bytes': shutil.disk_usage('/var/lib').free,
    'empty': True,
}, sort_keys=True))
PY
GUEST
}

check_guest() {
  local name=$1
  local os arch virt machine_id
  os=$(guest_ssh '. /etc/os-release; printf %s "$VERSION_ID"')
  arch=$(guest_ssh 'uname -m')
  virt=$(guest_ssh 'systemd-detect-virt --vm')
  machine_id=$(guest_ssh 'cat /etc/machine-id')
  if [[ "$os" != 24.04 || "$arch" != x86_64 || "$virt" != kvm || ! "$machine_id" =~ ^[0-9a-f]{32}$ ]]; then
    echo "$name failed the Ubuntu 24.04 AMD64 KVM identity check." >&2
    return 1
  fi
  printf '%s\n' "$machine_id"
}

copy_harness() {
  scp "${scp_options[@]}" -r scripts/smoke/m01-amd64 scripts/smoke/m03-amd64 \
    scripts/smoke/m04-amd64 evidence@127.0.0.1:
  scp "${scp_options[@]}" scripts/smoke/support-loop.sh \
    evidence@127.0.0.1:m01-amd64/support-loop.sh
  guest_ssh 'sudo install -d -m 0700 /root/m01-amd64 /root/m03-amd64 /root/m04-amd64 && sudo cp -a /home/evidence/m01-amd64/. /root/m01-amd64/ && sudo cp -a /home/evidence/m03-amd64/. /root/m03-amd64/ && sudo cp -a /home/evidence/m04-amd64/. /root/m04-amd64/ && sudo chmod -R go-rwx /root/m01-amd64 /root/m03-amd64 /root/m04-amd64'
  guest_ssh "sudo sh -c 'printf %s $store > /root/m01-amd64/store'"
  guest_ssh "sudo sh -c 'printf identity > /root/m01-amd64/span'"
  guest_ssh "sudo sh -c 'printf %s $owner > /root/m04-amd64/owner'"
}
public_receipt() {
  local name=$1
  [[ $name =~ ^[a-z0-9-]+\.json$ ]]
  guest_ssh "sudo cat /var/tmp/wayfindr-m04-public/$name" >"$workdir/public/$name"
  python3 -m json.tool "$workdir/public/$name" >/dev/null
}
check_host_guest() {
  guest_ssh 'test ! -e /usr/bin/docker && test ! -e /var/run/docker.sock && ! command -v docker >/dev/null'
}
start_guest source
source_id=$(check_guest source)
source_boot=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id')
if [[ $owner == host-php ]]; then
  check_host_guest
  source_runtime='null'
else
  source_runtime=$(check_docker_guest | tail -1)
fi
copy_harness
if [[ $owner == host-php ]]; then
  guest_ssh 'sudo bash /root/m04-amd64/host-php/run-source.sh'
else
  guest_ssh 'sudo bash /root/m04-amd64/run-source-docker.sh'
fi
public_receipt source.json
if [[ $owner != host-php ]]; then
  public_receipt plan.json
  public_receipt backup.json
  public_receipt owner-install-source.json
  if [[ $owner == deployment-platform ]]; then
    public_receipt portainer-create.json
    public_receipt portainer-reconcile.json
  fi
fi
[[ $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["machine_id"])' "$workdir/public/source.json") == "$source_id" ]]
guest_ssh 'sudo cp /var/tmp/wayfindr-m04-handoff.tar.gz /home/evidence/m04-handoff.tar.gz && sudo cp /var/tmp/wayfindr-m04-handoff.tar.gz.sha256 /home/evidence/m04-handoff.tar.gz.sha256 && sudo chown evidence:evidence /home/evidence/m04-handoff.tar.gz*'
scp "${scp_options[@]}" evidence@127.0.0.1:m04-handoff.tar.gz "$workdir/m04-handoff.tar.gz"
scp "${scp_options[@]}" evidence@127.0.0.1:m04-handoff.tar.gz.sha256 "$workdir/m04-handoff.tar.gz.sha256"
handoff_sha=$(cat "$workdir/m04-handoff.tar.gz.sha256")
[[ $handoff_sha =~ ^[0-9a-f]{64}$ ]]
[[ $(sha256sum "$workdir/m04-handoff.tar.gz" | cut -d' ' -f1) == "$handoff_sha" ]]
stop_guest
start_guest restore
restore_id=$(check_guest restore)
[[ $restore_id != "$source_id" ]]
restore_boot_before=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id')
if [[ $owner == host-php ]]; then
  check_host_guest
  restore_runtime='null'
else
  restore_runtime=$(check_docker_guest | tail -1)
fi
copy_harness
scp "${scp_options[@]}" "$workdir/m04-handoff.tar.gz" evidence@127.0.0.1:m04-handoff.tar.gz
scp "${scp_options[@]}" "$workdir/m04-handoff.tar.gz.sha256" evidence@127.0.0.1:m04-handoff.tar.gz.sha256
guest_ssh 'sudo install -m 0600 /home/evidence/m04-handoff.tar.gz /var/tmp/wayfindr-m04-handoff.tar.gz && sudo install -m 0600 /home/evidence/m04-handoff.tar.gz.sha256 /var/tmp/wayfindr-m04-handoff.tar.gz.sha256'
if [[ $owner == host-php ]]; then
  guest_ssh 'sudo bash /root/m04-amd64/host-php/run-restore.sh'
else
  guest_ssh 'sudo bash /root/m04-amd64/run-restore-docker.sh'
fi
reboot_requested_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
guest_ssh 'sudo systemctl reboot' >/dev/null 2>&1 || true
rebooted=false
for _ in {1..180}; do
  if boot_now=$(guest_ssh 'cloud-init status --wait >/dev/null && cat /proc/sys/kernel/random/boot_id' 2>/dev/null); then
    if [[ $boot_now =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ && $boot_now != "$restore_boot_before" ]]; then
      reboot_observed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      rebooted=true
      break
    fi
  fi
  sleep 2
done
[[ $rebooted == true ]]
if [[ $owner == host-php ]]; then
  guest_ssh 'sudo bash /root/m04-amd64/host-php/verify-after-boot.sh'
else
  guest_ssh 'sudo bash /root/m04-amd64/verify-after-boot-docker.sh'
fi
public_receipt restore.json
if [[ $owner != host-php ]]; then
  public_receipt owner-install-restore.json
  if [[ $owner == deployment-platform ]]; then public_receipt portainer-boot.json; fi
fi
[[ $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["machine_id"])' "$workdir/public/restore.json") == "$restore_id" ]]
[[ $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["boot_id_after"])' "$workdir/public/restore.json") == "$boot_now" ]]
stop_guest
pair_finished_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 - "$workdir/public/vm.json" "$owner" "$store" "$source_id" "$source_boot" "$restore_id" "$restore_boot_before" "$boot_now" "$handoff_sha" "$source_runtime" "$restore_runtime" "$reboot_requested_at" "$reboot_observed_at" "$pair_started_at" "$pair_finished_at" <<'PYVM'
import json,sys
from pathlib import Path
out=Path(sys.argv[1])
owner,store,source_id,source_boot,restore_id,restore_before,restore_after,handoff_sha=sys.argv[2:10]
source_runtime,restore_runtime=map(json.loads,sys.argv[10:12])
result={'schema':1,'owner':owner,'store':None if owner=='host-php' else store,
  'source_machine_id':source_id,'source_boot_id':source_boot,
  'restore_machine_id':restore_id,'restore_boot_id_before':restore_before,
  'restore_boot_id_after':restore_after,'private_handoff_sha256':handoff_sha,
  'source_docker':source_runtime,'restore_docker':restore_runtime,
  'reboot_requested_at':sys.argv[12],'reboot_observed_at':sys.argv[13],
  'pair_started_at':sys.argv[14],'pair_finished_at':sys.argv[15]}
assert source_id!=restore_id and restore_before!=restore_after
if owner=='host-php': assert source_runtime is None and restore_runtime is None
else:
    assert all(item['engine']=='29.1.3' and item['empty'] for item in (source_runtime,restore_runtime))
out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print('M04 owner pair completed with separate AMD64 KVM source and restore guests.')
PYVM
