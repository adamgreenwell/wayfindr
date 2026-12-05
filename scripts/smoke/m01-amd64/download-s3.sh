#!/bin/bash
set -euo pipefail
umask 077
archive=/var/tmp/wayfindr-m01-proof/seaweedfs-4.55-linux-amd64.tar.gz
curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location --max-time 120 https://github.com/seaweedfs/seaweedfs/releases/download/4.55/linux_amd64.tar.gz -o "$archive"
printf '%s  %s\n' f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c "$archive" | sha256sum -c -
tar -tzf "$archive"
