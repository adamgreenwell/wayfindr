#!/bin/bash
set -euo pipefail
umask 077
proof_dir=/var/tmp/wayfindr-m01-proof
source /root/m01-amd64/release-config.sh
cd /opt/wayfindr
compose=(docker --host unix:///var/run/docker.sock --config /etc/wayfindr-updater/docker compose --env-file .env -f compose.yml -f compose.updater.yml)
source_local_id=$(jq -er .local_image_id "$proof_dir/source-image.json")
guest_ca=/usr/local/share/ca-certificates/wayfindr-m01-lab.crt
app_url="https://$(cat "$proof_dir/guest-ip"):8443"
web_id=$("${compose[@]}" ps -q web)
expected_helper=0.11.0
if [[ $release_span == skipped || $release_span == identity || $release_span == restart || $release_span == long || $release_span == reboot || $release_span == migration || $release_span == m14 || $release_span == m15 || $release_span == stale || $release_span == origin || $release_span == realtime ]]; then expected_helper=0.11.1; fi
systemctl is-active --quiet wayfindr-updater.service
if [[ $release_span == m15 ]]; then
    old_operation=$(jq -er .operation_id "$proof_dir/m15-old-journal-after.json")
    old_plan=$(jq -er .plan_id "$proof_dir/m15-old-journal-after.json")
    /usr/local/bin/wayfindr-updater history --json |
        jq -e --arg id "$old_operation" --arg plan "$old_plan" \
            '(.operations | length)==1 and .active_operation==null and
             .operations[0].operation_id==$id and .operations[0].plan_id==$plan and
             .operations[0].phase=="blocked" and .operations[0].checkpoint=="plan_reported" and
             .operations[0].error=="execution_not_available" and .operations[0].mutation_started==false' \
        >/dev/null
    "${compose[@]}" exec -T web php artisan wayfindr:updater-status --json </dev/null |
        jq -e --arg helper "$expected_helper" --arg id "$old_operation" --arg plan "$old_plan" \
            '.status | select(.active_operation==null and .helper_version==$helper and
                              .operation.operation_id==$id and .operation.plan_id==$plan and
                              .operation.phase=="blocked" and .operation.checkpoint=="plan_reported" and
                              .operation.error=="execution_not_available" and
                              .operation.mutation_started==false) |
             {helper_version, authenticated_status:true, active_operation,
              operation:(.operation | {operation_id,request_id,plan_id,phase,checkpoint,error,revision,mutation_started})}' \
        >"$proof_dir/application-helper-status.json"
else
    /usr/local/bin/wayfindr-updater history --json | jq -e '(.operations | length) == 0 and .active_operation == null'
    "${compose[@]}" exec -T web php artisan wayfindr:updater-status --json </dev/null |
        jq -e --arg helper "$expected_helper" '.status | select(.active_operation==null and .operation==null and .helper_version==$helper) | {helper_version, authenticated_status:true, active_operation, operation}' >"$proof_dir/application-helper-status.json"
fi

# Use the installed reviewed helper’s own isolated capture and origin verifier;
# keep effective key bytes only in memory on this guest and emit only verdicts.
/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/nonexistent PYTHONDONTWRITEBYTECODE=1 \
    /usr/bin/python3 - "$app_url" "$source_ref" "$source_local_id" "$web_id" "$source_version" "$source_commit" <<'PY' >"$proof_dir/signed-origin.json"
import json
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/usr/local/lib/wayfindr-updater")
import update_apply
import updater

app_url, source_ref, source_local_id, expected_web, source_version, source_commit = sys.argv[1:]
config = updater.Configuration.load()
assert config.value["image_reference"] == source_ref
engine = update_apply.Engine(config, updater, updater.STATE_DIR)
ids = engine.base.service_ids()
assert ids["web"].startswith(expected_web)
for container in ids.values():
    record = engine.base.inspect(container)
    assert record["image"] == source_local_id and record["state"]["Running"] is True
engine.base.writers(set(ids.values()) | engine.base.dependencies())
identity = engine.base.image_source(source_local_id)
assert identity == {"version": source_version, "commit": source_commit}
assert engine.origin(ids["web"]) == app_url
keys = engine.base.effective_keys(ids["web"])
update_apply.origin_proof(app_url, keys, None, identity, False, updater)
print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "default_os_ca_store": True,
                  "helper_origin_proof": True, "fresh_challenge": True, "signed_response_verified": True,
                  "serving_status": 200, "signed_hold": False, "canonical_services_on_source": len(ids),
                  "source": identity, "helper_version": updater.VERSION, "helper_protocol": updater.PROTOCOL}))
PY

read -r -d '' app_preflight <<'PHP' || :
require "vendor/autoload.php";
$app = require "bootstrap/app.php";
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$config = App\Support\WidgetRealtimeConfig::public();
$expected = parse_url($argv[1]);
$bundle = "/app/apps/server/storage/wayfindr-lab-pki/ca-bundle.pem";
if (config("wayfindr.updates.helper_enabled") !== true || !is_array($config) || $config["scheme"] !== "https"
    || $config["host"] !== $expected["host"] || (int) $config["port"] !== $expected["port"]
    || config("app.url") !== $argv[1] || ini_get("openssl.cafile") !== $bundle || ini_get("curl.cainfo") !== $bundle) {
    throw new RuntimeException("Unexpected enrolled PHP endpoint or trust bundle");
}
if (App\Models\User::query()->count() !== 1 || (new App\Support\Updates\ManagedUpdateGate())->active()) {
    throw new RuntimeException("Expected one synthetic operator on a serving source");
}
(new App\Support\Updates\ManagedRealtimeProbe())->verify();
echo json_encode(["enrolled_https_trust_loaded" => true, "enrolled_wss_verified" => true, "setup_users" => 1,
    "wss_user_session_broadcast_authorization_covered" => false], JSON_THROW_ON_ERROR), "\n";
PHP
"${compose[@]}" exec -T web php -r "$app_preflight" -- "$app_url" </dev/null >"$proof_dir/enrolled-wss.json"
[[ $("curl" --noproxy '*' --fail --silent --show-error --max-time 12 --output /dev/null --write-out '%{http_code} %{ssl_verify_result}' "$app_url/up") == '200 0' ]]
[[ $(systemctl is-enabled wayfindr-updater.service) == enabled ]]
[[ -s $guest_ca ]]
jq -n --arg ca "$guest_ca" --arg image "$source_ref" --slurpfile base "$proof_dir/preflight.json" \
    --slurpfile proof "$proof_dir/signed-origin.json" --slurpfile wss "$proof_dir/enrolled-wss.json" \
    --slurpfile helper "$proof_dir/application-helper-status.json" \
    '($base[0] | del(.app_unchanged)) + {source_release_unchanged:true, helper_enrolled:true,helper_overlay_activated:true, helper:$helper[0],
       signed_source_origin:$proof[0], enrolled_application:$wss[0],
       host_public_ca_file:$ca, source_image_reference:$image, source_web_recreated_for_enrollment_overlay:true}' \
    >"$proof_dir/final-preflight.json"
cat "$proof_dir/final-preflight.json"
