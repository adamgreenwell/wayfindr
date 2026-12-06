#!/usr/bin/env bash
# Read-only public-release Plan on the still-running source after the fault.
set -euo pipefail
umask 077

test "$(cat /root/m01-amd64/span)" = identity
proof=/var/tmp/wayfindr-m01-proof
web=wayfindr-self-hosting-web-1
test ! -e "$proof/identity-guidance-private.json"
# GitHub-hosted VMs share public API egress with other jobs. A published
# read-only Plan can hit the unauthenticated hourly limit; retry only that
# explicit refusal, keeping every response private and the total wait bounded.
for attempt in {1..13}; do
    set +e
    docker exec -w /app/apps/server "$web" php artisan wayfindr:update-plan \
        --ref=v1.7.2 --json >"$proof/identity-guidance-private.json" \
        2>"$proof/identity-guidance-stderr-private.log"
    code=$?
    set -e
    if [[ "$code" -ne 1 ]] || ! jq -e '.status == "failed" and .reason == "metadata_rate_limited"' \
        "$proof/identity-guidance-private.json" >/dev/null 2>&1; then
        break
    fi
    if [[ "$attempt" -eq 13 ]]; then break; fi
    sleep 300
done
if [[ "$code" -ne 78 ]]; then
    # The full response stays on the disposable VM. Only fixed result codes
    # may reach the GitHub job log when this preflight fails.
    jq -r --argjson code "$code" '
        "M03_PLAN_DIAG exit=\($code) status=\(if .status == "failed" then "failed" elif .status == "identity_conflict" then "identity_conflict" else "other" end) reason=\(if (.reason | type) == "string" and (.reason | test("^[a-z_]{1,60}$")) then .reason else "none" end)"
    ' "$proof/identity-guidance-private.json" 2>/dev/null ||
        printf 'M03_PLAN_DIAG exit=%s status=unreadable reason=none\n' "$code"
    exit 1
fi
if ! jq -e --arg source c47a3d6f342d4ba98c11b1e7353942320b45f0ec \
    --arg conflict 4b9c621da22c8528173fb585d324ba4afd958f19 '
    .status=="identity_conflict" and .source.runtime_version=="v1.7.1" and
    .source.runtime_commit==$source and .source.recorded_version=="1.7.1" and
    .source.recorded_commit==$conflict and .target.tag=="v1.7.2" and
    .managed.eligible==false and
    (.managed.blockers | index("source_state_identity_mismatch")!=null and
                         index("release_identity_conflict")!=null) and
    .manual.prerequisites_clear==false' "$proof/identity-guidance-private.json" >/dev/null; then
    jq -r --arg source c47a3d6f342d4ba98c11b1e7353942320b45f0ec \
        --arg conflict 4b9c621da22c8528173fb585d324ba4afd958f19 '
        "M03_PLAN_DIAG shape status=\(.status == "identity_conflict") runtime=\(.source.runtime_version == "v1.7.1" and .source.runtime_commit == $source) recorded=\(.source.recorded_version == "1.7.1" and .source.recorded_commit == $conflict) target=\(.target.tag == "v1.7.2") managed=\(.managed.eligible == false) blockers=\((.managed.blockers | index("source_state_identity_mismatch") != null and index("release_identity_conflict") != null)) manual=\(.manual.prerequisites_clear == false)"
    ' "$proof/identity-guidance-private.json" 2>/dev/null ||
        printf 'M03_PLAN_DIAG shape unreadable\n'
    jq -r '
        "M03_PLAN_IDENTITY version=\(if (.source.runtime_version | type) == "string" and (.source.runtime_version | test("^[0-9A-Za-z.+-]{1,40}$")) then .source.runtime_version else "unknown" end) commit=\(if (.source.runtime_commit | type) == "string" and (.source.runtime_commit | test("^[0-9a-fA-F]{40}$")) then .source.runtime_commit else "unknown" end)"
    ' "$proof/identity-guidance-private.json" 2>/dev/null ||
        printf 'M03_PLAN_IDENTITY version=unknown commit=unknown\n'
    exit 1
fi
jq '{schema:1,plan_status:.status,source:{runtime_version:.source.runtime_version,
    runtime_commit:.source.runtime_commit,recorded_version:.source.recorded_version,
    recorded_commit:.source.recorded_commit},target_tag:.target.tag,
    blockers:.managed.blockers,managed_eligible:.managed.eligible,
    manual_prerequisites_clear:.manual.prerequisites_clear,
    manual_guidance:.manual.guidance}' "$proof/identity-guidance-private.json" \
    >"$proof/identity-guidance.json"
echo 'Published read-only Plan refused the recorded source identity.'
