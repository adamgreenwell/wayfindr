#!/bin/bash
set -euo pipefail
umask 077

proof_dir=/var/tmp/wayfindr-m01-proof
stage=release_config
trap 'status=$?; printf "M01_PREFLIGHT_STAGE %s exit=%s\n" "$stage" "$status" >&2' ERR
source /root/m01-amd64/release-config.sh
stage=source_identity
ip_address=$(cat "$proof_dir/guest-ip")
app_url="https://$ip_address:8443"
trust_dir=/app/apps/server/storage/wayfindr-lab-pki
source_local_id=$(jq -er .local_image_id "$proof_dir/source-image.json")
compose=(docker compose --env-file /opt/wayfindr/.env -f /opt/wayfindr/compose.yml)

stage=host_tls
host_result=$(curl --noproxy '*' --fail --silent --show-error --max-time 12 --output /dev/null --write-out '%{http_code} %{ssl_verify_result}' "$app_url/up")
[[ $host_result == '200 0' ]]
leaf_sha256=$(openssl s_client -connect "$ip_address:8443" -verify_ip "$ip_address" -verify_return_error </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256 | cut -d= -f2)
jq -cn --arg leaf "$leaf_sha256" '{guest_https:{status:200,default_os_ca_store:true,hostname_or_ip_verified:true,leaf_fingerprint_sha256:$leaf}}' | tee "$proof_dir/guest-https.json"

read -r -d '' tls_probe <<'PHP' || :
$url = $argv[1];
$expected = $argv[2];
$bundle = "/app/apps/server/storage/wayfindr-lab-pki/ca-bundle.pem";
if (ini_get("openssl.cafile") !== $bundle || ini_get("curl.cainfo") !== $bundle) {
    throw new RuntimeException("The enrolled lab trust bundle was not loaded");
}
$parts = parse_url($url);
$context = stream_context_create(["ssl" => ["verify_peer" => true, "verify_peer_name" => true,
    "allow_self_signed" => false, "peer_name" => $parts["host"]], "http" => ["timeout" => 8, "follow_location" => 0]]);
$socket = stream_socket_client("tls://".$parts["host"].":".$parts["port"], $errorCode, $error,
    8, STREAM_CLIENT_CONNECT, $context);
if (!$socket) throw new RuntimeException("Verified TLS socket unavailable");
$crypto = stream_get_meta_data($socket)["crypto"] ?? [];
fclose($socket);
$data = file_get_contents($url."/up", false, $context);
$status = $http_response_header[0] ?? "";
$version = trim(file_get_contents("/etc/wayfindr/version"));
if ($data === false || !preg_match("~^HTTP/\\S+ 200(?: |$)~", $status) || $version !== $expected) {
    throw new RuntimeException("Unexpected verified response or client release");
}
echo json_encode(["php_https" => ["status" => 200, "php_version" => PHP_VERSION, "client_image_version" => $version,
    "tls_protocol" => $crypto["protocol"] ?? null, "peer_verification" => true,
    "php_ca_bundle_sha256" => hash_file("sha256", $bundle)]], JSON_THROW_ON_ERROR), "\n";
PHP

stage=source_service_identity
web_id_before=$("${compose[@]}" ps -q web)
[[ -n $web_id_before && $(docker inspect --format '{{.Image}}' "$web_id_before") == "$source_local_id" ]]
stage=source_php_tls
"${compose[@]}" exec -T web php -r "$tls_probe" -- "$app_url" "$source_tag" </dev/null | tee "$proof_dir/source-php-https.json"

read -r -d '' wss_probe <<'PHP' || :
require "vendor/autoload.php";
$app = require "bootstrap/app.php";
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$config = App\Support\WidgetRealtimeConfig::public();
$expected = parse_url($argv[1]);
if (!is_array($config) || $config["scheme"] !== "https" || $config["host"] !== $expected["host"]
    || (int) $config["port"] !== $expected["port"] || config("app.url") !== $argv[1]) {
    throw new RuntimeException("Unexpected configured browser realtime endpoint");
}
(new App\Support\Updates\ManagedRealtimeProbe())->verify();
echo json_encode(["configured_wss" => ["private_subscription_authenticated" => true,
    "published_nonce_received" => true, "published_probe" => true, "peer_verification" => true,
    "user_session_broadcast_authorization_covered" => false]], JSON_THROW_ON_ERROR), "\n";
PHP
stage=source_wss
"${compose[@]}" exec -T web php -r "$wss_probe" -- "$app_url" </dev/null | tee "$proof_dir/source-wss.json"

stage=target_cache_state
target_probe=$(bash /root/m01-amd64/check-target-preflight.sh "$release_span" "$proof_dir/target-image.json" "$target_ref")
if [[ $target_probe == deferred ]]; then
    # M05 deliberately starts with an uncached target. The clean update later
    # records and verifies its exact local identity before source projection.
    target_receipt_args=(--argjson target '[]' --argjson target_php '[]')
else
    stage=target_php_tls
    docker run --rm --pull never --platform linux/amd64 --network wayfindr-self-hosting_default --read-only \
        --mount "type=volume,source=wayfindr-self-hosting_wayfindr-storage,target=/app/apps/server/storage,readonly" \
        --env "PHP_INI_SCAN_DIR=:$trust_dir" --entrypoint php "$target_ref" \
        -r "$tls_probe" -- "$app_url" "$target_tag" </dev/null | tee "$proof_dir/target-php-https.json"
    target_receipt_args=(--slurpfile target "$proof_dir/target-image.json"
        --slurpfile target_php "$proof_dir/target-php-https.json")
fi

stage=final_receipt
[[ $("${compose[@]}" ps -q web) == "$web_id_before" ]]
[[ ! -e /etc/wayfindr-updater && ! -e /var/lib/wayfindr-updater && ! -e /opt/wayfindr/.updater-enrolled ]]
jq -n --arg app_url "$app_url" --arg span "$release_span" --slurpfile host "$proof_dir/guest-https.json" --slurpfile runtime "$proof_dir/runtime.json" \
    --slurpfile source "$proof_dir/source-image.json" "${target_receipt_args[@]}" \
    --slurpfile source_php "$proof_dir/source-php-https.json" \
    --slurpfile wss "$proof_dir/source-wss.json" --slurpfile services "$proof_dir/source-services.json" \
    '{scope:"disposable AMD64 origin/WSS preflight",app_url:$app_url,runtime:$runtime[0],guest_https:$host[0].guest_https,source_image:$source[0],target_image:$target[0],source_php:$source_php[0].php_https,target_php:$target_php[0].php_https,target_probe_deferred:($span=="failures"),wss:$wss[0].configured_wss,source_services:$services[0],app_unchanged:true,helper_enrolled:false,managed_start_sent:false,target_app_started:false}' | tee "$proof_dir/preflight.json"
