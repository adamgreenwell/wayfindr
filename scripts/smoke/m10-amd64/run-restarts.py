#!/usr/bin/env python3
"""Exercise three real, separately owned helper interruptions on a disposable VM.

All raw journal, Docker and database observations remain inside the guest.
Only fixed, bounded fields from successfully checked observations are exported.
"""

import json
import hashlib
import ipaddress
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import traceback
from uuid import UUID

from authorization import MARKER, handoff as handoff_authorization
from diagnostics import (STAGES as EARLY_STAGES, marker as early_failure_marker,
                         nested_plan_markers)

PROOF = Path('/var/tmp/wayfindr-m01-proof')
OPERATOR = Path('/root/m01-amd64/m01-patch-operator.py')
OBSERVER = Path('/root/wayfindr-target-distribution/scripts/smoke/managed-update-vm.py')
UPDATER = '/usr/local/bin/wayfindr-updater'
ORIGIN = 'https://' + (PROOF / 'guest-ip').read_text().strip() + ':8443'
PRIVATE = Path('/root/m10-amd64/private')
RUNTIME = Path('/run/wayfindr-updater')
GATE = RUNTIME / 'm10-migration-gate'
DOCKER = Path('/usr/bin/docker')
REAL = Path('/usr/local/bin/wayfindr-m10-docker-original')
WRAPPER = Path('/root/m10-amd64/docker-migration-wrapper.sh')
COMPOSE = ('docker', 'compose', '--project-name', 'wayfindr-self-hosting',
           '--env-file', '/opt/wayfindr/.env', '-f', '/opt/wayfindr/compose.yml',
           '-f', '/opt/wayfindr/compose.updater.yml')
SOURCE_PROCESSES = {'web': 'frankenphp', 'queue': 'php', 'backup-queue': 'php',
                    'scheduler': 'php', 'reverb': 'php'}
UUID_PATTERN = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z')
HEX = re.compile(r'[0-9a-f]{64}\Z')
EARLY_STAGE = 'setup'
NESTED_PLAN_MARKERS = []


def early_stage(name):
    global EARLY_STAGE
    require(name in EARLY_STAGES, 'early_stage_invalid')
    EARLY_STAGE = name


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def command(args, *, timeout=120, check=True, cwd=None):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, timeout=timeout, cwd=cwd)
    if check:
        require(result.returncode == 0, 'command_failed_' + str(args[0]).split('/')[-1])
    return result


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(name, value):
    path = PROOF / name
    require(not path.exists(), 'receipt_exists')
    with path.open('x') as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write('\n')
    path.chmod(0o600)


def valid_uuid(value):
    return isinstance(value, str) and UUID_PATTERN.fullmatch(value) and str(UUID(value)) == value


def status(operation):
    value = json.loads(command([UPDATER, 'status', '--operation', operation, '--json'], timeout=20).stdout)
    require(value['operation']['operation_id'] == operation and valid_uuid(value['generation']), 'status_identity')
    return value


def wait_status(operation, predicate, *, seconds=240):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = status(operation)
        if predicate(value):
            return value
        time.sleep(0.1)
    raise RuntimeError('status_timeout')


def operator_dir(name):
    root = PROOF / 'operator'
    work = root / name
    work.mkdir(mode=0o700)
    files = ['password.txt', 'cookies.txt']
    if (root / MARKER).exists():
        files.append(MARKER)
    for file in files:
        shutil.copyfile(root / file, work / file)
        (work / file).chmod(0o600)
    return work


def operator(action, work, *, check=True):
    result = command(['python3', str(OPERATOR), action, '--base', ORIGIN, '--work', str(work)],
                     timeout=360, check=False)
    if check and result.returncode != 0:
        if action == 'plan' and EARLY_STAGE == 'pre_migration_plan':
            NESTED_PLAN_MARKERS[:] = nested_plan_markers(result.stdout, result.stderr)
        raise RuntimeError('command_failed_python3')
    if result.returncode == 0 and work != PROOF / 'operator':
        handoff_authorization(work, PROOF / 'operator')
    return result


def installation_id():
    value = Path('/opt/wayfindr/.updater-enrolled').read_text().strip()
    require(valid_uuid(value), 'installation_identity')
    return value


