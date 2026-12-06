#!/usr/bin/env bash
# Constrain only the helper's protective-custody filesystem.
set -euo pipefail
umask 077

action=${1:-}
[[ $(id -u) == 0 && ( $action == enable || $action == clear ) ]]
test "$(cat /root/m01-amd64/span)" = disk
proof=/var/tmp/wayfindr-m01-proof
custody=/var/lib/wayfindr-updater/protection
if [[ $action == enable ]]; then
    test ! -e "$proof/fault-injection.json"
    install -d -m 0700 "$custody"
    ! mountpoint -q "$custody"
    test "$(df --output=avail -B1 /var/lib | tail -1)" -ge 8589934592
    mount -t tmpfs -o size=16m,mode=0700 tmpfs "$custody"
    test "$(findmnt -n -o FSTYPE --target "$custody")" = tmpfs
    python3 - "$custody" "$proof/fault-injection.json" <<'PY'
import json,os,sys
from pathlib import Path
path=Path(sys.argv[1]); receipt=Path(sys.argv[2])
stat=os.statvfs(path)
free=stat.f_bavail*stat.f_frsize
assert 0<free<64*1024*1024
receipt.write_text(json.dumps({'schema':1,'kind':'disk_failure',
    'scope':'helper_protection_tmpfs','quota_bytes':16*1024*1024,
    'custody_free_bytes_before_start':free,'root_disk_headroom_verified':True},
    sort_keys=True)+'\n')
PY
else
    mountpoint -q "$custody"
    umount "$custody"
    ! mountpoint -q "$custody"
fi
