#!/usr/bin/env bash
set -euo pipefail
umask 077
proof=/var/tmp/wayfindr-m01-proof
public=/var/tmp/wayfindr-m04-public
owner=$(cat /root/m04-amd64/owner)
[[ $owner == external-docker || $owner == source-build || $owner == deployment-platform ]]
refusal_stage=preflight
on_exit() {
  local code=$?
  if (( code != 0 )); then
    printf 'M04_REFUSAL_STAGE %s\n' "$refusal_stage" >&2
  fi
}
trap on_exit EXIT
install -d -m 0700 "$public"
python3 /root/m04-amd64/host-snapshot.py "$proof/host-before-cli.json"
expected=update_available
expected_exit=0
if [[ $owner == source-build ]]; then expected=identity_unknown; expected_exit=78; fi
case $owner in
  external-docker)
    expected_guidance='Pull the selected image and recreate the containers through your Docker or Compose deployment.' ;;
  source-build)
    expected_guidance='Update and rebuild your source image, then redeploy it through the system that owns the deployment.' ;;
  deployment-platform)
    expected_guidance='Update Wayfindr through the deployment platform that manages this installation.' ;;
esac
refusal_stage=cli_refusal
set +e
docker exec -w /app/apps/server wayfindr-self-hosting-web-1 \
  php artisan wayfindr:update-plan --ref=v1.7.2 --json \
  >"$proof/plan-private.json" 2>"$proof/plan-private.log"
code=$?
set -e
# The unchanged published planner reads GitHub without authentication. When
# that public budget is exhausted, wait only for a verified reset from the
# same web container, then make one more read-only Plan. No owner refusal is
# inferred from the probe or a previously captured release metadata object.
if [[ $code == 1 ]] && jq -e '.status=="failed" and .reason=="metadata_rate_limited"' \
    "$proof/plan-private.json" >/dev/null 2>&1 &&
    python3 /root/m04-amd64/metadata-reset.py; then
  set +e
  docker exec -w /app/apps/server wayfindr-self-hosting-web-1 \
    php artisan wayfindr:update-plan --ref=v1.7.2 --json \
    >"$proof/plan-private.json" 2>"$proof/plan-private.log"
  code=$?
  set -e
fi
if [[ $code == 1 ]] && jq -e '.status=="failed" and .reason=="metadata_rate_limited"' \
    "$proof/plan-private.json" >/dev/null 2>&1; then
  printf 'M04_REFUSAL_DETAIL metadata_rate_limited\n' >&2
fi
[[ $code == "$expected_exit" ]]
refusal_stage=cli_contract
source /root/m01-amd64/release-config.sh
jq -e --arg status "$expected" --arg owner "$owner" --arg commit "$source_commit" \
  --arg guidance "$expected_guidance" \
  --arg target "$target_tag" --arg target_commit "$target_commit" \
  '.status==$status and .installation.ownership==$owner and
   .installation.enrolled==false and .source.runtime_commit==$commit and
   .target.tag==$target and .target.commit==$target_commit and
   .managed.eligible==false and .managed.execution_available==false and
   (.managed.blockers|index("ownership_not_installer_managed")!=null) and
   .manual.guidance==$guidance and .manual.helper_required==false' \
   "$proof/plan-private.json" >/dev/null
python3 /root/m04-amd64/host-snapshot.py "$proof/host-after-cli.json"
cmp "$proof/host-before-cli.json" "$proof/host-after-cli.json"
refusal_stage=authenticated_refusal
python3 /root/m04-amd64/host-snapshot.py "$proof/host-before-api.json"
python3 /root/m04-amd64/operator-refusal.py "$proof/operator-refusal.json"
python3 /root/m04-amd64/host-snapshot.py "$proof/host-after-api.json"
cmp "$proof/host-before-api.json" "$proof/host-after-api.json"
refusal_stage=public_receipt
jq -n --arg owner "$owner" --arg status "$expected" --argjson exit "$code" \
  --slurpfile api "$proof/operator-refusal.json" \
  '{status:$status,planner_exit:$exit,reported_owner:$owner,
    helper_enrolled:false,managed_eligible:false,managed_execution_available:false,
    ownership_blocker_present:true,manual_guidance_verified:true,
    before_after_host_snapshot_equal:true,updater_paths_absent:true,
    authenticated_http_status:$api[0].http_status,
    authenticated_reason:$api[0].reason,
    authenticated_host_snapshot_equal:true}' >"$public/plan.json"
echo 'M04 read-only CLI and authenticated operator refusals passed.'
