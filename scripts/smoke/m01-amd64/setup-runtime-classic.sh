#!/bin/bash
set -euo pipefail
umask 077

[[ $(uname -m) == x86_64 ]]
[[ $(ps -o comm= -p 1) == systemd ]]
[[ -z $(findmnt -rn -t virtiofs,9p,fuse.sshfs) ]]
[[ ! -e /opt/wayfindr && ! -e /etc/wayfindr-updater && ! -e /var/lib/wayfindr-updater ]]

export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-get -qq -y install ca-certificates curl jq caddy openssl
[[ $(systemctl is-active docker) == active ]]
[[ $(docker version --format '{{.Server.Version}}') == 29.1.3 ]]
[[ $(docker compose version --short) == 5.8.1 ]]
store=$(cat /root/m01-amd64/store)
[[ $store == classic || $store == containerd ]]
docker info --format '{{json .}}' | python3 -c 'import json,sys; info=json.load(sys.stdin); status=dict(info["DriverStatus"] or ()); store=sys.argv[1]; assert (info["Driver"]=="overlay2" and "driver-type" not in status) if store=="classic" else status.get("driver-type")=="io.containerd.snapshotter.v1"' "$store"
[[ -z $(docker ps -aq) ]]

install -d -m 0700 /var/tmp/wayfindr-m01-proof
ip_address=$(ip -j -4 route get 192.0.2.1 | jq -er '.[0].prefsrc | select(test("^[0-9.]+$"))')
printf '%s\n' "$ip_address" >/var/tmp/wayfindr-m01-proof/guest-ip
cat >/etc/caddy/Caddyfile <<EOF
{
    auto_https disable_redirects
}

https://$ip_address:8443 {
    bind $ip_address
    tls internal
    reverse_proxy 127.0.0.1:8000
}
EOF
chmod 0644 /etc/caddy/Caddyfile
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
systemctl restart caddy
for attempt in {1..30}; do
    [[ -s /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt ]] && break
    sleep 1
done
install -m 0644 /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt /usr/local/share/ca-certificates/wayfindr-m01-lab.crt
update-ca-certificates

kernel=$(uname -r)
os_version=$(. /etc/os-release; printf '%s' "$PRETTY_NAME")
docker_engine=$(docker version --format '{{.Server.Version}}')
compose_version=$(docker compose version --short)
ca_fingerprint=$(openssl x509 -in /usr/local/share/ca-certificates/wayfindr-m01-lab.crt -noout -sha256 -fingerprint | cut -d= -f2)
jq -cn --arg guest "$os_version" --arg arch "$(uname -m)" --arg kernel "$kernel" --arg docker "$docker_engine" --arg compose "$compose_version" --arg caddy "$(caddy version)" --arg ca "$ca_fingerprint" --arg store "$store" '{guest:$guest,architecture:$arch,kernel:$kernel,docker_engine:$docker,compose:$compose,store:(if $store=="classic" then "classic overlay2" else "containerd" end),caddy:$caddy,ca_fingerprint_sha256:$ca,no_host_mounts:true}' | tee /var/tmp/wayfindr-m01-proof/runtime.json
