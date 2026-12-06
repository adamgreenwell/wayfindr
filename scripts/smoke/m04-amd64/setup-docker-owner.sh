#!/usr/bin/env bash
# Create a genuinely owner-managed stack from the public v1.7.1 tree.
set -euo pipefail
umask 077

stage=${1:?source or restore required}
[[ $stage == source || $stage == restore ]]
owner=$(cat /root/m04-amd64/owner)
[[ $owner == external-docker || $owner == source-build || $owner == deployment-platform ]]
proof=/var/tmp/wayfindr-m01-proof
owner_stage=preflight
trap 'code=$?; trap - ERR; printf "M04_OWNER_INSTALL_STAGE %s\n" "$owner_stage" >&2; exit "$code"' ERR
source /root/m01-amd64/release-config.sh
[[ $release_span == identity && $source_tag == v1.7.1 ]]
[[ ! -e /opt/wayfindr && ! -e /etc/wayfindr-updater && ! -e /var/lib/wayfindr-updater ]]

owner_stage=packages
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git
owner_stage=public_checkout
git -c advice.detachedHead=false clone --depth 1 --branch "$source_tag" \
  https://github.com/adamgreenwell/wayfindr.git /opt/wayfindr-public >/dev/null 2>&1
[[ $(git -C /opt/wayfindr-public rev-parse HEAD) == "$source_commit" ]]
[[ -z $(git -C /opt/wayfindr-public status --porcelain --untracked-files=all) ]]
test -s /opt/wayfindr-public/docker/self-hosting/compose.yml
test -s /opt/wayfindr-public/scripts/self-host/generate-env.sh

install -d -m 0700 /opt/wayfindr
install -m 0600 /opt/wayfindr-public/docker/self-hosting/compose.yml /opt/wayfindr/compose.yml
app_url="https://$(cat "$proof/guest-ip"):8443"
owner_stage=environment
bash /opt/wayfindr-public/scripts/self-host/generate-env.sh \
  --app-url "$app_url" --behind-proxy --output /opt/wayfindr/.env
if [[ $owner == source-build ]]; then
  owner_stage=source_build_inputs
  image=wayfindr-local:m04-source
else
  image=$source_ref
fi
python3 - /opt/wayfindr/.env "$owner" "$image" <<'PY'
from pathlib import Path
import sys
path=Path(sys.argv[1]); owner,image=sys.argv[2:]
lines=path.read_text().splitlines()
matches=[i for i,line in enumerate(lines) if line.startswith('WAYFINDR_IMAGE=')]
assert len(matches)==1
lines[matches[0]]='WAYFINDR_IMAGE='+image
assert not any(line.startswith('WAYFINDR_INSTALLATION_OWNERSHIP=') for line in lines)
lines.append('WAYFINDR_INSTALLATION_OWNERSHIP='+owner)
lines.append('PHP_INI_SCAN_DIR=:/app/apps/server/storage/wayfindr-lab-pki')
path.write_text('\n'.join(lines)+'\n'); path.chmod(0o600)
PY

if [[ $owner == source-build ]]; then
  # The documented overlay is applied from the clean public checkout. Only
  # after the build do we run the detached operator-controlled Compose stack.
  cp /opt/wayfindr/.env /opt/wayfindr-public/docker/self-hosting/.env
  printf 'WAYFINDR_BUILD_VERSION=1.7.1-dev\n' \
    >>/opt/wayfindr-public/docker/self-hosting/.env
  printf 'WAYFINDR_BUILD_COMMIT=%s\n' "$source_commit" \
    >>/opt/wayfindr-public/docker/self-hosting/.env
  [[ -z $(git -C /opt/wayfindr-public status --porcelain --untracked-files=all) ]]
  cd /opt/wayfindr-public/docker/self-hosting
  owner_stage=source_build
  docker compose --env-file .env -f compose.yml -f compose.build.yml build web >/dev/null
  owner_stage=source_image
  image_id=$(docker image inspect "$image" --format '{{.Id}}')
  [[ $image_id =~ ^sha256:[a-f0-9]{64}$ ]]
  [[ $(docker run --rm --pull never --entrypoint cat "$image" /etc/wayfindr/commit) == "$source_commit" ]]
