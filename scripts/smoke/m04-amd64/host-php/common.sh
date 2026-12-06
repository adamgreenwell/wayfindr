#!/usr/bin/env bash
# Shared, guest-local host PHP installation. Never run on a developer machine.
set -euo pipefail
umask 077

HOST_HARNESS=/root/m04-amd64/host-php
HOST_PROOF=/var/tmp/wayfindr-m04-proof
HOST_PUBLIC=/var/tmp/wayfindr-m04-public
HOST_APP=/opt/wayfindr/apps/server
HOST_ORIGIN=https://10.0.2.15:8443
HOST_TAG=v1.7.1
HOST_COMMIT=c47a3d6f342d4ba98c11b1e7353942320b45f0ec
WEED_SHA=f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c

host_preflight() {
    [[ $(id -u) == 0 && $(uname -m) == x86_64 ]]
    [[ $(. /etc/os-release; printf %s "$VERSION_ID") == 24.04 ]]
    [[ $(ps -o comm= -p 1) == systemd ]]
    [[ $(systemd-detect-virt --vm) == kvm ]]
    [[ -z $(findmnt -rn -t virtiofs,9p,fuse.sshfs) ]]
    ! command -v docker >/dev/null 2>&1
    [[ ! -e /var/lib/docker && ! -e /etc/docker && ! -e /etc/wayfindr-updater && ! -e /var/lib/wayfindr-updater ]]
    install -d -m 0700 "$HOST_PROOF" "$HOST_PROOF/logs" "$HOST_PUBLIC"
}

host_docker_absent() {
    ! command -v docker >/dev/null 2>&1 || return 1
    ! systemctl list-unit-files docker.service --no-legend 2>/dev/null | grep -q . || return 1
    [[ ! -e /var/lib/docker && ! -e /etc/docker && ! -e /etc/wayfindr-updater && ! -e /var/lib/wayfindr-updater ]] || return 1
    [[ ! -e /opt/wayfindr/.updater-enrolled ]]
}

host_packages() {
    export DEBIAN_FRONTEND=noninteractive
    apt-get -qq update
    apt-get -qq -y install --no-install-recommends ca-certificates curl git jq openssl python3 \
        software-properties-common caddy postgresql postgresql-client redis-server composer
    # Ubuntu 24.04's default PHP series does not meet this release's Composer floor.
    # The Ondrej PPA supplies PHP 8.4 packages for this host-PHP owner fixture.
    add-apt-repository -y ppa:ondrej/php >/dev/null
    apt-get -qq update
    apt-get -qq -y install --no-install-recommends php8.4-cli php8.4-fpm php8.4-curl \
        php8.4-gd php8.4-intl php8.4-pgsql php8.4-mbstring php8.4-xml php8.4-zip \
        php8.4-bcmath
    update-alternatives --set php /usr/bin/php8.4
    php8.4 -r 'if (PHP_VERSION_ID < 80401) exit(78); foreach (["curl","gd","intl","pdo_pgsql","mbstring","xml"] as $e) if (!extension_loaded($e)) exit(78);'
    php8.4 -r 'if (version_compare(curl_version()["version"], "7.59.0", "<")) exit(78);'
    systemctl enable --now postgresql redis-server php8.4-fpm caddy
}

host_weed_binary() {
    local archive=$1
    if [[ ! -s $archive ]]; then
        curl --proto '=https' --tlsv1.2 -fsSL --retry 3 --max-time 120 \
            https://github.com/seaweedfs/seaweedfs/releases/download/4.55/linux_amd64.tar.gz -o "$archive"
    fi
    printf '%s  %s\n' "$WEED_SHA" "$archive" | sha256sum -c --status
    tar -C /usr/local/bin -xzf "$archive" weed
    chmod 0755 /usr/local/bin/weed
}

