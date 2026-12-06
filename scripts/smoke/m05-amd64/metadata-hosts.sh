#!/usr/bin/env bash
# Deny only the metadata endpoint inside the published web container.
set -euo pipefail
umask 077

action=${1:-}
[[ $action == enable || $action == direct || $action == clear ]]
proof=/var/tmp/wayfindr-m01-proof
web=wayfindr-self-hosting-web-1
saved=$proof/m05-web-hosts-private

case $action in
    enable)
        test ! -e "$saved"
        docker cp "$web:/etc/hosts" "$saved"
        chmod 0600 "$saved"
        docker exec -u 0:0 "$web" sh -c \
            'printf "\n127.0.0.1 api.github.com\n" >> /etc/hosts'
        ;;
    direct)
        test -s "$saved"
        set +e
        docker exec "$web" curl --noproxy '*' --connect-timeout 2 --max-time 5 \
            --silent --show-error https://api.github.com/repos/adamgreenwell/wayfindr \
            >"$proof/m05-metadata-denial-private.log" 2>&1
        code=$?
        set -e
        test "$code" -eq 7
        jq -cn --argjson code "$code" \
            '{schema:1,endpoint:"api.github.com",scope:"web_container_hosts",
              direct_denial_exit:$code,transport_denial_observed:true}' \
            >"$proof/metadata-denial.json"
        ;;
    clear)
        test -s "$saved"
        docker exec -i -u 0:0 "$web" sh -c 'cat > /etc/hosts' <"$saved"
        docker cp "$web:/etc/hosts" "$proof/m05-web-hosts-restored-private"
        cmp -s "$saved" "$proof/m05-web-hosts-restored-private"
        ;;
esac
echo "M05 web-container metadata fault $action verified."
