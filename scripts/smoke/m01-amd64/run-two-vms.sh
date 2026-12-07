#!/usr/bin/env bash
# Run one published AMD64 M01 span in separate source and restore VMs.
set -euo pipefail

store=${WAYFINDR_M01_AMD64_STORE:-classic}
[[ $store == classic || $store == containerd ]]
span=${WAYFINDR_M01_AMD64_SPAN:-patch}
[[ $span == patch || $span == minor || $span == skipped || $span == identity || $span == failures || $span == disk || $span == backup || $span == network || $span == restart || $span == long || $span == duplicate || $span == conflict || $span == reboot || $span == migration || $span == m14 || $span == m15 || $span == stale || $span == origin || $span == realtime ]]
m13=false
if [[ $span == stale || $span == origin || $span == realtime ]]; then m13=true; fi
scenario_id=stable_$span
if [[ $span == skipped ]]; then scenario_id=skipped_span; fi
if [[ $span == identity ]]; then scenario_id=legacy_identity; fi
if [[ $span == failures ]]; then scenario_id=metadata_failure; fi
if [[ $span == disk || $span == backup ]]; then scenario_id=${span}_failure; fi
if [[ $span == network ]]; then scenario_id=browser_network_loss; fi
if [[ $span == restart ]]; then scenario_id=helper_restart; fi
if [[ $span == long ]]; then scenario_id=long_jobs; fi
if [[ $span == m14 ]]; then scenario_id=authorization; fi
if [[ $span == m15 ]]; then scenario_id=old_app_new_helper; fi
if [[ $span == duplicate ]]; then scenario_id=duplicate_requests; fi
if [[ $span == conflict ]]; then scenario_id=conflicting_operations; fi
if [[ $span == reboot ]]; then scenario_id=vm_reboot; fi
if [[ $span == migration ]]; then scenario_id=interrupted_migration; fi
if [[ $m13 == true ]]; then
  case $span in
    stale) scenario_id=stale_services; fault_name=stale-services ;;
    origin) scenario_id=broken_origin; fault_name=broken-origin ;;
    realtime) scenario_id=broken_realtime; fault_name=broken-realtime ;;
  esac
