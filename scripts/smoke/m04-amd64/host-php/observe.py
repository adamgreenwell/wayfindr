#!/usr/bin/env python3
"""Guest-only host PHP observations. Raw state never leaves the private VM."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from pathlib import Path
import re
import socket
import ssl
import stat
import subprocess
import sys

APP = Path('/opt/wayfindr/apps/server')
PROOF = Path('/var/tmp/wayfindr-m04-proof')
FIXTURE = Path('/usr/local/share/wayfindr-m04-fixture')
ORIGIN = 'https://10.0.2.15:8443'
STAGES = {'before', 'after', 'post_erasure', 'restored', 'cold_boot'}
SERVICES = ('caddy', 'php8.4-fpm', 'postgresql', 'redis-server',
            'wayfindr-m04-queue', 'wayfindr-m04-backup-queue',
            'wayfindr-m04-scheduler', 'wayfindr-m04-reverb',
            'wayfindr-m04-s3-attachments', 'wayfindr-m04-s3-backups')
NAMES = {'conversations', 'local_attachments', 'remote_attachments',
         'encrypted_settings', 'application_key', 'erasure_tombstones',
         'installation_identity', 'tls_certificates', 'proxy_configuration'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
COLD_BOOT_PHASES = {'preflight', 'fixture_inputs', 'fixture_verify',
                    'fixture_snapshot', 'fixture_contract', 'host_binding',
                    'tls_handshake', 'signed_origin', 'receipt'}
COLD_BOOT_PHASE = 'preflight'


def mark_cold_boot_phase(stage: str, phase: str) -> None:
    """Track which part of the one existing read-only observation failed."""
    global COLD_BOOT_PHASE
    if stage == 'cold_boot':
        COLD_BOOT_PHASE = phase


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate_json_key')
        value[key] = item
    return value


def cold_boot_reason(error: Exception) -> str:
    """Return only a fixed phase or failed fixture check, never raw output."""
    phase = COLD_BOOT_PHASE if COLD_BOOT_PHASE in COLD_BOOT_PHASES else 'preflight'
    if phase == 'fixture_verify' and isinstance(error, subprocess.CalledProcessError):
        raw = error.stdout
        if type(raw) is bytes and len(raw) <= 8192:
            try:
                value = json.loads(raw, object_pairs_hook=unique_object)
                checks = value.get('checks') if type(value) is dict else None
                if (type(value) is dict and set(value) == {'stage', 'checks', 'passed'}
                        and value['stage'] == 'restored' and value['passed'] is False
                        and type(checks) is dict
                        and set(checks) == NAMES - {'tls_certificates', 'proxy_configuration'}
                        and all(type(item) is bool for item in checks.values())):
                    failed = [name for name, passed in checks.items() if not passed]
                    if len(failed) == 1:
                        return 'fixture_verify_' + failed[0]
                    if len(failed) > 1:
                        return 'fixture_verify_multiple'
            except (UnicodeError, ValueError, RecursionError):
                pass
    return phase + '_unavailable'


def call(*args: str, timeout: int = 30) -> bytes:
    return subprocess.run(args, input=b'', stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout,
                          check=True).stdout


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def keyed(key: bytes, value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hmac.new(key, raw, hashlib.sha256).hexdigest()


def env(key: str) -> str:
    matches = [line.split('=', 1)[1] for line in (APP / '.env').read_text().splitlines()
               if line.startswith(key + '=')]
    if len(matches) != 1:
        raise ValueError('env_shape_invalid')
    return matches[0]


def fixture(script: str, stage: str) -> dict:
    raw = call('runuser', '-u', 'www-data', '--', 'php8.4',
               str(FIXTURE / script), stage)
    result = json.loads(raw)
    if type(result) is not dict or result.get('stage') != stage:
        raise ValueError('fixture_stage_invalid')
    return result


def observe(stage: str) -> None:
    mark_cold_boot_phase(stage, 'preflight')
    if stage not in STAGES or env('APP_URL') != ORIGIN:
        raise ValueError('stage_or_origin_invalid')
    destination = PROOF / f'native-{stage}.json'
    if destination.exists():
        raise ValueError('stage_already_exists')
    mark_cold_boot_phase(stage, 'fixture_inputs')
    private = json.loads((APP / 'storage/app/m01-private.json').read_text())
    key = base64.b64decode(private['run_key_b64'], validate=True)
    if len(key) != 32:
        raise ValueError('run_key_invalid')
    fixture_stage = 'restored' if stage == 'cold_boot' else stage
    mark_cold_boot_phase(stage, 'fixture_verify')
    verified = fixture('m01-verify.php', fixture_stage)
    mark_cold_boot_phase(stage, 'fixture_snapshot')
    snapshot = fixture('m01-snapshot.php', fixture_stage)
    mark_cold_boot_phase(stage, 'fixture_contract')
    if verified.get('passed') is not True or set(verified.get('checks', {})) != NAMES - {'tls_certificates', 'proxy_configuration'}:
        raise ValueError('fixture_verification_failed')
    if not all(value is True for value in verified['checks'].values()) or set(snapshot.get('digests', {})) != set(verified['checks']):
        raise ValueError('fixture_digests_invalid')
    if not all(HEX.fullmatch(value) for value in snapshot['digests'].values()):
        raise ValueError('fixture_digest_shape_invalid')

    mark_cold_boot_phase(stage, 'host_binding')
    root = Path('/usr/local/share/ca-certificates/wayfindr-m04-lab.crt').read_bytes()
    caddy = Path('/etc/caddy/Caddyfile').read_bytes()
    caddy_text = caddy.decode('utf-8')
    php_socket = Path('/run/php/php8.4-fpm.sock')
    if not stat.S_ISSOCK(php_socket.stat().st_mode):
        raise ValueError('fpm_socket_missing')
    if Path('/opt/wayfindr/apps/server/public').resolve() != Path('/opt/wayfindr/apps/server/public'):
        raise ValueError('public_root_changed')
    for directive in ('https://10.0.2.15:8443',
                      'root * /opt/wayfindr/apps/server/public',
                      'php_fastcgi unix//run/php/php8.4-fpm.sock'):
        if directive not in caddy_text:
            raise ValueError('host_proxy_route_invalid')
    mark_cold_boot_phase(stage, 'tls_handshake')
    context = ssl.create_default_context()
    with socket.create_connection(('10.0.2.15', 8443), timeout=10) as connection:
        with context.wrap_socket(connection, server_hostname='10.0.2.15') as tls:
            leaf = tls.getpeercert(binary_form=True)
    if not leaf:
        raise ValueError('tls_leaf_missing')
    leaf_sha = sha(leaf)
    root_sha = sha(root)
    root_der_sha = sha(ssl.PEM_cert_to_DER_cert(root.decode('ascii')))
    mark_cold_boot_phase(stage, 'signed_origin')
    response = call('curl', '--noproxy', '*', '--fail', '--silent', '--show-error',
                    '--max-time', '15', '--output', '/dev/null', '--write-out',
                    '%{http_code} %{ssl_verify_result}', ORIGIN + '/up').decode()
    if response != '200 0':
        raise ValueError('signed_origin_unhealthy')

    invariants = {name: {'run_hmac': digest, 'count': snapshot['counts'][name],
                         'verified': True}
                  for name, digest in snapshot['digests'].items()}
    invariants['tls_certificates'] = {
        'run_hmac': keyed(key, [leaf_sha, root_sha, root_der_sha]),
        'count': 3, 'verified': True}
    invariants['proxy_configuration'] = {
        'run_hmac': keyed(key, [sha(caddy), str(php_socket),
                                '/opt/wayfindr/apps/server/public', env('APP_URL')]),
        'count': 4, 'verified': True}
    if set(invariants) != NAMES:
        raise ValueError('nine_invariants_missing')
    mark_cold_boot_phase(stage, 'receipt')
    result = {
        'stage': stage,
        'machine_id': Path('/etc/machine-id').read_text().strip(),
        'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'php_version': call('php8.4', '-r', 'echo PHP_VERSION;').decode(),
        'runtime_profile': 'host',
        'signed_https_status': 200,
        'tls_leaf_sha256': leaf_sha,
        'tls_root_sha256': root_sha,
        'host_caddyfile_sha256': sha(caddy),
        'fpm_socket_verified': True,
        'public_root_verified': True,
        'configured_origin_verified': True,
        'run_id': snapshot['run_id'],
        'invariants': invariants,
    }
    destination.write_text(json.dumps(result, sort_keys=True) + '\n')
    destination.chmod(0o600)


def host_snapshot(destination: Path) -> None:
    if destination.exists() or not destination.parent.is_dir():
        raise ValueError('snapshot_destination_invalid')
    config = [APP / '.env', Path('/etc/caddy/Caddyfile'),
              Path('/etc/php/8.4/fpm/pool.d/www.conf'),
              Path('/opt/wayfindr/release-manifest.json')]
    pids = {}
    for service in SERVICES:
        raw = call('systemctl', 'show', '--property=MainPID', '--value', service).decode().strip()
        if not raw.isdecimal():
            raise ValueError('service_pid_invalid')
        pids[service] = int(raw)
    migrations = call('runuser', '-u', 'postgres', '--', 'psql', '-d', 'wayfindr',
                      '-tAc', 'SELECT count(*) FROM migrations').decode().strip()
    if not migrations.isdecimal():
        raise ValueError('migration_count_invalid')
    result = {'config_sha256': {str(path): sha(path.read_bytes()) for path in config},
              'main_pids': pids, 'migration_count': int(migrations),
              'socket_inode': Path('/run/php/php8.4-fpm.sock').stat().st_ino}
    destination.write_text(json.dumps(result, sort_keys=True) + '\n')
    destination.chmod(0o600)


if __name__ == '__main__':
    try:
        if len(sys.argv) == 2 and sys.argv[1] in STAGES:
            observe(sys.argv[1])
        elif len(sys.argv) == 3 and sys.argv[1] == 'host-snapshot':
            host_snapshot(Path(sys.argv[2]))
        else:
            raise ValueError('usage')
        print(json.dumps({'verified': True, 'action': sys.argv[1]}))
    except Exception as error:
        if len(sys.argv) == 2 and sys.argv[1] == 'cold_boot':
            print('M04_HOST_OBSERVE_REASON ' + cold_boot_reason(error), file=sys.stderr)
        print(json.dumps({'verified': False, 'reason': str(error) if isinstance(error, ValueError)
                          else 'observation_unavailable'}), file=sys.stderr)
        raise SystemExit(1)