def interrupt(operation, checkpoint, name):
    receipt = PRIVATE / (name + '-intent.json')
    require(not receipt.exists(), 'interruption_receipt_exists')
    # The published observer writes durable intent before signalling the fixed
    # systemd service. Some systemctl versions return 1 after the signal; the
    # independently observed generation/journal determine success below.
    command(['python3', str(OBSERVER), 'interrupt-helper', '--installation-id', installation_id(),
             '--operation', operation, '--checkpoint', checkpoint, '--timeout', '90',
             '--output', str(receipt)], timeout=135, check=False)
    require(receipt.exists(), 'interruption_not_observed')
    intent = read(receipt)
    before = intent['before']['status']
    op = before['operation']
    require(intent['scope'] == 'helper_interruption_intent' and
            intent['observed_checkpoint'] == checkpoint and
            intent['operation_id'] == operation and op['operation_id'] == operation and
            op['checkpoint'] == checkpoint and before['active_operation'] == operation and
            before['generation'] == op['executor_generation'] and
            intent['before']['helper_version_source'] == 'authenticated_rpc',
            'interruption_binding')
    after = wait_status(operation, lambda value: value['generation'] != before['generation']
                        and value['operation']['revision'] > op['revision']
                        and value['operation']['phase'] in {'reconciliation_required', 'recovery_required'},
                        seconds=90)
    require(command(['systemctl', 'is-active', '--quiet', 'wayfindr-updater.service'], check=False).returncode == 0,
            'helper_not_active')
    current = after['operation']
    require(current['operation_id'] == op['operation_id'] and
            current['request_id'] == op['request_id'] and
            current['plan_id'] == op['plan_id'] and
            current['mutation_started'] == op['mutation_started'], 'journey_changed')
    return {'operation_id': operation, 'request_id': op['request_id'], 'plan_id': op['plan_id'],
            'checkpoint_before': op['checkpoint'], 'phase_before': op['phase'],
            'revision_before': op['revision'], 'generation_before': before['generation'],
            'checkpoint_after': current['checkpoint'], 'phase_after': current['phase'],
            'revision_after': current['revision'], 'generation_after': after['generation'],
            'mutation_started_at_interruption': op['mutation_started'],
            'archive_sha256': (op.get('protection') or {}).get('archive_sha256'),
            'custody_verified': (op.get('protection') or {}).get('custody_verified'),
            'protection_hold_owned': (op.get('protection') or {}).get('hold_owned'),
            'apply_hold_owned': (op.get('apply') or {}).get('hold_owned'),
            'migration_verified_at_interruption': (op.get('apply') or {}).get('migration_verified')}


def postgres():
    ids = command(['docker', 'ps', '-q', '--no-trunc',
                   '--filter', 'label=com.docker.compose.project=wayfindr-self-hosting',
                   '--filter', 'label=com.docker.compose.service=postgres']).stdout.splitlines()
    require(len(ids) == 1 and HEX.fullmatch(ids[0]), 'postgres_identity')
    return ids[0]


def sql(container, query):
    output = command(['docker', 'exec', container, 'sh', '-c',
                      'exec psql -X -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"',
                      'm10-sql', query], timeout=20).stdout.strip()
    return output


def target_image_id():
    image = read(PROOF / 'target-image.json')['local_image_id']
    require(isinstance(image, str) and re.fullmatch(r'sha256:[0-9a-f]{64}', image),
            'target_image_identity')
    return image


def database_peer_address(oneoff_id, postgres_id):
    """Resolve the one-off's address on the exact PostgreSQL Docker network."""
    def networks(container):
        raw = command(['docker', 'inspect', '--format',
                       '{{json .NetworkSettings.Networks}}', container], timeout=20).stdout
        value = json.loads(raw)
        require(isinstance(value, dict) and value, 'container_networks_unverified')
        return value

    oneoff_networks = networks(oneoff_id)
    postgres_networks = networks(postgres_id)
    shared = set(oneoff_networks) & set(postgres_networks)
    require(len(shared) == 1, 'database_network_unverified')
    network = shared.pop()
    try:
        oneoff_raw = oneoff_networks[network]['IPAddress']
        postgres_raw = postgres_networks[network]['IPAddress']
        require(isinstance(oneoff_raw, str) and isinstance(postgres_raw, str),
                'database_peer_unverified')
        oneoff_ip = ipaddress.ip_address(oneoff_raw)
        postgres_ip = ipaddress.ip_address(postgres_raw)
    except (KeyError, TypeError, ValueError):
        raise RuntimeError('database_peer_unverified') from None
    require(isinstance(oneoff_ip, ipaddress.IPv4Address)
            and isinstance(postgres_ip, ipaddress.IPv4Address)
            and oneoff_ip != postgres_ip,
            'database_peer_unverified')
    return str(oneoff_ip)


class RelationLock:
    def __init__(self, name):
        self.name = name
        self.container = postgres()
        self.started = False

    def acquire(self):
        require(not self.started, 'lock_already_started')
        command(['docker', 'exec', '--detach', '--env', 'PGAPPNAME=' + self.name,
                 self.container, 'sh', '-c',
                 'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"',
                 'm10-lock', 'BEGIN; LOCK TABLE public.migrations IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(300)'],
                timeout=20)
        self.started = True
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if self.holder_count() == 1:
                return
            time.sleep(0.1)
        raise RuntimeError('relation_lock_not_acquired')

    def holder_count(self):
        query = ("SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid=l.pid "
                 "WHERE a.application_name='" + self.name + "' AND l.relation='public.migrations'::regclass "
                 "AND l.mode='AccessExclusiveLock' AND l.granted")
        return int(sql(self.container, query))

    def blocked_waiter_count(self, oneoff):
        require(HEX.fullmatch(oneoff['id']), 'oneoff_identity')
        client = database_peer_address(oneoff['id'], self.container)
        query = ("SELECT count(*) FROM pg_stat_activity waiter "
                 "JOIN pg_stat_activity holder ON holder.pid=ANY(pg_blocking_pids(waiter.pid)) "
                 "WHERE holder.application_name='" + self.name + "' AND waiter.wait_event_type='Lock' "
                 "AND waiter.datname=current_database() AND waiter.client_addr='" + client + "'::inet")
        return int(sql(self.container, query))

    def release(self):
        if not self.started:
            return
        query = "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name='" + self.name + "'"
        answer = sql(self.container, query).splitlines()
        require(answer == ['t'], 'relation_lock_release')
        self.started = False


