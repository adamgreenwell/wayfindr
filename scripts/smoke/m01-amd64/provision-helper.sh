#!/bin/bash
set -euo pipefail
umask 077
proof_dir=/var/tmp/wayfindr-m01-proof
source /root/m01-amd64/release-config.sh
# The observer binds helper provenance to the installed source release.
release_commit=$source_commit
distribution=/root/wayfindr-source-distribution
install_dir=/opt/wayfindr
[[ ! -e /etc/wayfindr-updater && ! -e "$install_dir/.updater-enrolled" && -s "$proof_dir/preflight.json" ]]
install -d -m 0700 "$distribution"
cd "$distribution"
while read -r digest entry; do
    install -d -m 0700 "$(dirname "$entry")"
    curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location --max-time 20 \
        "https://raw.githubusercontent.com/adamgreenwell/wayfindr/$release_commit/$entry" -o "$entry"
    printf '%s  %s\n' "$digest" "$entry" | sha256sum -c -
done <<'DIGESTS'
0fbb264ebd52094b8cfb20866cd7382733b4e0c9775aaa7e52de7b14c7111f01  docker/self-hosting/compose.yml
be3de4a06ceda47480bc49d6e991433b6513f711c462394328df29426c121949  docker/self-hosting/compose.updater.yml
f478f16ab8d42796f10b94abd5531d9dae63b01e9e8a26fa59345c426ca96f25  docker/self-hosting/wayfindr-updater.service
47aab750e3e8b3c22223877b10c50f7ba340f9acafcc0a1f54f0812843cc9dc5  docker/self-hosting/wayfindr-updater.conf
f1bfb13a0a9cad2077a301df324a7a40a27aeae49e5b3d6384b649bb4565473c  scripts/self-host/enroll-updater.py
a29ced7b3fcc11fc952498f5524a40d7810638b79304c5c9d55ad4b258a884a7  scripts/self-host/updater.py
761d3daf7cbc9220ef0cb924cf99f7f86508e8630781bf47a0320445da7058bb  scripts/self-host/upgrade-updater.py
bd5f1404f0bc4e0abff90c86e32d5d212bb3c2b47c0e60b45857f242049b9d2f  scripts/self-host/update_protection.py
fde82095b14c4d3244b410f6e901b8fe7c7492057e899f7abbac1316512b6400  scripts/self-host/update_apply.py
8c58600bd97b13221c808d32c86e46280a3aefe409309c8b5c6d6f077b518812  scripts/self-host/update_artifacts.py
50a7f3a68845a63d5716d5338e1a104f065171f034e71b3e7d1d3af1deb92944  scripts/self-host/protection_archive.py
df18bcfa7179e6eb6e13ff83668cfb8369c5ca33786a3bad1892209e7c0e9cf8  scripts/self-host/update_vm_preflight.py
9659efbbc83ae25b9059069d133204f5fdf83c2348d5af9306614de7776305a3  scripts/self-host/update_vm_evidence.py
642b81d497a56cad077c10e4137e3e672fda42b48df9f4a19dc704fe0bde21d3  scripts/smoke/managed-update-vm.py
a5482b90df3e3ecd9a7c46e66522c7c338568fd90b3d54145863abd8dcbd9465  scripts/self-host/install.sh
DIGESTS
/usr/bin/python3 "$distribution/scripts/self-host/enroll-updater.py" enroll --install-dir "$install_dir" >"$proof_dir/enrollment-private.json"
jq -e '{enrolled,activation_required} | select(.enrolled==true and .activation_required==true)' "$proof_dir/enrollment-private.json"
systemctl is-active --quiet wayfindr-updater.service
jq -e '.active_operation==null and .operation==null and .helper_version=="0.11.0"' < <(/usr/local/bin/wayfindr-updater status --json)
cd "$install_dir"
compose=(docker --host unix:///var/run/docker.sock --config /etc/wayfindr-updater/docker compose --env-file .env -f compose.yml -f compose.updater.yml)
"${compose[@]}" up -d --wait --wait-timeout 80 web </dev/null
