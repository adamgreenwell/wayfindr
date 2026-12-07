#!/usr/bin/env python3
"""Disposable M13 faults and bounded receipts around the published helper."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
import uuid

PROOF = Path('/var/tmp/wayfindr-m01-proof')
CADDY = Path('/etc/caddy/Caddyfile')
DOCKER = Path('/usr/bin/docker')
GATE = Path('/run/wayfindr-updater/m13-queue-gate')
REAL_DOCKER = Path('/usr/local/bin/wayfindr-m13-docker-original')
WRAPPER = Path('/root/m13-amd64/docker-queue-wrapper.py')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
SCENARIOS = {'stale': 'stale_services', 'origin': 'broken_origin',
             'realtime': 'broken_realtime'}
ERRORS = {'stale': 'runtime_verification_failed',
          'origin': 'origin_verification_failed',
          'realtime': 'runtime_verification_failed'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
IMAGE_ID = re.compile(r'sha256:[0-9a-f]{64}\Z')
arm_stage = 'inputs'
held_stage = 'inputs'
held_reason = 'unexpected'

HELD_REASON_CODES = frozenset({
    'status_call_error', 'status_shape_error', 'terminal_succeeded',
    'terminal_failed_safe', 'terminal_cancelled', 'terminal_rejected',
    'held_timeout', 'unexpected',
})
HELD_EXCEPTION_CLASSES = frozenset({
    'AssertionError', 'CalledProcessError', 'FileNotFoundError', 'JSONDecodeError',
    'KeyError', 'OSError', 'RuntimeError', 'TimeoutExpired', 'TypeError',
    'ValueError',
})


def held_queue_stage(gate=None):
    gate = GATE if gate is None else gate
    if (gate / 'm13-queue-stopped.json').is_file():
        return 'stopped'
    if (gate / 'm13-queue-stop-intent.json').is_file():
        return 'intent'
    if (gate / 'operation').is_file():
        return 'armed'
    return 'absent'


def failed_arm(error_type, error, traceback):
    print(f'M13_ARM_STAGE {arm_stage}', file=sys.stderr)
    sys.__excepthook__(error_type, error, traceback)


def failed_held(error_type, error, traceback):
    # The private traceback stays on the disposable guest. The source runner
    # exports only this fixed stage marker when a held assertion fails.
    print(f'M13_HELD_STAGE {held_stage}', file=sys.stderr)
    if held_stage == 'status_poll':
        reason = held_reason if held_reason in HELD_REASON_CODES else 'unexpected'
        exception_class = (error_type.__name__ if error_type.__name__ in
                           HELD_EXCEPTION_CLASSES else 'Other')
        print(f'M13_HELD_DIAG reason={reason} class={exception_class} '
              f'gate={held_queue_stage()}', file=sys.stderr)
    sys.__excepthook__(error_type, error, traceback)


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def read(name):
    return json.loads((PROOF / name).read_text())


def save(name, value):
    path = PROOF / name
    with path.open('x') as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write('\n')
    path.chmod(0o600)


def gate_file_bytes(name):
    assert name in {'operation', 'source-queue', 'target-image',
                    'original-sha256', 'm13-queue-stop-intent.json',
                    'm13-queue-stopped.json'}
    parent = GATE.parent.lstat()
    directory = GATE.lstat()
    assert (stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
            and not parent.st_mode & 0o022
            and stat.S_ISDIR(directory.st_mode)
            and directory.st_uid == os.geteuid()
            and stat.S_IMODE(directory.st_mode) == 0o700)
    directory_fd = os.open(GATE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory_fd)
        try:
            metadata = os.fstat(fd)
            assert (stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.geteuid()
                    and stat.S_IMODE(metadata.st_mode) == 0o600
                    and metadata.st_nlink == 1 and 0 < metadata.st_size <= 4096)
            raw = os.read(fd, 4097)
            assert len(raw) == metadata.st_size and raw.endswith(b'\n')
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(directory_fd)


def import_queue_gate_receipts(operation, queue):
    assert gate_file_bytes('operation') == (operation + '\n').encode()
    source = read('m13-source-roles.json')['roles']['queue']
    target = read('target-image.json')['local_image_id']
    assert HEX.fullmatch(queue) and HEX.fullmatch(source) and IMAGE_ID.fullmatch(target)
    assert gate_file_bytes('source-queue') == (source + '\n').encode()
    assert gate_file_bytes('target-image') == (target + '\n').encode()
    intent = json.loads(gate_file_bytes('m13-queue-stop-intent.json'))
    stopped = json.loads(gate_file_bytes('m13-queue-stopped.json'))
    assert type(intent) is dict and set(intent) == {
        'schema', 'container_id', 'target_image_verified', 'observed_at'}
    assert type(stopped) is dict and set(stopped) == {
        'schema', 'container_id', 'running', 'oom_killed', 'exit_code',
        'gate_synchronous', 'stopped_at'}
    assert type(intent['schema']) is int and intent['schema'] == 1
    assert type(stopped['schema']) is int and stopped['schema'] == 1
    assert intent['container_id'] == stopped['container_id'] == queue != source
    assert intent['target_image_verified'] is True
    assert stopped['running'] is False and stopped['oom_killed'] is False
    assert type(stopped['exit_code']) is int and stopped['exit_code'] == 0
    assert stopped['gate_synchronous'] is True
    assert re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',
                        intent['observed_at'])
    assert re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',
                        stopped['stopped_at'])
    save('m13-queue-stop-intent.json', intent)
    save('m13-queue-stopped.json', stopped)
    return intent, stopped


def command(*args, timeout=30):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL,
                                   stdin=subprocess.DEVNULL, timeout=timeout).strip()


def status(operation):
    value = json.loads(command('/usr/local/bin/wayfindr-updater', 'status',
                               '--operation', operation, '--json'))
    assert value['operation']['operation_id'] == operation
    return value


def inspect(cid):
    value = json.loads(command('docker', 'inspect', cid))
    assert len(value) == 1
    return value[0]


def source_roles():
    compose = ('docker', 'compose', '--env-file', '/opt/wayfindr/.env',
               '-f', '/opt/wayfindr/compose.yml')
    source_image = read('source-image.json')['local_image_id']
    result = {}
    for role in ROLES:
        cid = command(*compose, 'ps', '-q', role)
        record = inspect(cid)
        assert record['Id'] == cid and record['Image'] == source_image
        assert record['State']['Running'] is True
        result[role] = cid
    assert len(set(result.values())) == len(ROLES)
    return result


def target_roles(operation):
    ids = command('docker', 'ps', '-a', '-q', '--no-trunc',
                  '--filter', 'label=io.wayfindr.managed-operation=' + operation,
                  '--filter', 'label=com.docker.compose.oneoff=False')
    target_image = read('target-image.json')['local_image_id']
    result = {}
    for cid in ids.splitlines():
        record = inspect(cid)
        labels = record['Config']['Labels']
        role = labels.get('com.docker.compose.service')
        assert role in ROLES and role not in result
        assert labels.get('io.wayfindr.managed-operation') == operation
        assert record['Image'] == target_image and record['Id'] == cid
        state = record['State']
        assert state['OOMKilled'] is False
        result[role] = {'container_id': cid, 'running': state['Running'],
                        'health': state.get('Health', {}).get('Status', 'unconfigured')}
    assert set(result) == set(ROLES)
    return result


def curl(path, challenge=False):
    ip = (PROOF / 'guest-ip').read_text().strip()
    assert re.fullmatch(r'[0-9.]+', ip)
    args = ['curl', '--noproxy', '*', '--silent', '--show-error', '--max-time', '15',
            '--dump-header', '-', '--output', '/dev/null']
    if challenge:
        args.extend(['--header', 'X-Wayfindr-Update-Challenge: ' + secrets.token_hex(32),
                     '--header', 'Cache-Control: no-cache'])
    raw = command(*args, 'https://' + ip + ':8443' + path)
    assert len(raw) <= 4096
    blocks = [block for block in raw.replace('\r\n', '\n').split('\n\n') if block.strip()]
    headers = blocks[-1].splitlines()
    assert headers and re.fullmatch(r'HTTP/\S+ [0-9]{3}.*', headers[0])
    code = int(headers[0].split()[1])
    proof = [line.split(':', 1)[1].strip() for line in headers[1:]
             if line.lower().startswith('x-wayfindr-update-proof:')]
    return code, len(proof) == 1 and bool(HEX.fullmatch(proof[0]))


def caddy_config(kind):
    ip = (PROOF / 'guest-ip').read_text().strip()
    assert re.fullmatch(r'[0-9.]+', ip)
    preface = ('{\n    auto_https disable_redirects\n}\n\n'
               f'https://{ip}:8443 {{\n    bind {ip}\n    tls internal\n')
    if kind == 'origin':
        routes = ('''    @signed {
        path /up
        header X-Wayfindr-Update-Challenge *
    }
    handle @signed {
        reverse_proxy 127.0.0.1:8000 {
            @held status 503
            handle_response @held {
                respond "cached-up" 200
            }
        }
    }
    handle {
        reverse_proxy 127.0.0.1:8000
    }
''')
    else:
        routes = ('''    handle /app/* {
        respond "realtime-unavailable" 503
    }
    handle {
        reverse_proxy 127.0.0.1:8000
    }
''')
    return (preface + routes + '}\n').encode()


def install_caddy(value):
    temporary = CADDY.with_name('Caddyfile.m13')
    assert not temporary.exists()
    temporary.write_bytes(value)
    temporary.chmod(0o644)
    os.replace(temporary, CADDY)
    subprocess.run(['caddy', 'validate', '--config', str(CADDY),
                    '--adapter', 'caddyfile'], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    subprocess.run(['systemctl', 'reload', 'caddy'], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)


def helper_pid():
    pid = command('systemctl', 'show', '--value', '--property', 'MainPID',
                  'wayfindr-updater.service')
    assert pid.isdecimal() and int(pid) > 1
    return pid


def helper_command(pid, *args):
    return command('nsenter', '--target', pid, '--mount', '--root', '--', *args)


def helper_docker_sha(pid=None):
    pid = helper_pid() if pid is None else pid
    result = helper_command(pid, 'sha256sum', str(DOCKER)).split()
    assert len(result) == 2 and HEX.fullmatch(result[0]) and result[1] == str(DOCKER)
    return result[0]


def helper_docker_version(pid, path):
    # Match the published helper's Docker process credentials and environment.
    return helper_command(
        pid, '/usr/bin/setpriv', '--reuid=0', '--regid=1000', '--clear-groups',
        '--bounding-set=-all', '--inh-caps=-all', '--ambient-caps=-all',
        '--no-new-privs', '/usr/bin/env', '-i',
        'PATH=/usr/sbin:/usr/bin:/sbin:/bin', 'LANG=C.UTF-8', 'HOME=/nonexistent',
        'DOCKER_CONFIG=/etc/wayfindr-updater/docker',
        str(path), '--host', 'unix:///var/run/docker.sock', '--config',
        '/etc/wayfindr-updater/docker', '--version')


def verify_helper_queue_gate(wrapper_sha):
    pid = helper_pid()
    assert helper_docker_sha(pid) == wrapper_sha
    assert helper_command(pid, 'stat', '-c', '%u:%g:%a', str(DOCKER)) == '0:0:500'
    expected_version = helper_docker_version(pid, REAL_DOCKER)
    assert expected_version.startswith('Docker version ')
    assert helper_docker_version(pid, DOCKER) == expected_version
    assert helper_pid() == pid


def arm_queue_gate(operation, source_queue):
    global arm_stage
    arm_stage = 'queue_gate_inputs'
    runtime = GATE.parent.lstat()
    wrapper = WRAPPER.lstat()
    assert (stat.S_ISDIR(runtime.st_mode) and runtime.st_uid == 0
            and not runtime.st_mode & 0o022 and stat.S_ISREG(wrapper.st_mode)
            and wrapper.st_uid == wrapper.st_gid == 0
            and stat.S_IMODE(wrapper.st_mode) == 0o500)
    assert DOCKER.is_file() and not DOCKER.is_symlink()
    assert not GATE.exists() and not REAL_DOCKER.exists()
    assert subprocess.run(['mountpoint', '-q', str(DOCKER)], check=False,
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode != 0
    original_sha = hashlib.sha256(DOCKER.read_bytes()).hexdigest()
    GATE.mkdir(mode=0o700)
    GATE.chmod(0o700)
    shutil.copyfile(DOCKER, REAL_DOCKER)
    REAL_DOCKER.chmod(0o500)
    original = REAL_DOCKER.lstat()
    assert (stat.S_ISREG(original.st_mode) and original.st_uid == 0
            and original.st_mode & stat.S_IXUSR
            and not original.st_mode & 0o077)
    assert hashlib.sha256(REAL_DOCKER.read_bytes()).hexdigest() == original_sha
    for name, value in (('operation', operation), ('source-queue', source_queue),
                        ('target-image', read('target-image.json')['local_image_id'])):
        path = GATE / name
        path.write_text(value + '\n')
        path.chmod(0o600)
    arm_stage = 'queue_gate_mount'
    command('mount', '--bind', str(WRAPPER), str(DOCKER))
    assert subprocess.run(['mountpoint', '-q', str(DOCKER)], check=False,
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0
    wrapper_sha = hashlib.sha256(WRAPPER.read_bytes()).hexdigest()
    if helper_docker_sha() != wrapper_sha:
        command('systemctl', 'restart', 'wayfindr-updater.service', timeout=60)
        command('systemctl', 'is-active', '--quiet', 'wayfindr-updater.service')
    arm_stage = 'helper_preflight'
    verify_helper_queue_gate(wrapper_sha)
    original_path = GATE / 'original-sha256'
    original_path.write_text(original_sha + '\n')
    original_path.chmod(0o600)


def restore_queue_gate():
    original_sha = gate_file_bytes('original-sha256').decode().strip()
    assert HEX.fullmatch(original_sha)
    command('umount', str(DOCKER))
    assert subprocess.run(['mountpoint', '-q', str(DOCKER)], check=False,
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode != 0
    assert hashlib.sha256(DOCKER.read_bytes()).hexdigest() == original_sha
    assert helper_docker_sha() == original_sha
    REAL_DOCKER.unlink()
    assert not REAL_DOCKER.exists()
    return original_sha


def arm(operation, kind):
    global arm_stage
    arm_stage = 'source_custody'
    plan = status(operation)['operation']
    assert (plan['phase'], plan['checkpoint'], plan['error']) == (
        'blocked', 'plan_reported', 'execution_not_available')
    assert plan['mutation_started'] is False and plan['plan_id'] is not None
    before = read('native-before.json')
    original = CADDY.read_bytes()
    assert hashlib.sha256(original).hexdigest() == before['host_proxy_caddyfile_sha256']
    assert read('source-wss.json')['configured_wss']['private_subscription_authenticated'] is True
    roles = source_roles()
    save('m13-source-roles.json', {'schema': 1, 'roles': roles,
                                   'source_image_id': read('source-image.json')['local_image_id']})
    if kind == 'stale':
        arm_queue_gate(operation, roles['queue'])
        scope = 'target_queue_only'
    else:
        arm_stage = 'route_fault'
        original_path = PROOF / 'm13-original-Caddyfile'
        with original_path.open('xb') as output:
            output.write(original)
        original_path.chmod(0o600)
        install_caddy(caddy_config(kind))
        assert curl('/up') == (200, False)
        if kind == 'origin':
            assert curl('/up', challenge=True) == (200, True)
        else:
            assert curl('/app/__m13_probe')[0] == 503
        scope = 'signed_held_up_only' if kind == 'origin' else 'realtime_route_only'
    arm_stage = 'receipt_write'
    save('m13-fault.json', {'schema': 1, 'scenario': SCENARIOS[kind],
                           'operation_id': operation, 'scope': scope,
                           'plan_id': plan['plan_id'], 'plan_revision': plan['revision'],
                           'source_up_status': 200, 'source_roles_running': True,
                           'source_wss_before_fault_verified': True,
                           'source_signed_proof_forwarded': kind == 'origin',
                           'realtime_route_status': 503 if kind == 'realtime' else None,
                           'armed_at': now()})


def held(operation, kind):
    global held_stage, held_reason
    held_stage = 'status_poll'
    held_reason = 'status_call_error'
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        value = status(operation)
        held_reason = 'status_shape_error'
        op = value['operation']
        if op['phase'] == 'recovery_required':
            break
        if op['phase'] in {'succeeded', 'failed_safe', 'cancelled', 'rejected'}:
            held_reason = 'terminal_' + op['phase']
            raise RuntimeError('unexpected_terminal_' + op['phase'])
        held_reason = 'status_call_error'
        time.sleep(0.5)
    else:
        held_reason = 'held_timeout'
        raise RuntimeError('held_operation_not_observed')
    held_stage = 'operation_state'
    assert op['checkpoint'] == 'apply_release_intent' and op['error'] == ERRORS[kind]
    assert op['mutation_started'] is True and value['active_operation'] == operation
    assert op['apply']['phase'] == 'recovery_required' and op['apply']['error'] == ERRORS[kind]
    held_stage = 'protection_custody'
    assert op['protection']['custody_verified'] is True
    assert op['protection']['hold_owned'] is True and op['apply']['hold_owned'] is True
    held_stage = 'migration_state'
    assert op['apply']['migration_verified'] is True
    assert HEX.fullmatch(op['protection']['archive_sha256'])
    assert HEX.fullmatch(op['apply']['migration_receipt_sha256'])
    assert op['apply']['configuration_committed'] is False
    held_stage = 'target_roles'
    roles = target_roles(operation)
    held_stage = 'fault_state'
    if kind == 'stale':
        intent, stopped = import_queue_gate_receipts(
            operation, roles['queue']['container_id'])
        assert intent['container_id'] == roles['queue']['container_id']
        assert intent['target_image_verified'] is True
        assert stopped['container_id'] == roles['queue']['container_id']
        assert stopped['gate_synchronous'] is True and stopped['oom_killed'] is False
        assert stopped['exit_code'] == 0
        assert roles['queue']['running'] is False
        assert all(roles[role]['running'] is True for role in ROLES if role != 'queue')
    else:
        assert all(role['running'] is True for role in roles.values())
    held_stage = 'route_refusal'
    assert curl('/up')[0] == 503
    if kind == 'origin':
        assert curl('/up', challenge=True) == (200, False)
    if kind == 'realtime':
        assert curl('/app/__m13_probe')[0] == 503
    held_stage = 'fixture'
    web = roles['web']['container_id']
    command('docker', 'cp', '/root/m01-amd64/m01-verify.php',
            web + ':/tmp/m01-verify.php')
    fixture = json.loads(command('docker', 'exec', '-w', '/app/apps/server', web,
                                 'php', '/tmp/m01-verify.php', 'after_fault'))
    assert fixture['stage'] == 'after_fault' and fixture['passed'] is True
    assert len(fixture['checks']) == 7 and all(fixture['checks'].values())
    save('m13-held-fixture.json', fixture)
    op_keys = ('operation_id', 'request_id', 'plan_id', 'phase', 'checkpoint',
               'mutation_started', 'source', 'target', 'error', 'revision')
    apply_keys = ('phase', 'index_digest', 'platform_manifest_digest',
                  'config_digest', 'manifest_sha256', 'history_sha256',
                  'migration_receipt_sha256', 'runtime_receipt_sha256',
                  'migration_started', 'migration_verified', 'services_verified',
                  'origin_verified', 'configuration_committed', 'hold_owned', 'error')
    protection_keys = ('phase', 'archive_sha256', 'manifest_sha256',
                       'custody_verified', 'hold_owned')
    bounded = {key: op[key] for key in op_keys}
    bounded['requested_tag'] = op['release_tag']
    bounded['apply'] = {key: op['apply'][key] for key in apply_keys}
    bounded['protection'] = {key: op['protection'][key] for key in protection_keys}
    held_stage = 'receipt_write'
    save('m13-held.json', {'schema': 1, 'scenario': SCENARIOS[kind],
                           'operation': bounded, 'target_roles': roles,
                           'helper_generation': value['generation'],
                           'source_roles': read('m13-source-roles.json')['roles'],
                           'normal_up_status': 503,
                           'signed_up_status': 200 if kind == 'origin' else None,
                           'signed_proof_absent': kind == 'origin',
                           'realtime_route_status': 503 if kind == 'realtime' else None,
                           'held_at': now()})


def repair(operation, kind):
    held = read('m13-held.json')
    assert held['operation']['operation_id'] == operation
    if kind == 'stale':
        gate_sha = restore_queue_gate()
        cid = held['target_roles']['queue']['container_id']
        command('docker', 'start', cid)
        assert inspect(cid)['State']['Running'] is True
        restored = True
    else:
        original = (PROOF / 'm13-original-Caddyfile').read_bytes()
        assert hashlib.sha256(original).hexdigest() == read('native-before.json')['host_proxy_caddyfile_sha256']
        install_caddy(original)
        assert hashlib.sha256(CADDY.read_bytes()).hexdigest() == hashlib.sha256(original).hexdigest()
        assert curl('/up')[0] == 503
        assert curl('/up', challenge=True) == (503, True)
        restored = True
    save('m13-repair.json', {'schema': 1, 'scenario': SCENARIOS[kind],
                             'operation_id': operation, 'same_target_queue_restarted':
                             restored if kind == 'stale' else None,
                             'gate_original_docker_sha256': gate_sha if kind == 'stale' else None,
                             'gate_original_binary_restored': kind == 'stale',
                             'original_caddy_configuration_restored':
                             restored if kind != 'stale' else None,
                             'repaired_at': now()})


def recovered(operation, kind):
    held_record = read('m13-held.json')
    held_op = held_record['operation']
    projected = read('source-projection.json')
    op = projected['operation']
    assert op['operation_id'] == operation == held_op['operation_id']
    assert op['phase'] == 'succeeded' and op['checkpoint'] == 'serving_verified'
    assert op['revision'] > held_op['revision']
    assert op['request_id'] == held_op['request_id'] and op['plan_id'] == held_op['plan_id']
    assert op['apply']['migration_receipt_sha256'] == held_op['apply']['migration_receipt_sha256']
    assert op['protection']['archive_sha256'] == held_op['protection']['archive_sha256']
    assert op['apply']['migration_verified'] is True
    assert op['apply']['services_verified'] is True and op['apply']['origin_verified'] is True
    assert op['apply']['configuration_committed'] is True
    assert op['apply']['hold_owned'] is False and op['protection']['hold_owned'] is False
    assert projected['active_operation'] is None
    current_roles = target_roles(operation)
    assert {role: item['container_id'] for role, item in current_roles.items()} == {
        role: item['container_id'] for role, item in held_record['target_roles'].items()}
    assert all(item['running'] is True for item in current_roles.values())
    before, after = read('native-before.json'), read('native-after.json')
    assert before['machine_id'] == after['machine_id']
    assert before['host_proxy_caddyfile_sha256'] == after['host_proxy_caddyfile_sha256']
    assert before['host_leaf_der_sha256'] == after['host_leaf_der_sha256']
    assert all(before['app_snapshot']['invariants'][key]['run_hmac'] ==
               after['app_snapshot']['invariants'][key]['run_hmac']
               for key in before['app_snapshot']['invariants'])
    assert read('support-loop-updated_source.json')['passed'] is True
    wss = read('updated-source-wss.json')
    assert wss['stage'] == 'updated_source'
    assert all(wss[key] is True for key in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))
    auth = read('m13-broadcast-auth.json')
    assert auth['schema'] == 1 and auth['stage'] == 'updated_source'
    assert auth['operation_id'] == operation
    assert auth['auth_status'] == 200 and auth['unauthenticated_status'] == 401
    assert all(auth[key] is True for key in
               ('browser_session_authenticated', 'private_conversation_authorized',
                'auth_response_format_verified', 'unauthenticated_request_refused'))
    save('m13-recovered.json', {'schema': 1, 'scenario': SCENARIOS[kind],
                                'operation_id': operation, 'phase': op['phase'],
                                'checkpoint': op['checkpoint'], 'revision': op['revision'],
                                'same_operation': True, 'same_target_role_ids': True,
                                'migration_receipt_unchanged': True,
                                'archive_custody_unchanged': True,
                                'holds_released': True, 'all_nine_invariants_verified': True,
                                'source_proxy_and_tls_restored': True,
                                'target_support_and_private_wss_verified': True,
                                'user_session_broadcast_authorization_verified': True,
                                'recovered_at': now()})


if __name__ == '__main__':
    if len(sys.argv) > 1:
        if sys.argv[1] == 'arm':
            sys.excepthook = failed_arm
        elif sys.argv[1] == 'held':
            sys.excepthook = failed_held
    assert os.geteuid() == 0 and len(sys.argv) == 4
    action, operation, kind = sys.argv[1:]
    assert action in {'arm', 'held', 'repair', 'recovered'}
    assert kind in SCENARIOS
    assert str(uuid.UUID(operation)) == operation
    assert Path('/root/m01-amd64/span').read_text().strip() == kind
    globals()[action](operation, kind)
    print(json.dumps({'action': action, 'scenario': SCENARIOS[kind], 'passed': True},
                     sort_keys=True))