class DockerGate:
    """Hold only this operation's migration CLI before it creates a container."""

    def __init__(self, operation):
        self.name = 'wayfindr-updater-migration-' + operation
        self.operation = operation
        self.mounted = False
        self.original_sha = None

    def service_docker_sha(self):
        pid = command(['systemctl', 'show', '--value', '--property', 'MainPID',
                       'wayfindr-updater.service'], timeout=20).stdout.strip()
        require(pid.isdecimal() and int(pid) > 1, 'helper_pid_invalid')
        output = command(['nsenter', '--target', pid, '--mount', '--root', '--',
                          'sha256sum', str(DOCKER)], timeout=20).stdout.split()
        require(len(output) == 2 and HEX.fullmatch(output[0])
                and output[1] == str(DOCKER), 'helper_docker_visibility_unverified')
        return output[0]

    def arm(self):
        runtime = RUNTIME.lstat()
        wrapper = WRAPPER.lstat()
        require(not GATE.exists() and not REAL.exists() and DOCKER.is_file()
                and not DOCKER.is_symlink() and stat.S_ISDIR(runtime.st_mode)
                and runtime.st_uid == 0 and not runtime.st_mode & 0o022
                and stat.S_ISREG(wrapper.st_mode) and wrapper.st_uid == 0
                and not wrapper.st_mode & 0o022, 'docker_gate_preflight')
        require(command(['mountpoint', '-q', str(DOCKER)], check=False).returncode != 0,
                'docker_already_mounted')
        GATE.mkdir(mode=0o700)
        shutil.copyfile(DOCKER, REAL)
        REAL.chmod(0o500)
        self.original_sha = sha(DOCKER)
        require(sha(REAL) == self.original_sha, 'docker_copy_mismatch')
        (GATE / 'expected-name').write_text(self.name + '\n')
        command(['mount', '--bind', str(WRAPPER), str(DOCKER)])
        self.mounted = True
        require(command(['mountpoint', '-q', str(DOCKER)], check=False).returncode == 0,
                'docker_gate_not_mounted')
        wrapper_sha = sha(WRAPPER)
        if self.service_docker_sha() != wrapper_sha:
            command(['systemctl', 'restart', 'wayfindr-updater.service'], timeout=60)
            require(command(['systemctl', 'is-active', '--quiet',
                             'wayfindr-updater.service'], check=False).returncode == 0,
                    'helper_gate_restart_failed')
        require(self.service_docker_sha() == wrapper_sha,
                'helper_docker_gate_not_visible')

    def held(self):
        deadline = time.monotonic() + 240
        while not (GATE / 'observed').is_file() and time.monotonic() < deadline:
            time.sleep(0.1)
        require((GATE / 'observed').is_file()
                and (GATE / 'observed').read_text().strip() == self.name
                and not (GATE / 'release').exists()
                and oneoff('migration', self.operation) is None,
                'migration_call_not_held')

    def release(self):
        require(self.mounted and (GATE / 'observed').read_text().strip() == self.name,
                'docker_gate_not_held')
        (GATE / 'release').write_text('release\n')
        deadline = time.monotonic() + 30
        while not (GATE / 'released').is_file() and time.monotonic() < deadline:
            time.sleep(0.1)
        require((GATE / 'released').is_file()
                and (GATE / 'released').read_text().strip() == self.name,
                'migration_call_not_released')

    def restore_binary(self):
        if self.original_sha is None:
            return
        if self.mounted:
            command(['umount', str(DOCKER)])
            self.mounted = False
        require(command(['mountpoint', '-q', str(DOCKER)], check=False).returncode != 0
                and sha(DOCKER) == self.original_sha, 'original_docker_not_restored')

    def verify_helper_original(self):
        require(self.original_sha is not None and not self.mounted
                and self.service_docker_sha() == self.original_sha,
                'helper_original_docker_not_restored')
        REAL.unlink()
        require(not REAL.exists(), 'docker_copy_not_removed')


def complete_migration_receipt(operation, name):
    path = PRIVATE / name
    require(not path.exists(), 'migration_receipt_already_exists')
    source = ('wayfindr-updater-migration-' + operation
              + ':/app/apps/server/storage/app/managed-updates/' + operation + '/migration.json')
    command(['docker', 'cp', source, str(path)], timeout=30)
    require(0 < path.stat().st_size <= 100_000, 'migration_receipt_size')
    value = read(path)
    require(value['schema'] == 1 and value['operation_id'] == operation
            and value['phase'] == 'complete' and value['pending_migrations'] == 0
            and value['target']['version'] == '1.7.2'
            and value['guards_clear'] is True and value['database_verified'] is True
            and value['redis_verified'] is True and value['hold_owned'] is True,
            'migration_receipt_invalid')
    return sha(path)