fi
if [[ $store == classic ]]; then
  store_label='classic overlay2'
  if [[ $span == patch ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-patch-arm64-classic-schema2.json
  elif [[ $span == minor || $span == m15 ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-minor-arm64-classic-schema2.json
  elif [[ $span == skipped ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m02-skipped-span-arm64-classic-schema2.json
  elif [[ $span == failures ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m05-metadata-and-pull-failure-arm64-classic-schema2.json
  elif [[ $span == disk || $span == backup ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-04-m06-$span-failure-arm64-classic-schema2.json"
  elif [[ $span == network ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m09-browser-network-loss-arm64-classic-schema2.json
  elif [[ $span == restart ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m10-helper-restart-arm64-classic-schema2.json
  elif [[ $span == long ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m08-long-jobs-arm64-classic-schema2.json
  elif [[ $span == duplicate || $span == conflict ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-04-m07-$(if [[ $span == duplicate ]]; then echo duplicate-requests; else echo conflicting-operations; fi)-arm64-classic-schema2.json"
  elif [[ $span == reboot ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m11-vm-reboot-arm64-classic-schema2.json
  elif [[ $span == migration ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m12-interrupted-migration-arm64-classic-schema2.json
  elif [[ $m13 == true ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-05-m13-$fault_name-arm64-classic-schema2.json"
    if [[ $span == realtime ]]; then template=docs/self-hosting/evidence/managed-update/2026-12-04-m13-broken-realtime-arm64-classic-schema2.json; fi
    success_template=docs/self-hosting/evidence/managed-update/2026-12-04-m10-helper-restart-arm64-classic-schema2.json
  else
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-classic-schema2.json
  fi
else
  store_label='containerd'
  if [[ $span == patch ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-patch-arm64-containerd-schema2.json
  elif [[ $span == minor || $span == m15 ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json
  elif [[ $span == skipped ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m02-skipped-span-arm64-containerd-schema2.json
  elif [[ $span == failures ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m05-metadata-and-pull-failure-arm64-containerd-schema2.json
  elif [[ $span == disk || $span == backup ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-05-m06-$span-failure-arm64-containerd-schema2.json"
  elif [[ $span == network ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m09-browser-network-loss-arm64-containerd-schema2.json
  elif [[ $span == restart ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m10-helper-restart-arm64-containerd-schema2.json
  elif [[ $span == long ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m08-long-jobs-arm64-containerd-schema2.json
  elif [[ $span == duplicate || $span == conflict ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-05-m07-$(if [[ $span == duplicate ]]; then echo duplicate-requests; else echo conflicting-operations; fi)-arm64-containerd-schema2.json"
  elif [[ $span == reboot ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m11-vm-reboot-arm64-containerd-schema2.json
  elif [[ $span == migration ]]; then
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m12-interrupted-migration-arm64-containerd-schema2.json
  elif [[ $m13 == true ]]; then
    template="docs/self-hosting/evidence/managed-update/2026-12-05-m13-$fault_name-arm64-containerd-schema2.json"
    success_template=docs/self-hosting/evidence/managed-update/2026-12-05-m10-helper-restart-arm64-containerd-schema2.json
  else
    template=docs/self-hosting/evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-containerd-schema2.json
  fi
fi
if [[ $span == m14 ]]; then
  template="docs/self-hosting/evidence/managed-update/2026-12-$(if [[ $store == classic ]]; then echo 04; else echo 05; fi)-m14-authorization-protocol-arm64-$store-schema2.json"
fi
case_file="m01-amd64-$store-schema2.json"
if [[ $span == minor ]]; then case_file="m01-amd64-$store-minor-schema2.json"; fi
if [[ $span == skipped ]]; then case_file="m02-amd64-$store-skipped-schema2.json"; fi
if [[ $span == identity ]]; then case_file="m03-amd64-$store-identity-schema2.json"; fi
if [[ $span == failures ]]; then case_file="m05-amd64-$store-failures-schema2.json"; fi
if [[ $span == disk || $span == backup ]]; then case_file="m06-amd64-$store-${span}-failure-schema2.json"; fi
if [[ $span == network ]]; then case_file="m09-amd64-$store-browser-network-loss-schema2.json"; fi
if [[ $span == restart ]]; then case_file="m10-amd64-$store-helper-restart-schema2.json"; fi
if [[ $span == long ]]; then case_file="m08-amd64-$store-long-jobs-schema2.json"; fi
if [[ $span == m14 ]]; then case_file="m14-amd64-$store-authorization-protocol-schema2.json"; fi
if [[ $span == m15 ]]; then case_file="m15-amd64-$store-old-app-new-helper-schema2.json"; fi
if [[ $span == duplicate || $span == conflict ]]; then case_file="m07-amd64-$store-${scenario_id}-schema2.json"; fi
if [[ $span == reboot ]]; then case_file="m11-amd64-$store-vm-reboot-schema2.json"; fi
if [[ $span == migration ]]; then case_file="m12-amd64-$store-interrupted-migration-schema2.json"; fi
if [[ $m13 == true ]]; then case_file="m13-amd64-$store-$fault_name-schema2.json"; fi

if [[ "${GITHUB_ACTIONS:-}" != true || "$(uname -m)" != x86_64 ]]; then
  echo 'This probe requires a GitHub-hosted AMD64 Linux runner.' >&2
  exit 1
fi
if [[ ! -c /dev/kvm || ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  echo 'Nested KVM is unavailable on this runner.' >&2
  exit 1
fi

workdir="${WAYFINDR_M01_AMD64_DIR:-$(mktemp -d)}"
mkdir -p -m 0700 "$workdir"
token_file="$workdir/github-api-token"
if [[ -z ${WAYFINDR_M01_GITHUB_API_TOKEN:-} || ${#WAYFINDR_M01_GITHUB_API_TOKEN} -gt 1024 ]]; then
  echo 'Scoped GitHub API token unavailable.' >&2
  exit 1
fi
(set -C; umask 077; printf '%s' "$WAYFINDR_M01_GITHUB_API_TOKEN" > "$token_file")
unset WAYFINDR_M01_GITHUB_API_TOKEN
trap 'rm -f -- "$token_file"' EXIT
base_url=https://cloud-images.ubuntu.com/noble/current
image=noble-server-cloudimg-amd64.img
curl --fail --location --retry 3 --silent --show-error "$base_url/SHA256SUMS" -o "$workdir/SHA256SUMS"
expected_sha=$(awk '$2 == "*noble-server-cloudimg-amd64.img" || $2 == "noble-server-cloudimg-amd64.img" {print $1}' "$workdir/SHA256SUMS")
if [[ ! "$expected_sha" =~ ^[0-9a-f]{64}$ ]]; then
  echo 'The Ubuntu image checksum listing did not contain one AMD64 image.' >&2
  exit 1
fi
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
trap 'stop_guest; rm -f -- "$token_file"' EXIT

start_guest() {
  local name=$1
  qemu-img create -q -f qcow2 -b "$workdir/$image" -F qcow2 "$workdir/$name.qcow2"
  # Cloud-init grows the root filesystem on first boot. The overlay remains
  # sparse on the runner, while the guest has room for published OCI images.
  qemu-img resize -q "$workdir/$name.qcow2" 20G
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
    -machine q35,accel=kvm -cpu host -smp 2 -m 4096 -display none -monitor none \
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
  scp "${scp_options[@]}" -r scripts/smoke/m01-amd64 evidence@127.0.0.1:m01-amd64
  if [[ $span == m14 ]]; then
    # Stage the same custody fence beside the M14 operator for either store.
    scp "${scp_options[@]}" scripts/smoke/m13-amd64/plan_failure.py evidence@127.0.0.1:m01-amd64/plan_failure.py
  fi
  if [[ $span == identity ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m03-amd64 evidence@127.0.0.1:m03-amd64
  elif [[ $span == failures ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m05-amd64 evidence@127.0.0.1:m05-amd64
    if [[ $store == containerd ]]; then
      scp "${scp_options[@]}" scripts/smoke/m13-amd64/plan_failure.py evidence@127.0.0.1:m05-amd64/plan_failure_custody.py
    fi
  elif [[ $span == disk || $span == backup ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m06-amd64 evidence@127.0.0.1:m06-amd64
    if [[ $span == backup ]]; then
      # Stage the already-tested Laravel disk stream probe beside M06's wrapper.
      scp "${scp_options[@]}" scripts/smoke/m03-amd64/probe-backup-s3-lib.php evidence@127.0.0.1:m06-amd64/probe-backup-s3-lib.php
    fi
  elif [[ $span == network ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m09-amd64 evidence@127.0.0.1:m09-amd64
  elif [[ $span == restart ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m10-amd64 evidence@127.0.0.1:m10-amd64
  elif [[ $span == long ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m08-amd64 evidence@127.0.0.1:m08-amd64
  elif [[ $span == m14 ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m14-amd64 evidence@127.0.0.1:m14-amd64
  elif [[ $span == m15 ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m15-amd64 evidence@127.0.0.1:m15-amd64
    if [[ $store == containerd ]]; then
      scp "${scp_options[@]}" scripts/smoke/m13-amd64/plan_failure.py evidence@127.0.0.1:m15-amd64/plan_failure_custody.py
    fi
  elif [[ $span == duplicate || $span == conflict ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m07-amd64 evidence@127.0.0.1:m07-amd64
  elif [[ $span == reboot ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m11-amd64 evidence@127.0.0.1:m11-amd64
  elif [[ $span == migration ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m12-amd64 evidence@127.0.0.1:m12-amd64
  elif [[ $m13 == true ]]; then
    scp "${scp_options[@]}" -r scripts/smoke/m13-amd64 evidence@127.0.0.1:m13-amd64
  fi
  scp "${scp_options[@]}" scripts/smoke/support-loop.sh evidence@127.0.0.1:m01-amd64/support-loop.sh
  scp "${scp_options[@]}" scripts/self-host/update_vm_preflight.py evidence@127.0.0.1:m01-amd64/scoped-public-fetch.py
  guest_ssh 'sudo install -d -m 0700 /root/m01-amd64 && sudo cp -a /home/evidence/m01-amd64/. /root/m01-amd64/ && sudo chmod -R go-rwx /root/m01-amd64'
  if [[ $span == identity ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m03-amd64 && sudo cp -a /home/evidence/m03-amd64/. /root/m03-amd64/ && sudo chmod -R go-rwx /root/m03-amd64'
  elif [[ $span == failures ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m05-amd64 && sudo cp -a /home/evidence/m05-amd64/. /root/m05-amd64/ && sudo chmod -R go-rwx /root/m05-amd64'
  elif [[ $span == disk || $span == backup ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m06-amd64 && sudo cp -a /home/evidence/m06-amd64/. /root/m06-amd64/ && sudo chmod -R go-rwx /root/m06-amd64'
  elif [[ $span == network ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m09-amd64 && sudo cp -a /home/evidence/m09-amd64/. /root/m09-amd64/ && sudo chmod -R go-rwx /root/m09-amd64'
  elif [[ $span == restart ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m10-amd64 && sudo cp -a /home/evidence/m10-amd64/. /root/m10-amd64/ && sudo chown -R root:root /root/m10-amd64 && sudo chmod -R go-rwx /root/m10-amd64'
  elif [[ $span == long ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m08-amd64 && sudo cp -a /home/evidence/m08-amd64/. /root/m08-amd64/ && sudo chmod -R go-rwx /root/m08-amd64'
  elif [[ $span == m14 ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m14-amd64 && sudo cp -a /home/evidence/m14-amd64/. /root/m14-amd64/ && sudo chmod -R go-rwx /root/m14-amd64'
  elif [[ $span == m15 ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m15-amd64 && sudo cp -a /home/evidence/m15-amd64/. /root/m15-amd64/ && sudo chmod -R go-rwx /root/m15-amd64'
  elif [[ $span == duplicate || $span == conflict ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m07-amd64 && sudo cp -a /home/evidence/m07-amd64/. /root/m07-amd64/ && sudo chmod -R go-rwx /root/m07-amd64'
  elif [[ $span == reboot ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m11-amd64 && sudo cp -a /home/evidence/m11-amd64/. /root/m11-amd64/ && sudo chmod -R go-rwx /root/m11-amd64'
  elif [[ $span == migration ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m12-amd64 && sudo cp -a /home/evidence/m12-amd64/. /root/m12-amd64/ && sudo chown -R root:root /root/m12-amd64 && sudo chmod -R go-rwx /root/m12-amd64'
  elif [[ $m13 == true ]]; then
    guest_ssh 'sudo install -d -m 0700 /root/m13-amd64 && sudo cp -a /home/evidence/m13-amd64/. /root/m13-amd64/ && sudo chmod -R go-rwx /root/m13-amd64'
    if [[ $span == stale ]]; then
      guest_ssh 'sudo bash -s' <<'GUEST'
set -euo pipefail
# The SCP owner must not follow this wrapper into the helper's Docker path.
wrapper=/root/m13-amd64/docker-queue-wrapper.py
[[ -f $wrapper && -x $wrapper && ! -L $wrapper ]]
chown --no-dereference 0:0 "$wrapper"
chmod 0500 "$wrapper"
GUEST
    fi
  fi
  guest_ssh "sudo sh -c 'printf %s $store > /root/m01-amd64/store'"
  guest_ssh "sudo sh -c 'printf %s $span > /root/m01-amd64/span'"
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

install -d -m 0700 "$workdir/public"
start_guest source
source_id=$(check_guest source)
source_docker=$(check_docker_guest | tail -1)
copy_harness
# Deliver the read-only API credential over SSH, never in argv, cloud-init,
# the private handoff, or the uploaded public receipt directory.
cat "$token_file" | guest_ssh 'sudo bash -c "set -C; umask 077; cat > /root/m01-amd64/github-api-token"'
rm -f -- "$token_file"
guest_ssh 'sudo test -s /root/m01-amd64/github-api-token'
if [[ $span == m15 && $store == containerd ]]; then
  guest_ssh 'sudo env WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC=1 bash /root/m01-amd64/run-source.sh'
else
  guest_ssh 'sudo bash /root/m01-amd64/run-source.sh'
fi
if [[ $span == reboot ]]; then
  public_receipt m11-before-reboot.json
  source_boot_before=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id')
  python3 - "$workdir/public/m11-before-reboot.json" "$source_id" "$source_boot_before" <<'PY'
import json,sys
value=json.load(open(sys.argv[1],encoding='utf-8'))
assert value['machine_id']==sys.argv[2] and value['boot_id']==sys.argv[3]
assert value['phase']=='restarting' and value['checkpoint']=='target_restart_intent'
assert set(value['source_roles'])=={'web','queue','backup-queue','scheduler','reverb'}
assert all(role['status']=='exited' and role['running'] is False
           for role in value['source_roles'].values())
assert value['fence_oneoff']['status'] in {'absent','exited_ok'}
PY
  source_reboot_requested_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  guest_ssh 'sudo systemctl reboot' >/dev/null 2>&1 || true
  source_rebooted=false
  for _ in {1..180}; do
    if boot_now=$(guest_ssh 'cloud-init status --wait >/dev/null && cat /proc/sys/kernel/random/boot_id' 2>/dev/null); then
      if [[ $boot_now =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ && $boot_now != "$source_boot_before" ]]; then
        source_reboot_observed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
        source_rebooted=true
        break
      fi
    fi
    sleep 2
  done
  [[ $source_rebooted == true && $(check_guest source) == "$source_id" ]]
  guest_ssh 'sudo bash /root/m01-amd64/run-source.sh resume'
  for name in m11-after-reboot.json m11-final.json; do public_receipt "$name"; done
  python3 - "$workdir/public/m11-before-reboot.json" "$workdir/public/m11-after-reboot.json" \
    "$source_reboot_requested_at" "$source_reboot_observed_at" <<'PY'
import json,sys
from pathlib import Path
before,after=map(lambda p:json.loads(Path(p).read_text()),sys.argv[1:3])
assert before['boot_id']==after['boot_id_before'] and before['boot_id']!=after['boot_id_after']
assert before['machine_id']==after['machine_id']
assert before['observed_at']<=sys.argv[3]<=sys.argv[4]<=after['observed_at']
path=Path(sys.argv[2]);after['reboot_requested_at']=sys.argv[3]
after['reboot_observed_at']=sys.argv[4]
path.write_text(json.dumps(after,sort_keys=True,indent=2)+'\n')
PY
fi
operation=$(guest_ssh 'sudo cat /var/tmp/wayfindr-m01-proof/operator/operation-id.txt')
[[ $operation =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
source_receipts=(source-image.json source-projection.json native-before.json native-after.json native-post_erasure.json)
if [[ $span == identity ]]; then
  source_receipts+=(target-image.json identity-guidance.json release-state-conflict.json
    source-roles-before.json source-roles-after.json manual-backup-public.json
    offsite-backup-verified.json support-loop-refused_source.json refused-source-wss.json)
elif [[ $span == failures ]]; then
  source_receipts+=(target-image.json metadata-denial.json pull-denial.json
    pull-after-start-uncached.json
    metadata-refusal.json pull-refusal.json native-after_metadata.json native-after_pull.json
    source-roles-before.json source-roles-after_metadata.json source-roles-after_proxy.json
    source-roles-after_pull.json source-roles-after.json
    support-loop-refused_metadata.json refused-metadata-wss.json
    support-loop-refused_source.json refused-source-wss.json support-loop-updated_source.json)
elif [[ $span == disk || $span == backup ]]; then
  source_receipts+=(target-image.json fault-injection.json fault-refusal.json
    native-after_fault.json source-roles-before.json source-roles-after_fault.json
    source-roles-after.json source-roles-after_cleanup.json fault-oneoff-cleanup.json
    support-loop-refused_source.json refused-source-wss.json
    support-loop-updated_source.json)
  if [[ $span == backup ]]; then
    source_receipts+=(ordinary-backup-before.json ordinary-backup-after_fault.json
      protective-offsite-verified.json)
  fi
elif [[ $span == network ]]; then
  source_receipts+=(target-image.json browser-disconnect.json browser-reconnect.json
    support-loop-updated_source.json updated-source-wss.json)
elif [[ $span == restart ]]; then
  source_receipts+=(target-image.json helper-upgrade.json m10-preparation.json
    m10-pre-migration.json m10-oneoff-cleanup.json m10-possible-migration.json
    native-after_preparation.json native-after_fault.json
    support-loop-refused_source.json refused-source-wss.json
    support-loop-updated_source.json)
elif [[ $span == long ]]; then
  source_receipts+=(helper-upgrade.json support-loop-refused_source.json
    refused-source-wss.json native-after_fault.json m08-source-roles-before.json
    m08-writer-init.json m08-writer-timeout-start.json m08-writer-timeout-held.json
    m08-writer-timeout-commit.json m08-timeout-held.json m08-timeout-recovered.json
    m08-timeout-oneoff-cleanup.json
    m08-writer-settled-start.json m08-writer-settled-held.json
    m08-writer-settled-commit.json m08-settled-drained.json
    m08-writers-both-committed.json m08-long-jobs.json
    support-loop-updated_source.json)
elif [[ $span == m14 ]]; then
  source_receipts+=(target-image.json native-after_fault.json source-roles-before.json
    source-roles-after_fault.json m14-operator-pre.json m14-operator-refusals.json
    m14-socket-refusals.json m14-browser-auth-before_start.json
    m14-browser-auth-updated_source.json support-loop-refused_source.json
    refused-source-wss.json support-loop-updated_source.json helper-upgrade.json
    m14-final.json)
elif [[ $span == m15 ]]; then
  source_receipts+=(target-image.json helper-upgrade.json m15-old-journal-before.json
    m15-upgrade-complete.json m15-old-journal-after.json m15-helper-provenance.json native-after_fault.json
    support-loop-updated_source.json updated-source-wss.json)
elif [[ $span == duplicate || $span == conflict ]]; then
  source_receipts+=(target-image.json native-after_fault.json source-roles-before.json
    source-roles-after_fault.json support-loop-refused_source.json refused-source-wss.json
    support-loop-updated_source.json operation-history.json)
  if [[ $span == duplicate ]]; then
    source_receipts+=(cancelled-request.json plan-replay.json)
  else
    source_receipts+=(conflict-refusal.json pull-gate.json)
  fi
elif [[ $span == reboot ]]; then
  source_receipts+=(target-image.json helper-upgrade.json updated-source-wss.json
    support-loop-updated_source.json)
elif [[ $span == migration ]]; then
  source_receipts+=(target-image.json helper-upgrade.json m12-interrupted-migration.json
    support-loop-updated_source.json)
elif [[ $m13 == true ]]; then
  source_receipts+=(target-image.json helper-upgrade.json m13-source-roles.json
    m13-fault.json m13-held-fixture.json m13-held.json m13-repair.json
    m13-recovered.json m13-broadcast-auth.json updated-source-wss.json
    support-loop-updated_source.json)
  if [[ $span == stale ]]; then
    source_receipts+=(m13-queue-stop-intent.json m13-queue-stopped.json)
  fi
else
  source_receipts+=(support-loop-updated_source.json)
fi
for name in "${source_receipts[@]}"; do
  public_receipt "$name"
done
if [[ $span == identity ]]; then
  guest_ssh 'sudo cat /var/tmp/wayfindr-m01-proof/operator/identity-refusal-receipt.json' >"$workdir/public/identity-refusal-receipt.json"
  python3 -m json.tool "$workdir/public/identity-refusal-receipt.json" >/dev/null
fi
if [[ $span == skipped ]]; then
  public_receipt skipped-image.json
  public_receipt skipped-published.json
  public_receipt helper-upgrade.json
fi
handoff_source="/var/tmp/wayfindr-m01-patch-handoff-$operation.tar.gz"
if [[ $span == identity ]]; then handoff_source="/var/tmp/wayfindr-m03-handoff-$operation.tar.gz"; fi
guest_ssh "sudo sh -c 'cp $handoff_source /home/evidence/m01-handoff.tar.gz && sha256sum /home/evidence/m01-handoff.tar.gz | cut -d\" \" -f1 > /home/evidence/m01-handoff.sha256 && chown evidence:evidence /home/evidence/m01-handoff.tar.gz /home/evidence/m01-handoff.sha256'"
scp "${scp_options[@]}" evidence@127.0.0.1:m01-handoff.tar.gz "$workdir/m01-handoff.tar.gz"
scp "${scp_options[@]}" evidence@127.0.0.1:m01-handoff.sha256 "$workdir/m01-handoff.sha256"
handoff_sha=$(cat "$workdir/m01-handoff.sha256")
[[ $handoff_sha =~ ^[0-9a-f]{64}$ ]]
[[ $(sha256sum "$workdir/m01-handoff.tar.gz" | cut -d' ' -f1) == "$handoff_sha" ]]
stop_guest

start_guest restore
restore_id=$(check_guest restore)
[[ $restore_id != "$source_id" ]]
restore_docker=$(check_docker_guest | tail -1)
copy_harness
scp "${scp_options[@]}" "$workdir/m01-handoff.tar.gz" evidence@127.0.0.1:m01-handoff.tar.gz
scp "${scp_options[@]}" "$workdir/m01-handoff.sha256" evidence@127.0.0.1:m01-handoff.sha256
if [[ $span == identity ]]; then
  guest_ssh 'sudo install -m 0600 /home/evidence/m01-handoff.tar.gz /var/tmp/wayfindr-m03-handoff.tar.gz && sudo install -m 0600 /home/evidence/m01-handoff.sha256 /var/tmp/wayfindr-m03-handoff.tar.gz.sha256'
  guest_ssh 'sudo bash /root/m03-amd64/run-restore.sh'
else
  guest_ssh 'sudo install -m 0600 /home/evidence/m01-handoff.tar.gz /var/tmp/wayfindr-m01-handoff.tar.gz && sudo install -m 0600 /home/evidence/m01-handoff.sha256 /var/tmp/wayfindr-m01-handoff.tar.gz.sha256'
  guest_ssh 'sudo bash /root/m01-amd64/run-restore.sh'
fi
for name in native-restored.json support-loop-independent_restore.json restored-roles.json restored-wss.json compare-restored.json; do
  public_receipt "$name"
done
if [[ $span == long ]]; then public_receipt m08-restored-writers.json; fi
restore_boot_before=$(guest_ssh 'cat /proc/sys/kernel/random/boot_id')
reboot_requested_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
guest_ssh 'sudo systemctl reboot' >/dev/null 2>&1 || true
rebooted=false
for _ in {1..180}; do
  # SSH can drop between separate probes while systemd is completing reboot.
  # Retry the entire readiness and boot-ID read as one guarded connection.
  if boot_now=$(guest_ssh 'cloud-init status --wait >/dev/null && test -s /etc/machine-id && cat /proc/sys/kernel/random/boot_id' 2>/dev/null); then
    if [[ $boot_now =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ && $boot_now != "$restore_boot_before" ]]; then
      reboot_observed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      rebooted=true
      break
    fi
  fi
  sleep 2
done
[[ $rebooted == true ]]
echo 'M01 cold boot stage passed: changed_boot_id.'
verified=false
for _ in {1..5}; do
  if guest_ssh 'sudo bash /root/m01-amd64/verify-restore-after-boot.sh'; then
    verified=true
    break
  else
    code=$?
  fi
  # Retry a dropped SSH connection, never a failed restore invariant.
  [[ $code == 255 ]] || exit "$code"
  sleep 2
done
[[ $verified == true ]]
echo 'M01 cold boot stage passed: restore_verification.'
if [[ $span == long ]]; then
  guest_ssh 'sudo python3 /root/m08-amd64/writer.py restored-after-boot'
  public_receipt m08-restored-after-boot-writers.json
fi
public_receipt restore-post-restart-boot.json
if [[ $span == network ]]; then
  guest_ssh 'sudo bash /root/m09-amd64/verify-cold-boot.sh'
  public_receipt support-loop-independent_restore_cold_boot.json
  public_receipt cold-boot-wss.json
fi
if [[ $span == skipped || $span == identity || $span == failures || $span == disk || $span == backup || $span == network || $span == restart || $span == long || $span == duplicate || $span == conflict || $span == reboot || $span == migration || $span == m14 || $span == m15 || $span == stale || $span == origin || $span == realtime ]]; then
  python3 - "$workdir/public/restore-post-restart-boot.json" "$reboot_requested_at" "$reboot_observed_at" "$restore_boot_before" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1])
record=json.loads(path.read_text())
assert sys.argv[2] <= sys.argv[3] and record['boot_id'] != sys.argv[4]
record['reboot_requested_at']=sys.argv[2]
record['reboot_observed_at']=sys.argv[3]
path.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
PY
fi
stop_guest

if [[ $span == failures ]]; then
  python3 scripts/smoke/m05-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --output "$workdir/public/$case_file"
elif [[ $span == disk || $span == backup ]]; then
  python3 scripts/smoke/m06-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --kind "$span" --output "$workdir/public/$case_file"
elif [[ $span == network ]]; then
  python3 scripts/smoke/m09-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --output "$workdir/public/$case_file"
elif [[ $span == restart ]]; then
  python3 scripts/smoke/m10-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --output "$workdir/public/$case_file"
elif [[ $span == m14 ]]; then
  python3 scripts/smoke/m01-amd64/build-schema2-patch.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --span m14 --output "$workdir/public/$case_file"
elif [[ $span == m15 ]]; then
  python3 scripts/smoke/m01-amd64/build-schema2-patch.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --span m15 --output "$workdir/public/$case_file"
elif [[ $span == duplicate || $span == conflict ]]; then
  python3 scripts/smoke/m07-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --kind "$span" --output "$workdir/public/$case_file"
elif [[ $span == migration ]]; then
  python3 scripts/smoke/m12-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --output "$workdir/public/$case_file"
elif [[ $span == identity ]]; then
  python3 scripts/smoke/m03-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --output "$workdir/public/$case_file"
elif [[ $m13 == true ]]; then
  python3 scripts/smoke/m13-amd64/build-schema2.py \
    --evidence-dir "$workdir/public" --template "$template" \
    --success-template "$success_template" --store "$store" --kind "$span" \
    --output "$workdir/public/$case_file" \
    --detail-output "$workdir/public/m13-amd64-$store-$fault_name-detail.json"
elif [[ $span == long || $span == reboot ]]; then
  python3 scripts/smoke/m01-amd64/build-schema2-patch.py \
    --evidence-dir "$workdir/public" --template "$template" --store "$store" \
    --span "$span" --output "$workdir/public/$case_file"
else
  python3 scripts/smoke/m01-amd64/build-schema2-patch.py \
    --evidence-dir "$workdir/public" \
    --template "$template" --store "$store" --span "$span" \
    --output "$workdir/public/$case_file"
fi
set +e
validation=$(python3 scripts/self-host/update_vm_evidence.py "$workdir/public/$case_file" 2>&1)
validation_code=$?
set -e
if [[ $validation_code != 2 ]] || ! python3 - "$validation" "$scenario_id" <<'PY'
import json,sys
value=json.loads(sys.argv[1])
assert value['schema']==2 and value['scenario_count']==(2 if sys.argv[2] in ('metadata_failure','authorization') else 1)
expected={'image_store_matrix_unverified','qualification_limited','scenario_missing'}
if sys.argv[2]!='vm_reboot': expected.add('reboot_unverified')
assert set(value['issues'])==expected
assert value['missing_scenarios'] and sys.argv[2] not in value['missing_scenarios']
if sys.argv[2]=='metadata_failure':
    assert 'pull_failure' not in value['missing_scenarios']
if sys.argv[2]=='authorization':
    assert 'protocol_boundary' not in value['missing_scenarios']
PY
then
  printf 'M01 AMD64 local validation failed: %s\n' "$validation" >&2
  exit 1
fi
python3 - "$workdir/public/report.json" "$workdir/public/$case_file" "$source_id" "$restore_id" "$handoff_sha" "$source_docker" "$restore_docker" "$store_label" "$store" "$span" <<'PY'
import hashlib,json,sys
from pathlib import Path
report=Path(sys.argv[1]); case=Path(sys.argv[2])
source=json.loads(sys.argv[6]); restore=json.loads(sys.argv[7])
assert all(guest['engine']=='29.1.3' and guest['store']==sys.argv[8] and guest['empty']
           for guest in (source,restore))
scope=('m13_'+{'stale':'stale_services','origin':'broken_origin','realtime':'broken_realtime'}[sys.argv[10]]
       if sys.argv[10] in ('stale','origin','realtime') else
       'm14_authorization_protocol' if sys.argv[10]=='m14' else
       'm15_old_app_new_helper' if sys.argv[10]=='m15' else
       'm12_interrupted_migration' if sys.argv[10]=='migration' else
       'm10_helper_restart' if sys.argv[10]=='restart' else
       'm08_long_jobs' if sys.argv[10]=='long' else
       'm11_vm_reboot' if sys.argv[10]=='reboot' else
       'm07_'+('duplicate_requests' if sys.argv[10]=='duplicate' else 'conflicting_operations') if sys.argv[10] in ('duplicate','conflict') else
       'm06_'+sys.argv[10]+'_failure' if sys.argv[10] in ('disk','backup') else
       'm09_browser_network_loss' if sys.argv[10]=='network' else
       'm05_metadata_and_pull_failure' if sys.argv[10]=='failures' else
       'm03_legacy_identity' if sys.argv[10]=='identity' else
       'm02_skipped_span' if sys.argv[10]=='skipped' else 'm01_stable_'+sys.argv[10])
result={'schema':1,'scope':scope+'_amd64_'+sys.argv[9],
        'source_machine_id':sys.argv[3], 'restore_machine_id':sys.argv[4],
        'private_handoff_sha256':sys.argv[5],
        'schema2_sha256':hashlib.sha256(case.read_bytes()).hexdigest(),
        'source_docker':source,'restore_docker':restore,
        'independent_cold_boot':True,'local_case_issues':[],
        'full_matrix_complete':False,
        'managed_update_cases_added':0 if sys.argv[10] in ('disk','backup','network','restart','long','duplicate','conflict','reboot','migration','m14','m15','stale','origin','realtime') else 2 if sys.argv[10]=='failures' else 1}
if sys.argv[10] in ('disk','backup','network','restart','long','duplicate','conflict','reboot','migration','m14','m15','stale','origin','realtime'):
    result['proposed_matrix_cases']=2 if sys.argv[10]=='m14' else 1
    result['evidence_review_pending']=True
report.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
if sys.argv[10] in ('disk','backup','network','restart','long','duplicate','conflict','reboot','migration','m14','m15','stale','origin','realtime'):
    print('Published AMD64/'+sys.argv[9]+' '+scope+' and independent restore passed; evidence review pending.')
else:
    print('Published AMD64/'+sys.argv[9]+' '+scope+' and independent restore passed; bounded cases qualified.')
PY
