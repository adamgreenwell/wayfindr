#!/usr/bin/env bash
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
before="$proof/native-restored.json"
source_machine=$(jq -er .machine_id "$before")
source_boot=$(jq -er .boot_id "$before")
source_leaf=$(jq -er .host_leaf_der_sha256 "$before")
[[ $(cat /etc/machine-id) == "$source_machine" ]]
[[ $(cat /proc/sys/kernel/random/boot_id) != "$source_boot" ]]
cd /opt/wayfindr
for role in web queue backup-queue scheduler reverb; do
  [[ $(docker compose --env-file .env -f compose.yml ps --status running -q "$role" | wc -l) -eq 1 ]]
done
systemctl is-active --quiet caddy
systemctl is-active --quiet wayfindr-m01-s3.service
# A running systemd unit does not mean the S3 gateway and restored bucket are
# ready after cold boot. Probe through the web container before the one-shot
# fixture verifier; never retry a failed fixture invariant.
s3_ready=false
for attempt in {1..60}; do
  if docker compose --env-file .env -f compose.yml exec -T web php -r '
    require "/app/apps/server/vendor/autoload.php";
    $app = require "/app/apps/server/bootstrap/app.php";
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    try {
        Illuminate\Support\Facades\Storage::disk("attachments-s3")
            ->exists("m01/readiness-".bin2hex(random_bytes(8)));
        exit(0);
    } catch (Throwable $error) {
        exit(1);
    }
  ' >/dev/null 2>&1; then
    s3_ready=true
    break
  fi
  sleep 2
done
if [[ $s3_ready != true ]]; then
  echo 'M01 cold boot S3 read probe did not become ready within 120 seconds.' >&2
  exit 1
fi
ip_address=$(cat "$proof/guest-ip")
[[ $(curl --noproxy '*' --fail --silent --show-error --max-time 12 --output /dev/null --write-out '%{http_code} %{ssl_verify_result}' "https://$ip_address:8443/up") == '200 0' ]]
leaf_sha=$(openssl s_client -connect "$ip_address:8443" -verify_ip "$ip_address" -verify_return_error </dev/null 2>/dev/null | openssl x509 -outform der | sha256sum | cut -d' ' -f1)
[[ $leaf_sha == "$source_leaf" ]]
docker compose --env-file .env -f compose.yml exec -T web php /tmp/m01-verify.php restored >"$proof/restore-post-restart-app-verifier.json"
jq -e '.passed' "$proof/restore-post-restart-app-verifier.json" >/dev/null
jq -n --arg machine "$source_machine" --arg boot "$(cat /proc/sys/kernel/random/boot_id)" --arg leaf "$leaf_sha" \
  '{machine_id:$machine,boot_id:$boot,all_five_roles_running:true,caddy_running:true,s3_running:true,s3_readiness_verified:true,https_status:200,host_default_tls_verified:true,host_leaf_der_sha256:$leaf,all_nine_verified:true}' \
  >"$proof/restore-post-restart-boot.json"
cat "$proof/restore-post-restart-boot.json"