def migration_intent_revision(operation):
    cursor = 0
    events = []
    for _ in range(10):
        value = json.loads(command([UPDATER, 'logs', '--operation', operation,
                                    '--cursor', str(cursor), '--limit', '100', '--json'],
                                   timeout=30).stdout)
        require(value['operation_id'] == operation, 'journal_operation_mismatch')
        events.extend(value['events'])
        if not value['has_more']:
            break
        require(value['next_cursor'] > cursor, 'journal_cursor_stalled')
        cursor = value['next_cursor']
    else:
        raise RuntimeError('journal_events_truncated')
    matching = [event for event in events if event['code'] == 'migration_intent']
    require(len(matching) == 1, 'migration_intent_count')
    return matching[0]['revision']


def oneoff(name, operation):
    full = 'wayfindr-updater-' + name + '-' + operation
    result = command(['docker', 'inspect', '--format', '{{json .}}', full], check=False)
    if result.returncode:
        return None
    value = json.loads(result.stdout)
    labels = value['Config']['Labels']
    require(value['Name'] == '/' + full
            and labels['com.docker.compose.oneoff'].lower() == 'true'
            and labels['com.docker.compose.project'] == 'wayfindr-self-hosting'
            and labels['com.docker.compose.service'] == 'web', 'oneoff_identity')
    require(HEX.fullmatch(value['Id']) and re.fullmatch(r'sha256:[0-9a-f]{64}', value['Image']),
            'oneoff_digest')
    return {'name': full, 'id': value['Id'], 'image_id': value['Image'],
            'running': value['State']['Running'], 'exit_code': value['State']['ExitCode'],
            'restart_count': value['RestartCount']}


def target_oneoff_blocked(oneoff_record, target_image, lock):
    return bool(oneoff_record and oneoff_record['running']
                and oneoff_record['image_id'] == target_image
                and lock.blocked_waiter_count(oneoff_record) >= 1)


def archive_preserved(operation, expected):
    path = Path('/var/lib/wayfindr-updater/protection') / operation / 'archive.tar.gz'
    require(path.is_file() and path.stat().st_size > 1000, 'archive_missing')
    with path.open('rb') as source:
        require(hashlib.file_digest(source, 'sha256').hexdigest() == expected, 'archive_digest_changed')


def wait_oneoff(name, operation, *, running):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        value = oneoff(name, operation)
        if value is not None and value['running'] == running:
            return value
        time.sleep(0.2)
    raise RuntimeError('oneoff_not_settled')


def safe_source():
    web = 'wayfindr-self-hosting-web-1'
    verified = json.loads(command(['docker', 'exec', '-w', '/app/apps/server', web,
                                   'php', '/tmp/m01-verify.php', 'before'], timeout=60).stdout)
    require(verified['passed'] is True and len(verified['checks']) == 7
            and all(verified['checks'].values()), 'source_data_unverified')


def source_role_ids(image, expected_oneoffs=None, call=command, read_comm=None):
    """Require five running source roles and only the bound stopped web one-offs."""
    if read_comm is None:
        read_comm = lambda pid: Path(f'/proc/{pid}/comm').read_text().strip()
    expected_oneoffs = {} if expected_oneoffs is None else expected_oneoffs
    require(isinstance(expected_oneoffs, dict) and len(expected_oneoffs) <= 2
            and all(HEX.fullmatch(cid) and re.fullmatch(r'sha256:[0-9a-f]{64}', digest)
                    for cid, digest in expected_oneoffs.items()), 'oneoff_unverified')
    roles = {}
    observed = set()
    for role, process in SOURCE_PROCESSES.items():
        raw = call([*COMPOSE, 'ps', '--all', '--quiet', '--no-trunc', role], timeout=20).stdout
        ids = raw.splitlines()
        require(1 <= len(ids) <= 8 and len(set(ids)) == len(ids)
                and all(HEX.fullmatch(cid) for cid in ids), 'source_roles_unverified')
        regular, oneoffs = [], []
        for cid in ids:
            value = json.loads(call(['docker', 'inspect', '--format', '{{json .}}', cid],
                                    timeout=20).stdout)
            labels, state = value['Config']['Labels'], value['State']
            require(value['Id'] == cid and labels['com.docker.compose.project'] == 'wayfindr-self-hosting'
                    and labels['com.docker.compose.service'] == role,
                    'source_roles_unverified')
            if labels['com.docker.compose.oneoff'].lower() == 'true':
                require(role == 'web' and cid in expected_oneoffs
                        and value['Image'] == expected_oneoffs[cid]
                        and state['Running'] is False and state['Status'] == 'exited'
                        and state['ExitCode'] == 0 and value['RestartCount'] == 0
                        and all(state[key] is False for key in
                                ('Paused', 'Restarting', 'Dead', 'OOMKilled'))
                        and state['Error'] == '', 'other_oneoff_present')
                oneoffs.append(cid)
            else:
                require(labels['com.docker.compose.oneoff'].lower() == 'false'
                        and value['Image'] == image and state['Running'] is True
                        and state['Status'] == 'running' and state['Pid'] > 1
                        and all(state[key] is False for key in
                                ('Paused', 'Restarting', 'Dead', 'OOMKilled'))
                        and state['Error'] == '' and read_comm(state['Pid']) == process,
                        'source_roles_unverified')
                regular.append(cid)
        require(len(regular) == 1 and regular[0] not in observed,
                'source_roles_unverified')
        observed.add(regular[0])
        roles[role] = regular[0]
        require(set(oneoffs) == (set(expected_oneoffs) if role == 'web' else set()),
                'other_oneoff_present')
    require(len(observed) == 5 and not set(expected_oneoffs) & observed,
            'source_roles_unverified')
    return roles