host_source_checkout() {
    [[ ! -e /opt/wayfindr ]]
    git clone -q --depth 1 --branch "$HOST_TAG" --single-branch \
        https://github.com/adamgreenwell/wayfindr.git /opt/wayfindr
    [[ $(git -C /opt/wayfindr rev-parse HEAD) == "$HOST_COMMIT" ]]
    git -C /opt/wayfindr tag --points-at HEAD | grep -Fxq "$HOST_TAG"
    [[ -z $(git -C /opt/wayfindr status --porcelain) ]]
    chmod -R a+rX /opt/wayfindr
}

host_env_value() {
    local key=$1
    sed -n "s/^${key}=//p" "$HOST_APP/.env" | tail -n 1
}

host_source_env() {
    local current previous db_password attachment_secret backup_secret reverb_secret
    current=$(openssl rand -base64 32 | tr -d '\n')
    previous=$(openssl rand -base64 32 | tr -d '\n')
    db_password=$(openssl rand -hex 24)
    attachment_secret=$(openssl rand -hex 24)
    backup_secret=$(openssl rand -hex 24)
    reverb_secret=$(openssl rand -hex 24)
    cat >"$HOST_APP/.env" <<ENV
APP_NAME=Wayfindr
APP_ENV=production
APP_KEY=base64:$current
APP_PREVIOUS_KEYS=base64:$previous
APP_DEBUG=false
APP_URL=$HOST_ORIGIN
WAYFINDR_VERSION=1.7.1
WAYFINDR_COMMIT=$HOST_COMMIT
WAYFINDR_INSTALLATION_OWNERSHIP=host-php
WAYFINDR_INSTALLATION_ID=m04-host-php-amd64
WAYFINDR_UPDATER_ENABLED=false
DB_CONNECTION=pgsql
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=wayfindr
DB_USERNAME=wayfindr
DB_PASSWORD=$db_password
SESSION_DRIVER=database
SESSION_SECURE_COOKIE=true
CACHE_STORE=redis
QUEUE_CONNECTION=redis
REDIS_CLIENT=predis
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
BROADCAST_CONNECTION=reverb
REVERB_APP_ID=wayfindr-m04
REVERB_APP_KEY=wayfindr-m04-public
REVERB_APP_SECRET=$reverb_secret
REVERB_HOST=10.0.2.15
REVERB_PORT=8443
REVERB_SCHEME=https
REVERB_SERVER_HOST=127.0.0.1
REVERB_SERVER_PORT=8080
MAIL_MAILER=log
WAYFINDR_ATTACHMENT_STORAGE_DISK=attachments
WAYFINDR_ATTACHMENT_S3_KEY=wayfindr-m04-attachments
WAYFINDR_ATTACHMENT_S3_SECRET=$attachment_secret
WAYFINDR_ATTACHMENT_S3_REGION=us-east-1
WAYFINDR_ATTACHMENT_S3_BUCKET=wayfindr-m04-attachments
WAYFINDR_ATTACHMENT_S3_ENDPOINT=http://127.0.0.1:8333
WAYFINDR_ATTACHMENT_S3_USE_PATH_STYLE=true
WAYFINDR_ATTACHMENT_S3_ROOT=attachments
WAYFINDR_ATTACHMENT_S3_ACL=private
WAYFINDR_BACKUP_DISK=backups
WAYFINDR_BACKUP_S3_KEY=wayfindr-m04-backups
WAYFINDR_BACKUP_S3_SECRET=$backup_secret
WAYFINDR_BACKUP_S3_REGION=us-east-1
WAYFINDR_BACKUP_S3_BUCKET=wayfindr-m04-backups
WAYFINDR_BACKUP_S3_ENDPOINT=http://127.0.0.1:8334
WAYFINDR_BACKUP_S3_USE_PATH_STYLE=true
WAYFINDR_BACKUP_S3_ACL=private
ENV
    chown www-data:www-data "$HOST_APP/.env"
    chmod 0600 "$HOST_APP/.env"
}

