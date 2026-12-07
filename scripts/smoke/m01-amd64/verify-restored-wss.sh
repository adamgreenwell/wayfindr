#!/bin/bash
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
[[ $(id -u) == 0 && -s $proof/guest-ip ]]
stage=${1:-independent_restore}
[[ $stage == independent_restore || $stage == independent_restore_cold_boot || $stage == updated_source || $stage == refused_source || $stage == refused_metadata ]]
receipt=restored-wss.json
if [[ $stage == refused_source ]]; then receipt=refused-source-wss.json; fi
if [[ $stage == refused_metadata ]]; then receipt=refused-metadata-wss.json; fi
if [[ $stage == updated_source ]]; then receipt=updated-source-wss.json; fi
if [[ $stage == independent_restore_cold_boot ]]; then receipt=cold-boot-wss.json; fi
[[ ! -e $proof/$receipt ]]
app_url="https://$(cat "$proof/guest-ip"):8443"
cd /opt/wayfindr
read -r -d '' probe <<'PHP' || :
require "vendor/autoload.php";
$app = require "bootstrap/app.php";
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$config = App\Support\WidgetRealtimeConfig::public();
$expected = parse_url($argv[1]);
if (!is_array($config) || $config["scheme"] !== "https"
    || $config["host"] !== $expected["host"]
    || (int) $config["port"] !== $expected["port"]
    || config("app.url") !== $argv[1]) {
    throw new RuntimeException("Unexpected configured browser realtime endpoint");
}
(new App\Support\Updates\ManagedRealtimeProbe())->verify();
echo json_encode(["stage" => $argv[2],
    "configured_wss" => true, "private_subscription_authenticated" => true,
    "published_nonce_received" => true, "peer_verification" => true,
    "user_session_broadcast_authorization_covered" => false], JSON_THROW_ON_ERROR), "\n";
PHP
docker compose --env-file .env -f compose.yml exec -T web php -r "$probe" -- "$app_url" "$stage" </dev/null >"$proof/$receipt"
[[ $(wc -c <"$proof/$receipt") -le 1024 ]]
jq -e -s --arg stage "$stage" 'length==1 and (.[0] |
    type=="object" and
    (keys == ["configured_wss", "peer_verification", "private_subscription_authenticated",
              "published_nonce_received", "stage", "user_session_broadcast_authorization_covered"]) and
    .stage==$stage and .configured_wss==true and
    .private_subscription_authenticated==true and .published_nonce_received==true and
    .peer_verification==true and .user_session_broadcast_authorization_covered==false)' \
    "$proof/$receipt" >/dev/null
jq -cS . "$proof/$receipt" >"$proof/$receipt.validated"
mv -- "$proof/$receipt.validated" "$proof/$receipt"
cat "$proof/$receipt"
