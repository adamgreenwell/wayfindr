#!/bin/bash
set -euo pipefail
umask 077

stage=${1:-}
password_file=${2:-}
expected_version=${3:-}
[[ $stage == updated_source || $stage == refused_source || $stage == refused_metadata || $stage == independent_restore || $stage == independent_restore_cold_boot ]]
source /root/m01-amd64/release-config.sh
[[ $expected_version == "$target_tag" || $expected_version == "$source_tag" ]]
[[ $(id -u) == 0 && -s $password_file ]]
proof=/var/tmp/wayfindr-m01-proof
[[ -s $proof/guest-ip && -s /root/m01-amd64/support-loop.sh ]]
web=wayfindr-self-hosting-web-1
site_public_key=$(docker exec "$web" php -r '
    require "/app/apps/server/vendor/autoload.php";
    $app = require "/app/apps/server/bootstrap/app.php";
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    $fixture = json_decode(file_get_contents("/app/apps/server/storage/app/m01-private.json"), true,
        flags: JSON_THROW_ON_ERROR);
    $siteId = $fixture["site_id"] ?? null;
    if (! is_int($siteId)) {
        throw new RuntimeException("fixture_site_invalid");
    }
    echo App\Models\Site::query()->findOrFail($siteId)->public_key;
')
[[ -n $site_public_key && ${#site_public_key} -lt 200 ]]
export WAYFINDR_BASE_URL="https://$(cat "$proof/guest-ip"):8443"
export WAYFINDR_SITE_PUBLIC_KEY="$site_public_key"
export WAYFINDR_AGENT_EMAIL=operator@example.test
export WAYFINDR_AGENT_PASSWORD="$(cat "$password_file")"
export WAYFINDR_SMOKE_EXPECT_OPERATOR_VERSION="$expected_version"
export WAYFINDR_VISITOR_SMOKE_MODE=api
export WAYFINDR_SMOKE_PHP_COMPOSE_FILE=/opt/wayfindr/compose.yml
export WAYFINDR_SMOKE_PHP_ENV_FILE=/opt/wayfindr/.env
export WAYFINDR_SMOKE_PHP_PROJECT=wayfindr-self-hosting
log="$proof/support-loop-$stage-private.log"
[[ ! -e $log ]]
if bash /root/m01-amd64/support-loop.sh >"$log" 2>&1; then
    grep -Fq 'Support-loop smoke passed.' "$log"
    jq -nc --arg stage "$stage" --arg version "$expected_version" \
        '{stage:$stage,expected_version:$version,passed:true,
          visitor_bootstrap_conversation_message:true,
          authenticated_agent_dashboard_and_conversation:true,
          ticket_created_and_read:true,default_guest_ca_trust:true}' \
        >"$proof/support-loop-$stage.json"
    cat "$proof/support-loop-$stage.json"
else
    code=$?
    jq -nc --arg stage "$stage" --arg version "$expected_version" --argjson exit_code "$code" \
        '{stage:$stage,expected_version:$version,passed:false,exit_code:$exit_code}' \
        >"$proof/support-loop-$stage.json"
    cat "$proof/support-loop-$stage.json"
    exit "$code"
fi