host_postgres() {
    local password
    password=$(host_env_value DB_PASSWORD)
    [[ $password =~ ^[0-9a-f]{48}$ ]]
    if ! runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='wayfindr'" | grep -Fxq 1; then
        runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "CREATE ROLE wayfindr LOGIN PASSWORD '$password'" >/dev/null
    else
        runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "ALTER ROLE wayfindr PASSWORD '$password'" >/dev/null
    fi
    if ! runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_database WHERE datname='wayfindr'" | grep -Fxq 1; then
        runuser -u postgres -- createdb -O wayfindr wayfindr
    fi
}

host_s3_services() {
    local name secret port master volume filer key
    for name in attachments backups; do
        if [[ $name == attachments ]]; then
            secret=$(host_env_value WAYFINDR_ATTACHMENT_S3_SECRET)
            port=8333 master=9333 volume=8081 filer=8888 key=wayfindr-m04-attachments
        else
            secret=$(host_env_value WAYFINDR_BACKUP_S3_SECRET)
            port=8334 master=9334 volume=8082 filer=8889 key=wayfindr-m04-backups
        fi
        [[ $secret =~ ^[0-9a-f]{48}$ ]]
        install -d -m 0700 "/var/lib/wayfindr-m04-s3-$name"
        python3 - "/etc/wayfindr-m04-s3-$name.json" "$key" "$secret" <<'PY'
import json, os, sys
path, key, secret = sys.argv[1:]
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, 'w') as stream:
    json.dump({'identities':[{'name':'m04-host-php','credentials':[{'accessKey':key,'secretKey':secret}],
                             'actions':['Admin','Read','List','Tagging','Write']}]}, stream)
PY
        cat >"/etc/systemd/system/wayfindr-m04-s3-$name.service" <<UNIT
[Unit]
Description=Disposable Wayfindr M04 $name S3
After=network-online.target
Wants=network-online.target
[Service]
Type=simple
WorkingDirectory=/var/lib/wayfindr-m04-s3-$name
ExecStart=/usr/local/bin/weed server -dir=/var/lib/wayfindr-m04-s3-$name -ip=127.0.0.1 -ip.bind=127.0.0.1 -filer -s3 -s3.ip.bind=127.0.0.1 -s3.port=$port -s3.config=/etc/wayfindr-m04-s3-$name.json -master.port=$master -volume.port=$volume -filer.port=$filer -master.volumeSizeLimitMB=128 -volume.max=8 -master.telemetry=false
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
    done
    systemctl daemon-reload
    systemctl enable --now wayfindr-m04-s3-attachments wayfindr-m04-s3-backups
    for port in 8333 8334; do
        local ready=false
        for _ in {1..40}; do
            if bash -c "echo >/dev/tcp/127.0.0.1/$port" 2>/dev/null; then ready=true; break; fi
            sleep 1
        done
        [[ $ready == true ]]
    done
}

host_app_install() {
    [[ $(git -C /opt/wayfindr rev-parse HEAD) == "$HOST_COMMIT" ]]
    cd "$HOST_APP"
    install -d -o www-data -g www-data -m 0770 storage/app/erasure-ledger \
        storage/app/backups storage/framework/cache/data storage/framework/sessions \
        storage/framework/views storage/logs bootstrap/cache
    chown -R www-data:www-data storage bootstrap/cache
    COMPOSER_ALLOW_SUPERUSER=1 php8.4 /usr/bin/composer install --no-dev \
        --no-interaction --prefer-dist --optimize-autoloader --no-progress >/dev/null
    chmod -R a+rX vendor
    chown -R www-data:www-data storage bootstrap/cache
    # The tag and clean checkout were checked before generating this host
    # manifest, which deliberately replaces the tracked template file.
    WAYFINDR_PHP=php8.4 bash /opt/wayfindr/deploy/write-release-manifest.sh
    chmod 0644 /opt/wayfindr/release-manifest.json
    runuser -u www-data -- php8.4 artisan migrate --force --no-interaction >/dev/null
    runuser -u www-data -- php8.4 artisan config:cache >/dev/null
    runuser -u www-data -- php8.4 artisan view:cache >/dev/null
}

