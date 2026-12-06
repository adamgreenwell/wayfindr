#!/usr/bin/env python3
"""Observe a published apply at restart intent and verify same-guest recovery.

The watcher freezes only the disposable guest's running helper process. It
never changes the published helper, its journal, or the protected archive.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import uuid


ROOT = Path('/var/lib/wayfindr-updater')
PROOF = Path('/var/tmp/wayfindr-m01-proof')
HEX = re.compile(r'[0-9a-f]{64}\Z')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
PROJECT = 'wayfindr-self-hosting'
DOCKER_TEMPLATE = ('{"id":{{json .Id}},"image":{{json .Image}},'
                   '"state":{{json .State}},'
                   '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
                   '"service":{{json (index .Config.Labels "com.docker.compose.service")}},'
                   '"oneoff":{{json (index .Config.Labels "com.docker.compose.oneoff")}}}')


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def read(path):
    return json.loads(path.read_text())


def save(name, value):
    path = PROOF / name
    with path.open('x') as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write('\n')
    path.chmod(0o600)


def journal(operation):
    value = read(ROOT / 'journal.json')
    return value, value['operations'][operation]


def status(operation):
    result = subprocess.run(['/usr/local/bin/wayfindr-updater', 'status',
                             '--operation', operation, '--json'],
                            check=True, capture_output=True, text=True, timeout=20)
    value = json.loads(result.stdout)
    assert value['operation']['operation_id'] == operation
    return value


def private_state(operation):
    directory = ROOT / 'apply' / operation
    state = read(directory / 'state.json')
    assert state['stage'] == 'restart_intent'
    assert state['creation_intents'] == [] and state['target_ids'] == {}
    assert (directory / 'migration.json').is_file()
    return state


def archive(operation, expected):
    path = ROOT / 'protection' / operation / 'archive.tar.gz'
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == expected
    return path.stat().st_size


def intent_counts(operation):
    events = operation['events']
    return {name: sum(event['code'] == name for event in events)
            for name in ('migration_intent', 'migrations_verified',
                         'target_restart_intent', 'serving_verified')}


def docker(*args):
    result = subprocess.run(['docker', *args], check=True, capture_output=True,
                            text=True, timeout=20)
    return result.stdout.strip()


def systemd_active(unit):
    result = subprocess.run(['systemctl', 'is-active', '--quiet', unit],
                            check=False, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=10)
    return result.returncode == 0


def inspect(container):
    value = json.loads(docker('inspect', '--format', DOCKER_TEMPLATE, container))
    assert value['id'] == container and HEX.fullmatch(container)
    return value


def ids(*filters):
    raw = docker('ps', '-a', '-q', '--no-trunc', *sum((['--filter', item] for item in filters), []))
    found = raw.splitlines() if raw else []
    assert len(found) == len(set(found)) and all(HEX.fullmatch(item) for item in found)
    return found


def settled_state(value):
    state = value['state']
    return (state['Status'] == 'exited' and state['Running'] is False
            and all(state[key] is False for key in ('Paused', 'Restarting', 'Dead', 'OOMKilled'))
            and state['Error'] == '' and state['ExitCode'] == 0)


def fence(operation, state):
    name = 'wayfindr-updater-fence-' + operation
    found = ids('name=^/' + name + '$')
    assert len(found) <= 1
    if not found:
        return {'status': 'absent'}
    value = inspect(found[0])
    assert value['project'] == PROJECT and value['service'] == 'web'
    assert str(value['oneoff']).lower() == 'true'
    assert value['image'] == state['artifacts']['local_image_id']
    return {'status': 'exited_ok' if settled_state(value) else 'unsettled',
            'id': value['id'], 'image': value['image']}


def docker_state(operation, state):
    source = state['source_context']
    assert set(source['containers']) == set(ROLES)
    roles = {}
    for role in ROLES:
        found = ids('label=com.docker.compose.project=' + PROJECT,
                    'label=com.docker.compose.service=' + role,
                    'label=com.docker.compose.oneoff=False')
        assert found == [source['containers'][role]]
        value = inspect(found[0])
        assert value['project'] == PROJECT and value['service'] == role
        assert str(value['oneoff']).lower() == 'false'
        assert value['image'] == source['image']
        current = value['state']
        assert current['Status'] == 'exited' and current['Running'] is False
        assert all(current[key] is False for key in ('Paused', 'Restarting', 'Dead', 'OOMKilled'))
        assert current['Error'] == ''
        roles[role] = {'id': value['id'], 'image': value['image'],
                       'status': current['Status'], 'running': current['Running']}
    oneoff = fence(operation, state)
    assert oneoff['status'] in {'absent', 'exited_ok'}
    return {'source_roles': roles, 'fence_oneoff': oneoff}


def proc_stat(pid):
    try:
        fields = Path(f'/proc/{pid}/stat').read_text().rsplit(') ', 1)[1].split()
    except FileNotFoundError:
        return None
    return {'state': fields[0], 'session': int(fields[3]),
            'exit_code': int(fields[49])}


def helper_children(pid):
    tasks = list(Path(f'/proc/{pid}/task').glob('*/children'))
    assert tasks
    return {int(child) for task in tasks for child in task.read_text().split()}


def active_session_members(sessions):
    for path in Path('/proc').iterdir():
        if path.name.isdecimal():
            value = proc_stat(int(path.name))
            if value is not None and value['session'] in sessions and value['state'] not in {'Z', 'X'}:
                return True
    return False


def wait_for_fence_seam(pid, operation, state):
    # SIGSTOP freezes every helper thread, but an already-launched Compose
    # client and its container keep running. A reboot must not kill either.
    sessions = set()
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        children = [proc_stat(child) for child in helper_children(pid)]
        sessions.update(value['session'] for value in children if value is not None)
        if any(value is not None and value['state'] in {'Z', 'X'}
               and value['exit_code'] != 0 for value in children):
            raise RuntimeError('helper_child_failed_before_reboot')
        oneoff = fence(operation, state)
        if (all(value is None or value['state'] in {'Z', 'X'} for value in children)
                and not active_session_members(sessions)
                and oneoff['status'] in {'absent', 'exited_ok'}):
            return
        time.sleep(0.2)
    raise RuntimeError('fence_seam_unsettled')


def watch(operation):
    pid = int(subprocess.check_output(['systemctl', 'show', '--property=MainPID',
                                       '--value', 'wayfindr-updater.service'], text=True).strip())
    assert pid > 1 and Path(f'/proc/{pid}').is_dir()
    initial_boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    machine = Path('/etc/machine-id').read_text().strip()
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        value, op = journal(operation)
        if op['checkpoint'] == 'target_restart_intent':
            os.kill(pid, signal.SIGSTOP)
            try:
                for _ in range(30):
                    if '\tT ' in Path(f'/proc/{pid}/status').read_text().split('State:', 1)[1].splitlines()[0]:
                        break
                    time.sleep(0.01)
                else:
                    raise RuntimeError('helper_not_stopped')
                value, op = journal(operation)
                state = private_state(operation)
                wait_for_fence_seam(pid, operation, state)
                value, op = journal(operation)
                state = private_state(operation)
                runtime = docker_state(operation, state)
                counts = intent_counts(op)
                assert value['active_operation'] == operation
                assert op['phase'] == 'restarting' and op['checkpoint'] == 'target_restart_intent'
                assert isinstance(op['plan_id'], str) and HEX.fullmatch(op['plan_id'])
                assert str(uuid.UUID(op['request_id'])) == op['request_id']
                assert op['mutation_started'] is True and op['apply']['migration_verified'] is True
                assert op['apply']['migration_started'] is True and op['apply']['hold_owned'] is True
                assert op['protection']['custody_verified'] is True and op['protection']['hold_owned'] is True
                assert counts['migration_intent'] == counts['migrations_verified'] == counts['target_restart_intent'] == 1
                assert counts['serving_verified'] == 0
                receipt = op['apply']['migration_receipt_sha256']
                assert isinstance(receipt, str) and HEX.fullmatch(receipt)
                assert receipt == state['migration_receipt_sha256']
                protected = op['protection']['archive_sha256']
                assert isinstance(protected, str) and HEX.fullmatch(protected)
                size = archive(operation, protected)
                assert size == op['protection']['archive_bytes'] > 0
                save('m11-before-reboot.json', {
                    'schema': 1, 'scenario': 'vm_reboot', 'operation_id': operation,
                    'plan_id': op['plan_id'], 'request_id': op['request_id'],
                    'phase': op['phase'], 'checkpoint': op['checkpoint'],
                    'revision': op['revision'], 'machine_id': machine,
                    'boot_id': initial_boot, 'helper_generation': value['generation'],
                    'migration_receipt_sha256': receipt, 'archive_sha256': protected,
                    'archive_bytes': size, 'migration_verified': True,
                    'maintenance_and_protection_holds_retained': True,
                    'no_target_creation_intents': True, 'migration_intent_count': 1,
                    'target_restart_intent_count': 1, **runtime,
                    'observed_at': now()})
                return
            except BaseException:
                os.kill(pid, signal.SIGCONT)
                raise
        if op['checkpoint'] in {'target_services_started', 'runtime_verified',
                                'configuration_commit_intent', 'configuration_committed',
                                'apply_release_intent', 'serving_verified'} or op['phase'] in {
                                    'failed_safe', 'recovery_required', 'succeeded', 'cancelled'}:
            raise RuntimeError('restart_intent_missed')
        time.sleep(0.01)
    raise RuntimeError('restart_intent_timeout')


def recover(operation):
    before = read(PROOF / 'm11-before-reboot.json')
    assert before['operation_id'] == operation
    machine = Path('/etc/machine-id').read_text().strip()
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert machine == before['machine_id'] and boot != before['boot_id']
    deadline = time.monotonic() + 90
    while True:
        try:
            first = status(operation)
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            if time.monotonic() >= deadline:
                raise RuntimeError('helper_restart_unavailable') from None
            time.sleep(2)
    time.sleep(3)
    second = status(operation)
    op = second['operation']
    assert first['generation'] == second['generation'] != before['helper_generation']
    assert first['revision'] == second['revision'] == before['revision'] + 1
    assert first['operation']['phase'] == op['phase'] == 'recovery_required'
    assert first['operation']['checkpoint'] == op['checkpoint'] == 'target_restart_intent'
    assert second['active_operation'] == operation
    assert op['mutation_started'] is True and op['apply']['migration_verified'] is True
    assert op['apply']['hold_owned'] is True and op['protection']['hold_owned'] is True
    assert op['apply']['migration_receipt_sha256'] == before['migration_receipt_sha256']
    assert op['protection']['archive_sha256'] == before['archive_sha256']
    state = private_state(operation)
    assert state['migration_receipt_sha256'] == before['migration_receipt_sha256']
    assert archive(operation, before['archive_sha256']) == before['archive_bytes']
    assert systemd_active('wayfindr-updater.service')
    assert systemd_active('docker.service')
    runtime = docker_state(operation, state)
    assert runtime['source_roles'] == before['source_roles']
    assert runtime['fence_oneoff'] == before['fence_oneoff']
    pre_recovery_observed_at = now()
    with (PROOF / 'logs/m11-recover-apply.log').open('x') as output:
        result = subprocess.run(['/usr/local/bin/wayfindr-updater', 'recover-apply',
                                 '--operation', operation], stdin=subprocess.DEVNULL,
                                stdout=output, stderr=subprocess.STDOUT,
                                timeout=90, check=False)
    assert result.returncode == 0
    save('m11-after-reboot.json', {
        'schema': 1, 'operation_id': operation, 'machine_id': machine,
        'boot_id_before': before['boot_id'], 'boot_id_after': boot,
        'phase_before_recovery': op['phase'], 'checkpoint_before_recovery': op['checkpoint'],
        'revision_before_recovery': op['revision'],
        'helper_generation_before': before['helper_generation'],
        'helper_generation_after': second['generation'],
        'migration_receipt_sha256': before['migration_receipt_sha256'],
        'archive_sha256': before['archive_sha256'],
        'automatic_resume_refused': True, 'explicit_recover_apply_requested': True,
        'maintenance_and_protection_holds_retained': True,
        'systemd_updater_active': True, 'systemd_docker_active': True,
        'pre_recovery_observed_at': pre_recovery_observed_at, **runtime,
        'observed_at': now()})


def final(operation):
    before = read(PROOF / 'm11-before-reboot.json')
    after = read(PROOF / 'm11-after-reboot.json')
    value = status(operation)
    op = value['operation']
    counts = intent_counts(op)
    assert op['phase'] == 'succeeded' and op['checkpoint'] == 'serving_verified'
    assert value['active_operation'] is None and value['generation'] == after['helper_generation_after']
    assert op['apply']['migration_receipt_sha256'] == before['migration_receipt_sha256']
    assert op['protection']['archive_sha256'] == before['archive_sha256']
    assert op['protection']['custody_verified'] and op['protection']['phase'] == 'retained'
    assert counts == {'migration_intent': 1, 'migrations_verified': 2,
                      'target_restart_intent': 2, 'serving_verified': 1}
    assert archive(operation, before['archive_sha256']) == before['archive_bytes']
    for name in ('native-before.json', 'native-after.json'):
        assert read(PROOF / name)['app_snapshot']['all_nine_verified'] is True
    assert read(PROOF / 'support-loop-updated_source.json')['passed'] is True
    assert read(PROOF / 'updated-source-wss.json')['peer_verification'] is True
    save('m11-final.json', {
        'schema': 1, 'operation_id': operation, 'phase': op['phase'],
        'checkpoint': op['checkpoint'], 'revision': op['revision'],
        'helper_generation': value['generation'],
        'migration_receipt_sha256': before['migration_receipt_sha256'],
        'archive_sha256': before['archive_sha256'],
        'migration_intent_count': counts['migration_intent'],
        'target_restart_intent_count': counts['target_restart_intent'],
        'target_roles_origin_support_wss_verified': True,
        'nine_invariants_verified': True, 'observed_at': now()})


if __name__ == '__main__':
    assert os.geteuid() == 0 and len(sys.argv) == 3
    action, operation_id = sys.argv[1:]
    assert action in {'watch', 'recover', 'final'}
    assert str(uuid.UUID(operation_id)) == operation_id
    globals()[action](operation_id)
    print(json.dumps({'action': action, 'passed': True}, sort_keys=True))