else
  owner_stage=published_image
  docker pull --platform linux/amd64 "$source_ref" >/dev/null
  docker image inspect "$source_ref" | jq -e \
    --arg index "$source_index" --arg config "$(jq -r .identity.source_amd64_config /root/m01-amd64/release-pairs.json)" \
    --arg commit "$source_commit" --arg store "$(cat /root/m01-amd64/store)" \
    '.[0] | .Id==(if $store=="classic" then $config else $index end) and
     .Config.Labels["org.opencontainers.image.revision"]==$commit and
     (.RepoDigests|index("ghcr.io/adamgreenwell/wayfindr@"+$index))!=null' >/dev/null
fi

# `storage-init` is part of the public Compose file. It creates a private
# volume and network before the owner starts the seven long-running services.
owner_stage=storage_init
cd /opt/wayfindr
docker compose --env-file .env -f compose.yml run --rm --no-deps -T \
  --entrypoint sh storage-init -ceu '
    trust=/app/apps/server/storage/wayfindr-lab-pki
    mkdir -p "$trust"
    cat /etc/ssl/certs/ca-certificates.crt - > "$trust/ca-bundle.pem"
    printf "openssl.cafile=%s/ca-bundle.pem\ncurl.cainfo=%s/ca-bundle.pem\n" "$trust" "$trust" > "$trust/99-wayfindr-lab-ca.ini"
    chmod 0644 "$trust"/*
  ' </usr/local/share/ca-certificates/wayfindr-m01-lab.crt >/dev/null

if [[ $owner == deployment-platform ]]; then
  owner_stage=portainer_stack
  bash /root/m04-amd64/portainer/setup.sh
else
  owner_stage=compose_stack
  docker compose --env-file .env -f compose.yml up -d --wait --wait-timeout 180 >/dev/null
fi
owner_stage=service_roles
for role in web queue backup-queue scheduler reverb postgres redis; do
  [[ $(docker compose --env-file .env -f compose.yml ps --status running -q "$role" | wc -l) -eq 1 ]]
done
if [[ $owner == source-build ]]; then
  owner_stage=baked_identity
  built_id=$(docker image inspect "$image" --format '{{.Id}}')
  for role in web queue backup-queue scheduler reverb; do
    [[ $(docker inspect --format '{{.Image}}' "$(docker compose --env-file .env -f compose.yml ps -q "$role")") == "$built_id" ]]
  done
  [[ $(docker exec wayfindr-self-hosting-web-1 cat /etc/wayfindr/version) == 1.7.1-dev ]]
  [[ $(docker exec wayfindr-self-hosting-web-1 cat /etc/wayfindr/commit) == "$source_commit" ]]
fi
owner_stage=origin_health
[[ $(curl --noproxy '*' --fail --silent --show-error --max-time 12 -o /dev/null -w '%{http_code} %{ssl_verify_result}' "$app_url/up") == '200 0' ]]
owner_stage=public_receipt
docker compose --env-file .env -f compose.yml ps --format json |
  jq -cs '[.[] | {Service,State,Health}]' >"$proof/source-services.json"
install -d -m 0700 /var/tmp/wayfindr-m04-public
jq -cn --arg owner "$owner" --arg stage "$stage" --arg commit "$source_commit" \
  --arg image "$image" \
  '{owner:$owner,stage:$stage,public_checkout_commit:$commit,
    public_checkout_clean_at_deploy:true,source_image_reference:$image,
    manual_compose_install_verified:($owner=="external-docker"),
    clean_public_checkout_verified:($owner=="source-build"),
    baked_commit_in_running_web_verified:($owner=="source-build"),
    helper_enrolled:false}' >"/var/tmp/wayfindr-m04-public/owner-install-$stage.json"
trap - ERR
echo "M04 $stage $owner stack started from exact public source."
