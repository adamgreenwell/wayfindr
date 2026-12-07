#!/usr/bin/env python3
"""Capture bounded long-writer checkpoints from the real guest and helper."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
STATE = Path('/var/lib/wayfindr-updater')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')


def read(name):
    return json.loads((PROOF / name).read_text())


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=25).strip()


def status(operation):
    value = json.loads(command('/usr/local/bin/wayfindr-updater', 'status',
                               '--operation', operation, '--json'))
    assert value['operation']['operation_id'] == operation
    return value


def wait_for(operation, phase, checkpoint, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = status(operation)
        op = value['operation']
        if op['phase'] == phase and op['checkpoint'] == checkpoint:
            return value
        if op['phase'] in {'succeeded', 'failed_safe', 'cancelled', 'rejected'}:
            raise RuntimeError('unexpected_terminal_' + op['phase'])
        time.sleep(0.5)
    raise RuntimeError('checkpoint_not_observed')


def save(name, value):
    path = PROOF / name
    with path.open('x') as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write('\n')
    path.chmod(0o600)


def source_roles(stopped):
    ids = read('m08-source-roles-before.json')['roles']
    assert set(ids) == set(ROLES) and len(set(ids.values())) == len(ROLES)
    for role, cid in ids.items():
        record = json.loads(command('docker', 'inspect', cid))[0]
        state = record['State']
        assert record['Id'] == cid and state['Running'] is (not stopped)
        assert state['OOMKilled'] is False and state['ExitCode'] != 137
    return ids


def http_fence():
    ip = (PROOF / 'guest-ip').read_text().strip()
    statuses = {}
    for label, path, body in (('health', '/up', None), ('login', '/login', 'email=operator%40example.test')):
        args = ['curl', '--noproxy', '*', '--silent', '--show-error', '--max-time', '15',
                '--output', '/dev/null', '--write-out', '%{http_code}']
        if body is not None:
            args += ['--data', body]
        code = int(command(*args, f'https://{ip}:8443{path}'))
        assert code in {502, 503}, (label, code)
        statuses[label] = code
    return statuses


def archive_absent(operation):
    directory = STATE / 'protection' / operation
    assert not (directory / 'archive.tar.gz').exists()
    assert not (directory / 'receipt.json').exists()
    return True


def gate_marker(operation):
    with tempfile.TemporaryDirectory(dir=PROOF) as private:
        path = Path(private) / 'managed-upgrade.json'
        subprocess.run(['docker', 'cp',
                        'wayfindr-self-hosting-web-1:/app/apps/server/storage/framework/managed-upgrade.json',
                        str(path)], check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20)
        assert path.stat().st_size <= 1024
        marker = json.loads(path.read_text())
    assert set(marker) == {'schema', 'operation_id', 'created_at'}
    assert marker['schema'] == 1 and marker['operation_id'] == operation
    assert type(marker['created_at']) is int and marker['created_at'] > 0
    return True


def gate_released(operation):
    raw = command('docker', 'exec', '-w', '/app/apps/server',
                  'wayfindr-self-hosting-web-1', 'php', 'artisan',
                  'wayfindr:upgrade-window', operation, '--action=status', '--json')
    value = json.loads(raw)
    assert value['schema'] == 1 and value['held'] is False
    assert value['operation_id'] is None
    return True


def active_writer(branch):
    start = read(f'm08-writer-{branch}-start.json')
    held = read(f'm08-writer-{branch}-held.json')
    assert start['backend_pid'] == held['backend_pid']
    assert start['transaction_active'] and held['transaction_active']
    return {'backend_pid': held['backend_pid'], 'started_at': start['observed_at'],
            'still_active_at': held['observed_at'], 'sleep_seconds': start['sleep_seconds']}


def held(operation):
    # The traceback and source receipts stay in the private guest log. Only a
    # fixed label is exported by run_step after this observer has failed.
    stage = 'status_poll'
    try:
        value = wait_for(operation, 'recovery_required', 'drained', 165)
        stage = 'operation_state'
        op = value['operation']
        assert op['error'] == 'writer_unverified' and op['mutation_started'] is False
        stage = 'protection'
        assert op['protection']['hold_owned'] is True
        assert op['protection']['archive_sha256'] is None and op['protection']['custody_verified'] is False
        stage = 'apply'
        assert op['apply']['migration_started'] is False and op['apply']['migration_verified'] is False
        stage = 'active_operation'
        assert value['active_operation'] == operation
        stage = 'source_roles'
        source_roles(stopped=True)
        stage = 'gate_marker'
        gate_marker(operation)
        stage = 'archive_absent'
        archive_absent(operation)
        stage = 'backup_state'
        backup = json.loads(command('docker', 'inspect', 'wayfindr-updater-backup-' + operation))[0]
        assert backup['State']['Running'] is False and backup['State']['ExitCode'] == 79
        stage = 'writer_probe'
        subprocess.run([sys.executable, '/root/m08-amd64/writer.py', 'active', 'timeout'], check=True)
        stage = 'writer_active'
        writer = active_writer('timeout')
        stage = 'http_fence'
        http = http_fence()
        stage = 'receipt_write'
        save('m08-timeout-held.json', {
            'schema': 1, 'operation_id': operation, 'phase': op['phase'],
            'checkpoint': op['checkpoint'], 'error': op['error'],
            'revision': op['revision'], 'maintenance_owned': True,
            'mutation_started': False, 'archive_absent': True,
            'application_gate_marker_bound': True,
            'migration_started': False, 'backup_exit_code': 79,
            'source_roles_stopped_without_force_kill': True,
            'http_after_drain': http, 'writer': writer, 'observed_at': now()})
    except Exception as error:
        if stage == 'status_poll' and isinstance(error, RuntimeError):
            if str(error) == 'checkpoint_not_observed':
                stage = 'checkpoint_timeout'
            elif str(error) in {'unexpected_terminal_succeeded', 'unexpected_terminal_failed_safe',
                                'unexpected_terminal_cancelled', 'unexpected_terminal_rejected'}:
                stage = 'unexpected_terminal'
        print('M08_HELD_REASON ' + stage, file=sys.stderr)
        raise


def drained(operation):
    deadline = time.monotonic() + 50
    while time.monotonic() < deadline:
        value = status(operation)
        op = value['operation']
        if op['checkpoint'] == 'drained' and op['phase'] not in {'failed_safe', 'recovery_required'}:
            break
        if op['phase'] in {'succeeded', 'failed_safe', 'recovery_required', 'cancelled', 'rejected'}:
            raise RuntimeError('unexpected_second_branch_terminal')
        time.sleep(0.5)
    else:
        raise RuntimeError('second_drain_not_observed')
    assert op['mutation_started'] is False and value['active_operation'] == operation
    source_roles(stopped=True)
    gate_marker(operation)
    archive_absent(operation)
    subprocess.run([sys.executable, '/root/m08-amd64/writer.py', 'active', 'settled'], check=True)
    writer = active_writer('settled')
    http = http_fence()
    save('m08-settled-drained.json', {
        'schema': 1, 'operation_id': operation, 'phase': op['phase'],
        'checkpoint': op['checkpoint'], 'revision': op['revision'],
        'maintenance_owned': True, 'mutation_started': False,
        'application_gate_marker_bound': True,
        'archive_absent': True, 'source_roles_stopped_without_force_kill': True,
        'http_after_drain': http, 'writer': writer, 'observed_at': now()})


def recovered(operation):
    value = wait_for(operation, 'failed_safe', 'previous_serving_verified', 100)
    op = value['operation']
    assert op['error'] == 'writer_unverified' and op['mutation_started'] is False
    assert op['apply']['phase'] == 'fallback' and op['apply']['migration_started'] is False
    assert op['apply']['services_verified'] and op['apply']['origin_verified']
    assert op['apply']['hold_owned'] is False and value['active_operation'] is None
    assert op['revision'] > read('m08-timeout-held.json')['revision']
    source_roles(stopped=False)
    gate_released(operation)
    archive_absent(operation)
    before = read('native-before.json')
    after = read('native-after_fault.json')
    assert all(stage['app_snapshot']['all_nine_verified'] for stage in (before, after))
    for key, first in before['app_snapshot']['invariants'].items():
        assert first['run_hmac'] == after['app_snapshot']['invariants'][key]['run_hmac']
    assert before['host_leaf_der_sha256'] == after['host_leaf_der_sha256']
    support, wss = read('support-loop-refused_source.json'), read('refused-source-wss.json')
    assert support['passed'] is True and support['expected_version'] == 'v1.7.1'
    assert all(wss[key] is True for key in ('configured_wss', 'private_subscription_authenticated',
                                           'published_nonce_received', 'peer_verification'))
    save('m08-timeout-recovered.json', {
        'schema': 1, 'operation_id': operation, 'phase': op['phase'],
        'checkpoint': op['checkpoint'], 'error': op['error'],
        'revision': op['revision'], 'mutation_started': False,
        'archive_absent': True, 'same_five_source_roles_verified': True,
        'source_nine_invariants_verified': True, 'source_origin_support_wss_verified': True,
        'application_gate_released': True,
        'observed_at': now()})


def recovered_status(operation):
    value = wait_for(operation, 'failed_safe', 'previous_serving_verified', 100)
    assert value['operation']['error'] == 'writer_unverified'
    assert value['active_operation'] is None


def final(operation):
    # Only this fixed stage label may leave the guest after a failure. The
    # traceback and all source receipts remain in the private step log.
    stage = 'status'
    try:
        value = status(operation)
        op = value['operation']
        stage = 'operation_state'
        assert op['phase'] == 'succeeded' and op['checkpoint'] == 'serving_verified'
        assert op['mutation_started'] and value['active_operation'] is None
        stage = 'apply'
        assert op['apply']['migration_verified'] and op['apply']['services_verified']
        assert op['apply']['origin_verified'] and op['apply']['configuration_committed']
        stage = 'protection'
        assert op['protection']['custody_verified'] and op['protection']['phase'] == 'retained'
        stage = 'gate_release'
        gate_released(operation)
        stage = 'writer_order'
        writer = read('m08-writer-settled-commit.json')
        drained_receipt = read('m08-settled-drained.json')
        assert drained_receipt['writer']['started_at'] < drained_receipt['observed_at'] < writer['commit_observed_at']
        stage = 'archive_files'
        assert (STATE / 'protection' / operation / 'archive.tar.gz').is_file()
        assert (STATE / 'protection' / operation / 'receipt.json').is_file()
        stage = 'backup_state'
        backup = json.loads(command('docker', 'inspect', 'wayfindr-updater-backup-' + operation))[0]
        assert backup['State']['Running'] is False and backup['State']['ExitCode'] == 0
        stage = 'backup_order'
        assert (datetime.fromisoformat(backup['State']['FinishedAt'].replace('Z', '+00:00'))
                > datetime.fromisoformat(writer['commit_observed_at'].replace('Z', '+00:00')))
        stage = 'timeout_history'
        first = read('m08-timeout-held.json')
        recovery = read('m08-timeout-recovered.json')
        assert first['operation_id'] != operation and first['operation_id'] == recovery['operation_id']
        assert first['writer']['still_active_at'] < read('m08-writer-timeout-commit.json')['commit_observed_at']
        stage = 'writer_rows'
        assert read('m08-writers-both-committed.json')['committed_rows'] == 2
        stage = 'fixture'
        before, after = read('native-before.json'), read('native-after.json')
        assert before['app_snapshot']['all_nine_verified'] and after['app_snapshot']['all_nine_verified']
        for key, original in before['app_snapshot']['invariants'].items():
            assert original['run_hmac'] == after['app_snapshot']['invariants'][key]['run_hmac']
        stage = 'projection'
        projection = read('source-projection.json')
        assert projection['operation']['operation_id'] == operation
        stage = 'receipt_write'
        save('m08-long-jobs.json', {
            'schema': 1, 'scenario': 'long_jobs', 'source_release': 'v1.7.1',
            'target_release': 'v1.7.2', 'helper_version': value['helper_version'],
            'application_gate_released': True,
            'timeout': {'held': first, 'writer_commit': read('m08-writer-timeout-commit.json'),
                        'recovered': recovery},
            'settled': {'drained': drained_receipt, 'writer_commit': writer,
                        'operation_id': operation, 'phase': op['phase'],
                        'checkpoint': op['checkpoint'], 'backup_exit_code': 0,
                        'migration_verified': True, 'target_services_verified': True,
                        'target_origin_verified': True, 'all_nine_invariants_verified': True},
            'two_writer_rows_committed': True})
    except Exception:
        print('M08_FINAL_REASON ' + stage, file=sys.stderr)
        raise


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] in {'held', 'drained', 'recovered_status', 'recovered', 'final'}
    operation_id = sys.argv[2]
    assert str(uuid.UUID(operation_id)) == operation_id
    globals()[sys.argv[1]](operation_id)
    print(json.dumps({'stage': sys.argv[1], 'operation_id': operation_id,
                      'passed': True}, sort_keys=True))
