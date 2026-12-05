#!/usr/bin/env bash
# Capability check only. This does not qualify a managed-update matrix case.
set -euo pipefail

if [[ "${GITHUB_ACTIONS:-}" != true || "$(uname -m)" != x86_64 ]]; then
  echo 'This probe requires a GitHub-hosted AMD64 Linux runner.' >&2
  exit 1
fi
if [[ ! -c /dev/kvm || ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  echo 'Nested KVM is unavailable on this runner.' >&2
  exit 1
fi

workdir="${WAYFINDR_VM_PROBE_DIR:-$(mktemp -d)}"
mkdir -p -m 0700 "$workdir"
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
trap stop_guest EXIT

start_guest() {
  local name=$1
  qemu-img create -q -f qcow2 -b "$workdir/$image" -F qcow2 "$workdir/$name.qcow2"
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
    -machine q35,accel=kvm -cpu host -smp 2 -m 3072 -display none -monitor none \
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

start_guest source
source_id=$(check_guest source)
source_sha=$(guest_ssh 'head -c 4096 /dev/urandom > handoff.bin && sha256sum handoff.bin' | awk '{print $1}')
scp "${scp_options[@]}" evidence@127.0.0.1:handoff.bin "$workdir/handoff.bin"
printf '%s  %s\n' "$source_sha" "$workdir/handoff.bin" | sha256sum --check --status
stop_guest

start_guest restore
restore_id=$(check_guest restore)
if [[ "$restore_id" == "$source_id" ]]; then
  echo 'The two guests unexpectedly shared a machine ID.' >&2
  exit 1
fi
scp "${scp_options[@]}" "$workdir/handoff.bin" evidence@127.0.0.1:handoff.bin
restore_sha=$(guest_ssh 'sha256sum handoff.bin' | awk '{print $1}')
if [[ "$restore_sha" != "$source_sha" ]]; then
  echo 'The independent guest did not receive identical handoff bytes.' >&2
  exit 1
fi
stop_guest

python3 - "$workdir/report.json" "$expected_sha" "$source_id" "$restore_id" "$source_sha" <<'PY'
import json
import sys
from pathlib import Path

report = {
    "schema": 1,
    "scope": "nested_amd64_vm_capability_only",
    "guest_image": "Ubuntu 24.04 noble-server-cloudimg-amd64.img",
    "guest_image_sha256": sys.argv[2],
    "source_guest": {"kind": "kvm", "os": "ubuntu_24_04", "architecture": "amd64", "machine_id": sys.argv[3]},
    "restore_guest": {"kind": "kvm", "os": "ubuntu_24_04", "architecture": "amd64", "machine_id": sys.argv[4]},
    "handoff_sha256": sys.argv[5],
    "verified": True,
    "managed_update_cases_added": 0,
}
Path(sys.argv[1]).write_text(json.dumps(report, indent=2) + "\n")
print("Two distinct Ubuntu 24.04 AMD64 KVM guests booted; independent handoff matched. Zero matrix cases qualified.")
PY
