#!/usr/bin/env bash
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
owner=$(cat /root/m04-amd64/owner)
test "$(cat /etc/machine-id)" = "$(jq -r .machine_id "$proof/native-restored.json")"
test "$(cat /proc/sys/kernel/random/boot_id)" != "$(jq -r .boot_id "$proof/native-restored.json")"
bash /root/m01-amd64/verify-restore-after-boot.sh >/dev/null
systemctl is-active --quiet wayfindr-m03-backup-s3.service
if [[ $owner == deployment-platform ]]; then
  bash /root/m04-amd64/portainer/verify-after-boot.sh
fi
if [[ $owner == source-build ]]; then
  source /root/m01-amd64/release-config.sh
  [[ $(git -C /opt/wayfindr-public rev-parse HEAD) == "$source_commit" ]]
  [[ $(docker exec wayfindr-self-hosting-web-1 cat /etc/wayfindr/commit) == "$source_commit" ]]
  [[ $(docker exec wayfindr-self-hosting-web-1 cat /etc/wayfindr/version) == 1.7.1-dev ]]
fi
python3 /root/m04-amd64/project-restore.py
test -s "$public/restore.json"
echo 'M04 independent cold boot, owner and runtime proof passed.'