def cleanup_early_oneoff(proof=PROOF, call=command, role_probe=source_role_ids,
                         oneoff_probe=oneoff, get_status=status, verify_source=safe_source,
                         verify_archive=archive_preserved):
    """Remove only the two bound exited one-offs before a new Plan."""
    preparation_path = proof / 'm10-preparation.json'
    early_path = proof / 'm10-pre-migration.json'
    output = proof / 'm10-oneoff-cleanup.json'
    require(all(path.is_file() and not path.is_symlink() for path in
                (preparation_path, early_path, proof / 'source-image.json', proof / 'target-image.json'))
            and not output.exists() and not output.is_symlink(), 'proof_unavailable')
    preparation, early = read(preparation_path), read(early_path)
    source, target = read(proof / 'source-image.json'), read(proof / 'target-image.json')
    operation = early['operation_id']
    expected = early['oneoff']
    require(preparation['schema'] == early['schema'] == 1
            and preparation['phase_terminal'] == 'blocked'
            and early['phase_terminal'] == 'failed_safe'
            and early['checkpoint_terminal'] == 'previous_serving_verified'
            and early['oneoff_identity_preserved'] is True
            and early['archive_preserved'] is True
            and early['custody_verified'] is True
            and early['protection_hold_owned'] is True
            and early['source_data_verified'] is early['source_support_verified'] is True
            and isinstance(early['archive_sha256'], str)
            and HEX.fullmatch(early['archive_sha256'])
            and valid_uuid(operation) and expected['name'] ==
                'wayfindr-updater-apply-assess-' + operation
            and HEX.fullmatch(expected['id']) and expected['image_id'] == target['local_image_id']
            and expected['running'] is False and expected['exit_code'] == 0
            and expected['restart_count'] == 0
            and re.fullmatch(r'sha256:[0-9a-f]{64}', source['local_image_id']),
            'proof_unavailable')
    custody = (sha(preparation_path), sha(early_path))
    before_status = get_status(operation)
    require(before_status['operation']['phase'] == 'failed_safe'
            and before_status['operation']['checkpoint'] == 'previous_serving_verified'
            and before_status['active_operation'] is None, 'operation_changed')
    try:
        require(oneoff_probe('apply-assess', operation) == expected,
                'oneoff_unverified')
        backup = oneoff_probe('backup', operation)
        require(backup is not None and backup['name'] == 'wayfindr-updater-backup-' + operation
                and HEX.fullmatch(backup['id'])
                and backup['image_id'] == source['local_image_id']
                and backup['running'] is False
                and type(backup['exit_code']) is int and backup['exit_code'] == 0
                and type(backup['restart_count']) is int and backup['restart_count'] == 0
                and backup['id'] != expected['id'],
                'backup_oneoff_unverified')
        try:
            verify_archive(operation, early['archive_sha256'])
        except Exception as failure:
            raise RuntimeError('archive_custody_unverified') from failure
        before_roles = role_probe(source['local_image_id'],
                                  {expected['id']: expected['image_id'],
                                   backup['id']: backup['image_id']}, call)
        require(call(['docker', 'inspect', '--format', '{{.State.Status}}', expected['id']],
                     timeout=20).stdout.strip() == 'exited', 'oneoff_unverified')
        require(call(['docker', 'inspect', '--format', '{{.State.Status}}', backup['id']],
                     timeout=20).stdout.strip() == 'exited', 'backup_oneoff_unverified')
        require(oneoff_probe('apply-assess', operation) == expected,
                'oneoff_unverified')
        require(oneoff_probe('backup', operation) == backup, 'backup_oneoff_unverified')
    except (KeyError, TypeError, ValueError) as failure:
        raise RuntimeError('oneoff_unverified') from failure
    try:
        call(['docker', 'rm', expected['id']], timeout=20)
    except Exception as failure:
        raise RuntimeError('remove_unverified') from failure
    require(oneoff_probe('apply-assess', operation) is None, 'remove_unverified')
    require(oneoff_probe('backup', operation) == backup, 'backup_oneoff_unverified')
    interim_roles = role_probe(source['local_image_id'],
                               {backup['id']: backup['image_id']}, call)
    require(before_roles == interim_roles, 'source_roles_unverified')
    # The protective archive belongs to the helper, not the Compose one-off.
    # Prove it survives the first removal before retiring the bound backup.
    try:
        verify_archive(operation, early['archive_sha256'])
    except Exception as failure:
        raise RuntimeError('archive_custody_unverified') from failure
    interim_status = get_status(operation)
    require(interim_status['operation'] == before_status['operation']
            and interim_status['active_operation'] is None, 'operation_changed')
    require(call(['docker', 'inspect', '--format', '{{.State.Status}}', backup['id']],
                 timeout=20).stdout.strip() == 'exited', 'backup_oneoff_unverified')
    require(oneoff_probe('backup', operation) == backup, 'backup_oneoff_unverified')
    try:
        call(['docker', 'rm', backup['id']], timeout=20)
    except Exception as failure:
        raise RuntimeError('remove_unverified') from failure
    require(oneoff_probe('backup', operation) is None, 'remove_unverified')
    after_roles = role_probe(source['local_image_id'], {}, call)
    require(before_roles == after_roles, 'source_roles_unverified')
    try:
        verify_archive(operation, early['archive_sha256'])
    except Exception as failure:
        raise RuntimeError('archive_custody_unverified') from failure
    try:
        verify_source()
    except Exception as failure:
        raise RuntimeError('source_data_unverified') from failure
    after_status = get_status(operation)
    require(after_status['operation'] == before_status['operation']
            and after_status['active_operation'] is None, 'operation_changed')
    require((sha(preparation_path), sha(early_path)) == custody, 'early_receipt_changed')
    receipt = {'schema': 1, 'operation_id': operation,
               'oneoff_id': expected['id'], 'oneoff_image_id': expected['image_id'],
               'backup_oneoff_name': backup['name'], 'backup_oneoff_id': backup['id'],
               'backup_oneoff_image_id': backup['image_id'],
               'backup_oneoff_running': backup['running'],
               'backup_oneoff_exit_code': backup['exit_code'],
               'backup_oneoff_restart_count': backup['restart_count'],
               'archive_sha256': early['archive_sha256'],
               'early_receipt_sha256': custody[1], 'source_role_ids': before_roles,
               'exact_exited_oneoff_removed': True, 'five_source_roles_preserved': True,
               'exact_exited_backup_oneoff_removed': True, 'archive_custody_preserved': True,
               'no_unrecognized_source_role_oneoffs': True, 'operation_unchanged': True,
               'early_receipts_unchanged': True}
    with output.open('x') as destination:
        json.dump(receipt, destination, sort_keys=True, indent=2)
        destination.write('\n')
    output.chmod(0o600)
    return receipt


