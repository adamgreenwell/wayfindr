#!/usr/bin/env bash
# Read-only public-release Plan on the still-running source after the fault.
set -euo pipefail
umask 077

test "$(cat /root/m01-amd64/span)" = identity
proof=/var/tmp/wayfindr-m01-proof
web=wayfindr-self-hosting-web-1
test ! -e "$proof/identity-guidance-private.json"
set +e
docker exec -w /app/apps/server "$web" php artisan wayfindr:update-plan \
    --ref=v1.7.2 --json >"$proof/identity-guidance-private.json" \
    2>"$proof/identity-guidance-stderr-private.log"
code=$?
set -e
test "$code" -eq 78
jq -e --arg source c47a3d6f342d4ba98c11b1e7353942320b45f0ec \
    --arg conflict 4b9c621da22c8528173fb585d324ba4afd958f19 '
    .status=="identity_conflict" and .source.runtime_version=="1.7.1" and
    .source.runtime_commit==$source and .source.recorded_version=="1.7.1" and
    .source.recorded_commit==$conflict and .target.tag=="v1.7.2" and
    .managed.eligible==false and
    (.managed.blockers | index("source_state_identity_mismatch")!=null and
                         index("release_identity_conflict")!=null) and
    .manual.prerequisites_clear==false' "$proof/identity-guidance-private.json" >/dev/null
jq '{schema:1,plan_status:.status,source:{runtime_version:.source.runtime_version,
    runtime_commit:.source.runtime_commit,recorded_version:.source.recorded_version,
    recorded_commit:.source.recorded_commit},target_tag:.target.tag,
    blockers:.managed.blockers,managed_eligible:.managed.eligible,
    manual_prerequisites_clear:.manual.prerequisites_clear,
    manual_guidance:.manual.guidance}' "$proof/identity-guidance-private.json" \
    >"$proof/identity-guidance.json"
echo 'Published read-only Plan refused the recorded source identity.'
