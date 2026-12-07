#!/usr/bin/env bash
# Deny only Docker daemon HTTPS pulls, while leaving application transport intact.
set -euo pipefail
umask 077

action=${1:-}
[[ $action == enable || $action == direct || $action == after_start || $action == clear ]]
source /root/m01-amd64/release-config.sh
test "$release_span" = failures
proof=/var/tmp/wayfindr-m01-proof
dropin=/etc/systemd/system/docker.service.d/wayfindr-m05-proxy.conf

case $action in
    enable)
        test ! -e "$dropin"
        if docker image inspect "$target_ref" >/dev/null 2>&1; then
            echo 'M05 target was cached before the pull fault.' >&2
            exit 1
        fi
        install -d -m 0755 "$(dirname "$dropin")"
        printf '[Service]\nEnvironment="HTTPS_PROXY=http://127.0.0.1:9"\nEnvironment="HTTP_PROXY=http://127.0.0.1:9"\n' >"$dropin"
        chmod 0644 "$dropin"
        systemctl daemon-reload
        systemctl restart docker
        test "$(systemctl is-active docker)" = active
        systemctl show docker -p Environment | grep -Fq 'HTTPS_PROXY=http://127.0.0.1:9'
        ;;
    direct)
        test -s "$dropin"
        if docker image inspect "$target_ref" >/dev/null 2>&1; then
            echo 'M05 target was cached during the pull fault.' >&2
            exit 1
        fi
        set +e
        docker pull --platform linux/amd64 "$target_ref" \
            >"$proof/m05-direct-pull-private.log" 2>&1
        code=$?
        set -e
        test "$code" -ne 0
        if docker image inspect "$target_ref" >/dev/null 2>&1; then
            echo 'M05 target became cached despite the pull fault.' >&2
            exit 1
        fi
        jq -cn --argjson code "$code" \
            '{schema:1,scope:"docker_daemon_https_proxy_127_0_0_1_9",
              target_uncached:true,direct_pull_denied:true,direct_pull_exit:$code}' \
            >"$proof/pull-denial.json"
        ;;
    after_start)
        operation_id=${2:-}
        [[ $operation_id =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]
        test -s "$dropin"
        test ! -e "$proof/pull-after-start-uncached.json"
        test "$(systemctl is-active docker)" = active
        systemctl show docker -p Environment | grep -Fq 'HTTPS_PROXY=http://127.0.0.1:9'
        test "$(docker version --format '{{.Server.Version}}')" = 29.1.3
        status=$(/usr/local/bin/wayfindr-updater status --operation "$operation_id" --json)
        jq -e --arg operation "$operation_id" --arg tag "$target_tag" '
            .helper_version=="0.11.0" and .active_operation==null and
            (.generation | test("^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")) and
            .operation.executor_generation==.generation and
            .operation.operation_id==$operation and .operation.release_tag==$tag and
            .operation.phase=="failed_safe" and .operation.checkpoint=="previous_serving_verified" and
            .operation.error=="artifact_verification_failed" and .operation.mutation_started==false and
            (.operation.plan_id | test("^[0-9a-f]{64}$")) and
            (.operation.revision | type=="number" and .>=1 and .==floor)' <<<"$status" >/dev/null
        if docker image inspect "$target_ref" >"$proof/m05-after-start-image-inspect-private.log" 2>&1; then
            echo 'M05 target became cached after the failed Start.' >&2
            exit 1
        fi
        grep -Fq 'No such image:' "$proof/m05-after-start-image-inspect-private.log"
        jq -c '{schema:1,scope:"docker_daemon_https_proxy_127_0_0_1_9",
                helper_version,executor_generation:.generation,
                operation:(.operation | {operation_id,requested_tag:.release_tag,plan_id,
                    phase,checkpoint,error,mutation_started,revision,
                    source:(.source | {version,commit}),
                    target:(.target | {tag,version,commit,image_digest})}),
                proxy_enabled_at_observation:true,target_uncached_after_start:true}' <<<"$status" \
            >"$proof/pull-after-start-uncached.json"
        ;;
    clear)
        test -s "$dropin"
        rm -- "$dropin"
        systemctl daemon-reload
        systemctl restart docker
        test "$(systemctl is-active docker)" = active
        if systemctl show docker -p Environment | grep -Fq '127.0.0.1:9'; then
            echo 'M05 Docker proxy remained installed after clearance.' >&2
            exit 1
        fi
        ;;
esac
echo "M05 Docker pull fault $action verified."