def early():
    early_stage('preparation_plan')
    PRIVATE.mkdir(mode=0o700, exist_ok=False)
    prep = operator_dir('preparation')
    process = subprocess.Popen(['python3', str(OPERATOR), 'plan', '--base', ORIGIN,
                                '--work', str(prep)], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    deadline = time.monotonic() + 30
    while not (prep / 'operation-id.txt').exists() and time.monotonic() < deadline:
        require(process.poll() is None, 'preparation_plan_failed')
        time.sleep(0.05)
    require((prep / 'operation-id.txt').exists(), 'preparation_operation_missing')
    prep_id = (prep / 'operation-id.txt').read_text()
    require(valid_uuid(prep_id), 'preparation_operation_invalid')
    early_stage('preparation_interrupt')
    preparation = interrupt(prep_id, 'prepare_started', 'preparation')
    early_stage('preparation_reconcile')
    process.wait(timeout=30)
    handoff_authorization(prep, PROOF / 'operator')
    require(preparation['phase_after'] == 'reconciliation_required' and
            preparation['mutation_started_at_interruption'] is False and
            preparation['plan_id'] is None, 'preparation_restart_unverified')
    command(['systemctl', 'stop', 'wayfindr-updater.service'])
    reconciled = json.loads(command([UPDATER, 'reconcile', '--operation', prep_id]).stdout)
    command(['systemctl', 'start', 'wayfindr-updater.service'])
    terminal = wait_status(prep_id, lambda value: value['operation']['phase'] == 'blocked')
    require(reconciled['operation']['operation_id'] == prep_id and
            terminal['operation']['error'] == 'interrupted_prepare' and
            terminal['operation']['request_id'] == preparation['request_id'] and
            terminal['operation']['mutation_started'] is False and
            terminal['active_operation'] is None, 'preparation_reconcile_unverified')
    command(['python3', '/root/m01-amd64/collect-stage.py', 'after_preparation'], timeout=90)
    require(read(PROOF / 'native-after_preparation.json')['app_snapshot']['all_nine_verified'] is True,
            'preparation_invariants_unverified')
    preparation.update(schema=1, checkpoint_terminal=terminal['operation']['checkpoint'],
                       phase_terminal='blocked', error_terminal='interrupted_prepare',
                       revision_terminal=terminal['operation']['revision'],
                       source_data_verified=True, explicit_reconcile=True)
    write('m10-preparation.json', preparation)

    early_stage('pre_migration_plan')
    pre = operator_dir('pre_migration')
    operator('plan', pre)
    pre_id = (pre / 'operation-id.txt').read_text()
    require(valid_uuid(pre_id) and pre_id != prep_id, 'pre_migration_operation_invalid')
    target_image = target_image_id()
    lock = RelationLock('wayfindr_m10_pre_migration')
    errors = []

    def wait_for_archive():
        try:
            wait_status(pre_id, lambda value: value['operation']['mutation_started'] is False
                        and (value['operation'].get('protection') or {}).get('custody_verified') is True,
                        seconds=360)
            lock.acquire()
        except Exception as failure:
            errors.append(failure)

    watcher = threading.Thread(target=wait_for_archive, daemon=True)
    watcher.start()
    try:
        early_stage('pre_migration_start')
        operator('start', pre)
        early_stage('pre_migration_assessment')
        watcher.join(timeout=390)
        require(not watcher.is_alive() and not errors and lock.started, 'pre_migration_lock_not_ready')
        wait_status(pre_id, lambda value: value['operation']['checkpoint'] == 'data_protected', seconds=90)
        deadline = time.monotonic() + 90
        running_oneoff = None
        while time.monotonic() < deadline:
            current = oneoff('apply-assess', pre_id)
            if target_oneoff_blocked(current, target_image, lock):
                running_oneoff = current
                break
            time.sleep(0.2)
        else:
            raise RuntimeError('assessment_lock_wait_unverified')
        early_stage('pre_migration_interrupt')
        pre_migration = interrupt(pre_id, 'data_protected', 'pre_migration')
        require(pre_migration['phase_after'] == 'recovery_required' and
                pre_migration['mutation_started_at_interruption'] is False and
                pre_migration['custody_verified'] is True and
                pre_migration['protection_hold_owned'] is True and
                isinstance(pre_migration['archive_sha256'], str) and HEX.fullmatch(pre_migration['archive_sha256']),
                'pre_migration_restart_unverified')
        after_restart_oneoff = oneoff('apply-assess', pre_id)
        require(after_restart_oneoff and after_restart_oneoff['id'] == running_oneoff['id']
                and after_restart_oneoff['running'], 'assessment_did_not_survive_restart')
        archive_preserved(pre_id, pre_migration['archive_sha256'])
    finally:
        lock.release()
    early_stage('pre_migration_recovery')
    assessed = wait_oneoff('apply-assess', pre_id, running=False)
    require(assessed['id'] == running_oneoff['id'] and
            assessed['exit_code'] == 0 and assessed['restart_count'] == 0, 'assessment_oneoff_unverified')
    still_held = status(pre_id)
    require(still_held['operation']['phase'] == 'recovery_required' and
            still_held['operation']['revision'] >= pre_migration['revision_after'],
            'pre_migration_silently_resumed')
    command([UPDATER, 'recover-apply', '--operation', pre_id])
    terminal = wait_status(pre_id, lambda value: value['operation']['phase'] in {'failed_safe', 'succeeded', 'recovery_required'},
                           seconds=300)
    if terminal['operation']['phase'] == 'recovery_required':
        terminal = wait_status(pre_id, lambda value: value['operation']['phase'] in {'failed_safe', 'succeeded'}, seconds=300)
    require(terminal['operation']['phase'] == 'failed_safe' and
            terminal['operation']['checkpoint'] == 'previous_serving_verified' and
            terminal['operation']['request_id'] == pre_migration['request_id'] and
            terminal['operation']['plan_id'] == pre_migration['plan_id'] and
            terminal['operation']['mutation_started'] is False and
            terminal['active_operation'] is None, 'pre_migration_recovery_unverified')
    require(oneoff('apply-assess', pre_id) == assessed,
            'assessment_oneoff_replayed_after_recovery')
    safe_source()
    command(['bash', '/root/m01-amd64/run-support-loop-patch.sh', 'refused_source',
             str(PROOF / 'operator/password.txt'), 'v1.7.1'], timeout=90)
    command(['bash', '/root/m01-amd64/verify-restored-wss.sh', 'refused_source'], timeout=90)
    command(['python3', '/root/m01-amd64/collect-stage.py', 'after_fault'], timeout=90)
    pre_migration.update(schema=1, checkpoint_terminal='previous_serving_verified',
                         phase_terminal='failed_safe', revision_terminal=terminal['operation']['revision'],
                         archive_preserved=terminal['operation']['protection']['archive_sha256'] == pre_migration['archive_sha256'],
                         oneoff=assessed, oneoff_identity_preserved=True,
                         explicit_recover_apply=True, source_data_verified=True,
                         source_support_verified=True)
    require(pre_migration['archive_preserved'], 'pre_migration_archive_changed')
    write('m10-pre-migration.json', pre_migration)
    print('M10 preparation and pre-migration restarts retained their own journals and recovered explicitly.')


def migration():
    work = PROOF / 'operator'
    operation = (work / 'operation-id.txt').read_text()
    require(valid_uuid(operation), 'migration_operation_invalid')
    other = [read(PROOF / name)['operation_id'] for name in ('m10-preparation.json', 'm10-pre-migration.json')]
    require(operation not in other, 'migration_operation_reused')
    gate = DockerGate(operation)
    lock = RelationLock('wayfindr_m10_possible_migration')
    try:
        gate.arm()
        operator('start', work)
        gate.held()
        at_intent = wait_status(operation,
                                lambda value: value['operation']['checkpoint'] == 'migration_intent'
                                and value['operation']['mutation_started'] is True,
                                seconds=360)
        intent = at_intent['operation']
        require(at_intent['active_operation'] == operation and intent['phase'] == 'applying'
                and intent['protection']['custody_verified'] is True
                and intent['protection']['hold_owned'] is True
                and intent['apply']['hold_owned'] is True
                and intent['apply']['migration_verified'] is False,
                'migration_intent_not_held')
        lock.acquire()
        require(lock.holder_count() == 1 and oneoff('migration', operation) is None,
                'migration_lock_before_oneoff_unverified')
        gate.release()
        target_image = target_image_id()
        deadline = time.monotonic() + 90
        running_oneoff = None
        while time.monotonic() < deadline:
            current = oneoff('migration', operation)
            if target_oneoff_blocked(current, target_image, lock):
                running_oneoff = current
                break
            time.sleep(0.2)
        else:
            raise RuntimeError('migration_lock_wait_unverified')
        gate.restore_binary()
        migrated = interrupt(operation, 'migration_intent', 'possible_migration')
        gate.verify_helper_original()
        require(migrated['phase_after'] == 'recovery_required' and
                migrated['mutation_started_at_interruption'] is True and
                migrated['custody_verified'] is True and
                migrated['protection_hold_owned'] is True and
                migrated['apply_hold_owned'] is True and
                migrated['migration_verified_at_interruption'] is False and
                isinstance(migrated['archive_sha256'], str) and HEX.fullmatch(migrated['archive_sha256']),
                'migration_restart_unverified')
        after_restart_oneoff = oneoff('migration', operation)
        require(after_restart_oneoff and after_restart_oneoff['id'] == running_oneoff['id']
                and after_restart_oneoff['running'], 'migration_did_not_survive_restart')
        archive_preserved(operation, migrated['archive_sha256'])
    finally:
        try:
            gate.restore_binary()
        finally:
            lock.release()
    one = wait_oneoff('migration', operation, running=False)
    require(one['id'] == running_oneoff['id'] and one['image_id'] == target_image and
            one['exit_code'] == 0 and one['restart_count'] == 0, 'migration_oneoff_unverified')
    receipt_sha = complete_migration_receipt(operation, 'migration-complete-before-recovery.json')
    intent_event_revision = migration_intent_revision(operation)
    held = status(operation)
    require(held['operation']['phase'] == 'recovery_required' and
            held['operation']['checkpoint'] == 'migration_intent' and
            held['operation']['revision'] >= migrated['revision_after'],
            'migration_silently_resumed')
    command([UPDATER, 'recover-apply', '--operation', operation])
    terminal = wait_status(operation, lambda value: value['operation']['phase'] == 'succeeded', seconds=600)
    require(terminal['operation']['checkpoint'] == 'serving_verified' and
            terminal['operation']['mutation_started'] is True and
            terminal['operation']['plan_id'] == migrated['plan_id'] and
            terminal['operation']['request_id'] == migrated['request_id'] and
            terminal['operation']['protection']['archive_sha256'] == migrated['archive_sha256'] and
            terminal['active_operation'] is None, 'migration_recovery_unverified')
    require(oneoff('migration', operation) == one
            and migration_intent_revision(operation) == intent_event_revision,
            'migration_oneoff_replayed_after_recovery')
    require(complete_migration_receipt(operation, 'migration-complete-after-recovery.json') == receipt_sha,
            'migration_receipt_changed')
    migrated.update(schema=1, checkpoint_terminal='serving_verified', phase_terminal='succeeded',
                    revision_terminal=terminal['operation']['revision'], archive_preserved=True,
                    oneoff=one, oneoff_identity_preserved=True,
                    explicit_recover_apply=True, no_second_migration_oneoff=True,
                    gate_original_docker_sha256=gate.original_sha,
                    gate_observed_exact_oneoff=True, gate_original_binary_restored=True,
                    relation_lock_granted_before_oneoff=True,
                    migration_oneoff_waited_on_relation=True,
                    complete_migration_receipt_sha256=receipt_sha,
                    migration_intent_event_revision=intent_event_revision,
                    migration_intent_events=1)
    write('m10-possible-migration.json', migrated)
    print('M10 migration restart retained the same operation and explicit recovery served the target.')


if __name__ == '__main__':
    require(os.geteuid() == 0 and len(sys.argv) == 2 and sys.argv[1] in {'early', 'cleanup', 'migration'},
            'usage: run-restarts.py early|cleanup|migration')
    if sys.argv[1] == 'early':
        try:
            early()
        except Exception as failure:
            traceback.print_exc(file=sys.stderr)
            for plan_marker in NESTED_PLAN_MARKERS:
                print(plan_marker, file=sys.stderr, flush=True)
            print(early_failure_marker(EARLY_STAGE, failure), file=sys.stderr, flush=True)
            raise SystemExit(1)
    elif sys.argv[1] == 'cleanup':
        try:
            cleanup_early_oneoff()
        except Exception as failure:
            allowed = {'proof_unavailable', 'operation_changed', 'oneoff_unverified',
                       'backup_oneoff_unverified', 'archive_custody_unverified',
                       'source_roles_unverified', 'other_oneoff_present',
                       'remove_unverified', 'source_data_unverified', 'early_receipt_changed'}
            reason = str(failure) if str(failure) in allowed else 'unexpected'
            print('M10_ONEOFF_CLEANUP_REASON ' + reason, file=sys.stderr, flush=True)
            raise SystemExit(1)
    else:
        migration()