host_caddy() {
    # Noble's PHP-FPM socket is group www-data; Caddy must have that group to
    # serve Laravel through the real host socket.
    usermod -aG www-data caddy
    cat >/etc/caddy/Caddyfile <<'CADDY'
{
    auto_https disable_redirects
}
https://10.0.2.15:8443 {
    tls internal
    @reverb path /app/* /apps/*
    handle @reverb {
        reverse_proxy 127.0.0.1:8080
    }
    handle {
        root * /opt/wayfindr/apps/server/public
        php_fastcgi unix//run/php/php8.4-fpm.sock
        file_server
    }
}
CADDY
    chmod 0644 /etc/caddy/Caddyfile
    caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null
    systemctl restart php8.4-fpm caddy
    for _ in {1..30}; do
        [[ -s /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt ]] && break
        sleep 1
    done
    install -m 0644 /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt \
        /usr/local/share/ca-certificates/wayfindr-m04-lab.crt
    update-ca-certificates >/dev/null
}

host_workers() {
    local name command
    for name in queue backup-queue scheduler reverb; do
        case $name in
            queue) command='/usr/bin/php8.4 artisan queue:work redis --sleep=3 --tries=3 --timeout=90' ;;
            backup-queue) command='/usr/bin/php8.4 artisan queue:work backups --queue=backups --sleep=5 --tries=1 --timeout=3600' ;;
            scheduler) command='/bin/bash -c "while true; do /usr/bin/php8.4 artisan schedule:run --no-interaction; sleep 60; done"' ;;
            reverb) command='/usr/bin/php8.4 artisan reverb:start --host=127.0.0.1 --port=8080' ;;
        esac
        cat >"/etc/systemd/system/wayfindr-m04-$name.service" <<UNIT
[Unit]
Description=Disposable Wayfindr M04 host $name
After=network-online.target postgresql.service redis-server.service
Wants=network-online.target
[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=$HOST_APP
ExecStart=$command
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
    done
    systemctl daemon-reload
    systemctl enable --now wayfindr-m04-queue wayfindr-m04-backup-queue \
        wayfindr-m04-scheduler wayfindr-m04-reverb
}

host_health() {
    local curl_timeout=${1:-15}
    [[ $curl_timeout =~ ^([1-9]|1[0-5])$ ]] || return 1
    host_docker_absent || return 1
    for service in caddy php8.4-fpm postgresql redis-server wayfindr-m04-queue \
        wayfindr-m04-backup-queue wayfindr-m04-scheduler wayfindr-m04-reverb \
        wayfindr-m04-s3-attachments wayfindr-m04-s3-backups; do
        systemctl is-active --quiet "$service" || return 1
    done
    [[ $(curl --noproxy '*' -fsS --max-time "$curl_timeout" -o /dev/null -w '%{http_code} %{ssl_verify_result}' \
        "$HOST_ORIGIN/up") == '200 0' ]]
}

host_fixture_scripts() {
    install -d -m 0755 /tmp/wayfindr-m04-fixture
    local name
    for name in m01-fixture.php m01-verify.php m01-snapshot.php m01-erase.php m01-seed-restore-s3.php; do
        [[ -s /root/m01-amd64/$name ]]
        sed 's|/app/apps/server|/opt/wayfindr/apps/server|g' "/root/m01-amd64/$name" \
            >"/tmp/wayfindr-m04-fixture/$name"
        chmod 0644 "/tmp/wayfindr-m04-fixture/$name"
    done
    for name in ensure-s3.php verify-backup.php; do
        cp "$HOST_HARNESS/$name" "/tmp/wayfindr-m04-fixture/$name"
        chmod 0644 "/tmp/wayfindr-m04-fixture/$name"
    done
}

host_fixture() {
    local script=$1
    shift
    cd "$HOST_APP"
    runuser -u www-data -- php8.4 "/tmp/wayfindr-m04-fixture/$script" "$@"
}
