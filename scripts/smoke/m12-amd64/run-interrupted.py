#!/usr/bin/env python3
"""Interrupt one published migration one-off, then recover its exact intent."""

from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
RUNTIME = Path('/run/wayfindr-updater')
GATE = RUNTIME / 'm12-migration-gate'
DOCKER = Path('/usr/bin/docker')
REAL = Path('/usr/local/bin/wayfindr-m12-docker-original')
WRAPPER = Path('/root/m12-amd64/docker-migration-wrapper.sh')
OPERATOR = Path('/root/m01-amd64/m01-patch-operator.py')
OBSERVER = Path('/root/wayfindr-target-distribution/scripts/smoke/managed-update-vm.py')
UPDATER = '/usr/local/bin/wayfindr-updater'
POSTGRES_APP = 'wayfindr_m12_relation_lock'
HEX = re.compile(r'[0-9a-f]{64}\Z')
DIAGNOSTIC_STAGE = 'preflight'
DIAGNOSTIC_STAGES = frozenset({
    'preflight', 'postgres_probe', 'gate_arm', 'operator_start', 'gate_wait',
    'held_state', 'archive_intent', 'relation_lock', 'oneoff_wait',
    'helper_interrupt', 'post_interrupt', 'cleanup', 'migration_settle',
    'explicit_recovery', 'final_receipt',
})
DIAGNOSTIC_REASONS = frozenset({
    'operation_identity', 'published_pair_identity', 'postgres_identity',
    'docker_gate_preflight', 'docker_already_mounted', 'docker_copy_ownership',
    'docker_copy_mismatch', 'docker_gate_not_mounted', 'helper_pid_invalid',
    'helper_docker_visibility_unverified', 'helper_gate_restart_failed',
    'helper_docker_gate_not_visible', 'migration_call_not_observed',
    'migration_call_not_held', 'command_failed_docker', 'command_failed_mount',
    'command_failed_mountpoint', 'command_failed_nsenter',
    'command_failed_systemctl', 'command_failed_python3',
    'command_failed_umount', 'command_timeout', 'unexpected_error', 'other',
})


def diagnostic(stage, error):
    """Expose only fixed labels; the exception and command output stay private."""
    safe_stage = stage if stage in DIAGNOSTIC_STAGES else 'preflight'
    if type(error) is RuntimeError and len(error.args) == 1 and \
            type(error.args[0]) is str and error.args[0] in DIAGNOSTIC_REASONS:
        reason = error.args[0]
    elif isinstance(error, subprocess.TimeoutExpired):
        reason = 'command_timeout'
    elif isinstance(error, (OSError, KeyError, TypeError, ValueError)):
        reason = 'unexpected_error'
    else:
        reason = 'other'
    return f'M12_DIAG stage={safe_stage} reason={reason}'


def at(stage):
    global DIAGNOSTIC_STAGE
    if stage not in DIAGNOSTIC_STAGES:
        raise ValueError('invalid diagnostic stage')
    DIAGNOSTIC_STAGE = stage


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def command(args, *, timeout=120, check=True):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, timeout=timeout)
    if check:
        require(result.returncode == 0, 'command_failed_' + Path(args[0]).name)
    return result


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def valid_uuid(value):
    return isinstance(value, str) and str(uuid.UUID(value)) == value


def canonical_ipv4(value):
    require(type(value) is str, 'migration_oneoff_network')
    try:
        address = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:
        raise RuntimeError('migration_oneoff_network') from None
    require(str(address) == value and not address.is_unspecified,
            'migration_oneoff_network')
    return value


def status(operation):
    value = read_json_output([UPDATER, 'status', '--operation', operation, '--json'])
    require(value['operation']['operation_id'] == operation and valid_uuid(value['generation']),
            'status_identity')
    return value


def status_if_available(operation):
    result = command([UPDATER, 'status', '--operation', operation, '--json'],
                     timeout=20, check=False)
    if result.returncode:
        return None
    value = json.loads(result.stdout)
    require(value['operation']['operation_id'] == operation and valid_uuid(value['generation']),
            'status_identity')
    return value


def read_json_output(args, *, timeout=30):
    return json.loads(command(args, timeout=timeout).stdout)


def wait_for(callback, *, seconds, reason):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = callback()
        if value:
            return value
        time.sleep(0.1)
    raise RuntimeError(reason)


def oneoff(operation):
    name = 'wayfindr-updater-migration-' + operation
    result = command(['docker', 'inspect', '--format', '{{json .}}', name],
                     check=False, timeout=20)
    if result.returncode:
        return None
    value = json.loads(result.stdout)
    labels = value['Config']['Labels']
    state = read(Path('/var/lib/wayfindr-updater/apply') / operation / 'state.json')
    expected_command = ['artisan', 'wayfindr:managed-apply', operation,
                        '--action=migrate', '--plan-id=' + state['plan_id'],
                        '--target-version=' + state['target']['version'],
                        '--commit=' + state['target']['commit'],
                        '--binding=' + state['source_context']['capture_binding_sha256'],
                        '--json']
    require(value['Name'] == '/' + name and valid_uuid(operation)
            and labels['com.docker.compose.oneoff'].lower() == 'true'
            and labels['com.docker.compose.project'] == 'wayfindr-self-hosting'
            and labels['com.docker.compose.service'] == 'web'
            and labels['io.wayfindr.managed-operation'] == operation
            and value['Config']['Entrypoint'] == ['php']
            and value['Config']['Cmd'] == expected_command
            and value['Config']['Image'] == state['artifacts']['execution_reference']
            and value['Image'] == state['artifacts']['local_image_id']
            and HEX.fullmatch(value['Id']), 'migration_oneoff_identity')
    network_ip = None
    if value['State']['Running']:
        networks = value.get('NetworkSettings', {}).get('Networks')
        require(isinstance(networks, dict)
                and set(networks) == {'wayfindr-self-hosting_default'},
                'migration_oneoff_network')
        network = networks['wayfindr-self-hosting_default']
        require(isinstance(network, dict),
                'migration_oneoff_network')
        network_ip = canonical_ipv4(network.get('IPAddress'))
    return {'name': name, 'id': value['Id'], 'image_id': value['Image'],
            'running': value['State']['Running'], 'exit_code': value['State']['ExitCode'],
            'restart_count': value['RestartCount'], 'network_ip': network_ip}


def postgres():
    ids = command(['docker', 'ps', '-q', '--no-trunc',
                   '--filter', 'label=com.docker.compose.project=wayfindr-self-hosting',
                   '--filter', 'label=com.docker.compose.service=postgres']).stdout.splitlines()
    require(len(ids) == 1 and HEX.fullmatch(ids[0]), 'postgres_identity')
    return ids[0]


def sql(container, query):
    return command(['docker', 'exec', container, 'sh', '-c',
                    'exec psql -X -q -A -t -v ON_ERROR_STOP=1 '
                    '-U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"',
                    'm12-sql', query], timeout=20).stdout.strip()


def held_origin(origin):
    result = command(['curl', '--noproxy', '*', '--silent', '--show-error',
                      '--max-time', '12', '--output', '/dev/null',
                      '--write-out', '%{http_code} %{ssl_verify_result}',
                      origin + '/up'], timeout=15).stdout.split()
    require(len(result) == 2 and result[0] in {'502', '503'} and result[1] == '0',
            'held_origin_unverified')
    return int(result[0])


class RelationLock:
    def __init__(self):
        self.container = postgres()
        self.held = False

    def holders(self):
        query = ("SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid=l.pid "
                 "WHERE a.application_name='" + POSTGRES_APP + "' "
                 "AND l.relation='public.migrations'::regclass "
                 "AND l.mode='AccessExclusiveLock' AND l.granted")
        return int(sql(self.container, query))

    def blocked_readers(self, network_ip):
        network_ip = canonical_ipv4(network_ip)
        query = ("SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid=l.pid "
                 "WHERE l.relation='public.migrations'::regclass AND l.locktype='relation' "
                 "AND NOT l.granted "
                 "AND a.wait_event_type='Lock' AND a.wait_event='relation' "
                 "AND a.client_addr='" + network_ip + "'::inet "
                 "AND a.application_name<>'" + POSTGRES_APP + "'")
        return int(sql(self.container, query))

    def acquire(self):
        require(not self.held, 'relation_lock_reused')
        command(['docker', 'exec', '--detach', '--env', 'PGAPPNAME=' + POSTGRES_APP,
                 self.container, 'sh', '-c',
                 'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" '
                 '-d "$POSTGRES_DB" -c "$1"', 'm12-lock',
                 'BEGIN; LOCK TABLE public.migrations IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(300)'],
                timeout=20)
        self.held = True
        wait_for(lambda: self.holders() == 1, seconds=30, reason='relation_lock_not_granted')

    def release(self):
        if not self.held:
            return
        query = ("SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                 "WHERE application_name='" + POSTGRES_APP + "'")
        require(sql(self.container, query).splitlines() == ['t'], 'relation_lock_release')
        wait_for(lambda: self.holders() == 0, seconds=15, reason='relation_lock_remained')
        self.held = False


def blocked_migration(operation, lock, target_id):
    one = oneoff(operation)
    if (one is not None and one['running'] and one['image_id'] == target_id
            and lock.blocked_readers(one['network_ip']) >= 1):
        return one
    return None


class DockerGate:
    def __init__(self, operation):
        self.operation = operation
        self.name = 'wayfindr-updater-migration-' + operation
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
        original = REAL.lstat()
        require(stat.S_ISREG(original.st_mode) and original.st_uid == 0
                and original.st_mode & 0o100 and not original.st_mode & 0o077,
                'docker_copy_ownership')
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
        wait_for(lambda: (GATE / 'observed').is_file(), seconds=240,
                 reason='migration_call_not_observed')
        require((GATE / 'observed').read_text().strip() == self.name
                and not (GATE / 'release').exists() and oneoff(self.operation) is None,
                'migration_call_not_held')

    def release(self):
        require(self.mounted and (GATE / 'observed').read_text().strip() == self.name,
                'docker_gate_not_held')
        (GATE / 'release').write_text('release\n')
        wait_for(lambda: (GATE / 'released').is_file(), seconds=30,
                 reason='migration_call_not_released')
        require((GATE / 'released').read_text().strip() == self.name,
                'migration_call_changed')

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


def archive(operation, expected):
    path = Path('/var/lib/wayfindr-updater/protection') / operation / 'archive.tar.gz'
    require(path.is_file() and path.stat().st_size > 1000 and sha(path) == expected,
            'source_archive_changed')
    return path.stat().st_size


def held_operation(value):
    operation = value['operation']
    fields = ('operation_id', 'request_id', 'plan_id', 'revision', 'phase',
              'checkpoint', 'error', 'mutation_started', 'source', 'target')
    apply_fields = ('phase', 'error', 'index_digest', 'platform_manifest_digest',
                    'config_digest', 'manifest_sha256', 'history_sha256',
                    'migration_receipt_sha256', 'runtime_receipt_sha256',
                    'migration_started', 'migration_verified', 'services_verified',
                    'origin_verified', 'configuration_committed', 'hold_owned')
    protection_fields = ('phase', 'archive_sha256', 'manifest_sha256',
                         'custody_verified', 'hold_owned')
    selected = {key: operation[key] for key in fields}
    selected['requested_tag'] = operation['release_tag']
    selected['apply'] = {key: operation['apply'][key] for key in apply_fields}
    selected['protection'] = {key: operation['protection'][key] for key in protection_fields}
    return selected


def maintenance_source_roles(operation, source_image):
    state = read(Path('/var/lib/wayfindr-updater/apply') / operation / 'state.json')
    ids = state['source_context']['containers']
    require(set(ids) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
            and len(set(ids.values())) == 5, 'source_roles_incomplete')
    for role, identifier in ids.items():
        require(HEX.fullmatch(identifier), 'source_role_id_invalid')
        value = read_json_output(['docker', 'inspect', '--format', '{{json .}}', identifier])
        run = value['State']
        require(value['Id'] == identifier and value['Image'] == source_image
                and run['Running'] is False and run['OOMKilled'] is False
                and run['ExitCode'] != 137, 'source_role_not_safely_stopped_' + role)
    for role in ('postgres', 'redis'):
        containers = command(['docker', 'ps', '-q', '--no-trunc',
                              '--filter', 'label=com.docker.compose.project=wayfindr-self-hosting',
                              '--filter', 'label=com.docker.compose.service=' + role]).stdout.splitlines()
        require(len(containers) == 1 and HEX.fullmatch(containers[0]),
                'dependency_not_running_' + role)
        value = read_json_output(['docker', 'inspect', '--format', '{{json .}}', containers[0]])
        require(value['State']['Running'] is True
                and value['State'].get('Health', {}).get('Status') in {'healthy', None},
                'dependency_not_healthy_' + role)
    return ids


def events(operation):
    cursor = 0
    all_events = []
    for _ in range(10):
        value = read_json_output([UPDATER, 'logs', '--operation', operation,
                                  '--cursor', str(cursor), '--limit', '100', '--json'])
        require(value['operation_id'] == operation, 'journal_operation_mismatch')
        all_events.extend(value['events'])
        if not value['has_more']:
            break
        require(value['next_cursor'] > cursor, 'journal_cursor_stalled')
        cursor = value['next_cursor']
    else:
        raise RuntimeError('journal_events_truncated')
    matching = [event for event in all_events if event['code'] == 'migration_intent']
    require(len(matching) == 1, 'migration_intent_count')
    return matching[0]['revision'], len(all_events)


def complete_receipt(operation, name):
    private = Path('/root/m12-amd64/private') / name
    require(not private.exists(), 'migration_receipt_already_exists')
    source = ('wayfindr-updater-migration-' + operation
              + ':/app/apps/server/storage/app/managed-updates/' + operation + '/migration.json')
    command(['docker', 'cp', source, str(private)], timeout=30)
    require(0 < private.stat().st_size <= 100_000, 'migration_receipt_size')
    value = read(private)
    require(value['schema'] == 1 and value['operation_id'] == operation
            and value['phase'] == 'complete' and value['pending_migrations'] == 0
            and value['target']['version'] == '1.7.2'
            and value['guards_clear'] is True and value['database_verified'] is True
            and value['redis_verified'] is True and value['hold_owned'] is True,
            'migration_receipt_invalid')
    return sha(private)


def main():
    require(os.geteuid() == 0 and Path('/root/m01-amd64/span').read_text().strip() == 'migration',
            'm12_guest_only')
    operation = (PROOF / 'operator/operation-id.txt').read_text().strip()
    require(valid_uuid(operation), 'operation_identity')
    source = read(PROOF / 'source-image.json')
    target = read(PROOF / 'target-image.json')
    require(source['revision'] != target['revision'], 'published_pair_identity')
    private = Path('/root/m12-amd64/private')
    private.mkdir(mode=0o700, exist_ok=True)
    gate = DockerGate(operation)
    at('postgres_probe')
    lock = RelationLock()
    try:
        at('gate_arm')
        gate.arm()
        origin = 'https://' + (PROOF / 'guest-ip').read_text().strip() + ':8443'
        at('operator_start')
        command(['python3', str(OPERATOR), 'start', '--base', origin,
                 '--work', str(PROOF / 'operator')], timeout=120)
        at('gate_wait')
        gate.held()
        at('held_state')
        held = status(operation)
        op = held['operation']
        expected = op['protection']['archive_sha256']
        require(held['active_operation'] == operation and op['phase'] == 'applying'
                and op['checkpoint'] == 'migration_intent' and op['mutation_started'] is True
                and op['protection']['custody_verified'] is True
                and op['protection']['hold_owned'] is True
                and op['apply']['hold_owned'] is True
                and op['apply']['migration_verified'] is False
                and HEX.fullmatch(expected), 'migration_intent_not_held')
        at('archive_intent')
        archive_bytes = archive(operation, expected)
        intent_revision, _ = events(operation)
        at('relation_lock')
        lock.acquire()
        require(lock.holders() == 1 and oneoff(operation) is None,
                'migration_lock_before_oneoff_unverified')
        at('oneoff_wait')
        gate.release()
        target_id = target['local_image_id']
        running = wait_for(lambda: blocked_migration(operation, lock, target_id), seconds=90,
                           reason='migration_relation_wait_unverified')
        origin_before = held_origin(origin)
        gate.restore_binary()
        observer_receipt = private / 'interruption.json'
        installation = Path('/opt/wayfindr/.updater-enrolled').read_text().strip()
        require(valid_uuid(installation), 'installation_identity')
        at('helper_interrupt')
        # systemctl can report a nonzero status after it kills the enrolled
        # cgroup. The durable intent and the post-interrupt generation,
        # journal, one-off, and archive checks below determine whether the
        # interruption actually took effect.
        command(['python3', str(OBSERVER), 'interrupt-helper',
                 '--installation-id', installation, '--operation', operation,
                 '--checkpoint', 'migration_intent', '--timeout', '90',
                 '--output', str(observer_receipt)], timeout=135, check=False)
        require(observer_receipt.is_file(), 'published_interruption_not_observed')
        interruption = read(observer_receipt)
        before = interruption['before']['status']
        at('post_interrupt')
        after = wait_for(lambda: (value if value['generation'] != before['generation']
                                  and value['operation']['phase'] == 'recovery_required'
                                  else None) if (value := status_if_available(operation)) else None,
                         seconds=90, reason='helper_restart_not_observed')
        gate.verify_helper_original()
        require(interruption['scope'] == 'helper_interruption_intent'
                and interruption['observed_checkpoint'] == 'migration_intent'
                and interruption['operation_id'] == operation
                and before['operation']['checkpoint'] == 'migration_intent'
                and before['operation']['mutation_started'] is True
                and before['operation']['apply']['migration_verified'] is False
                and after['operation']['checkpoint'] == 'migration_intent'
                and after['operation']['request_id'] == op['request_id']
                and after['operation']['plan_id'] == op['plan_id']
                and after['operation']['protection']['archive_sha256'] == expected
                and after['operation']['protection']['hold_owned'] is True
                and after['operation']['apply']['hold_owned'] is True,
                'interruption_custody')
        same = oneoff(operation)
        require(same is not None and same['id'] == running['id'] and same['running'],
                'migration_oneoff_did_not_survive')
        archive(operation, expected)
        after_revision = after['operation']['revision']
        held = held_operation(after)
        source_roles = maintenance_source_roles(operation, source['local_image_id'])
        origin_after = held_origin(origin)
    finally:
        try:
            if sys.exc_info()[0] is None:
                at('cleanup')
            gate.restore_binary()
        finally:
            lock.release()

    at('migration_settle')
    settled = wait_for(lambda: (one if one and not one['running'] else None)
                       if (one := oneoff(operation)) else None,
                       seconds=180, reason='migration_oneoff_not_settled')
    require(settled['id'] == running['id'] and settled['exit_code'] == 0
            and settled['restart_count'] == 0, 'original_migration_oneoff_failed')
    receipt_sha = complete_receipt(operation, 'migration-complete-before-recovery.json')
    still = status(operation)
    require(still['generation'] == after['generation']
            and still['operation']['phase'] == 'recovery_required'
            and still['operation']['checkpoint'] == 'migration_intent'
            and still['operation']['revision'] >= after_revision
            and still['operation']['apply']['migration_verified'] is False
            and still['active_operation'] == operation,
            'automatic_resume_not_refused')
    require(events(operation)[0] == intent_revision, 'migration_intent_repeated_before_recovery')
    at('explicit_recovery')
    command([UPDATER, 'recover-apply', '--operation', operation], timeout=180)
    final = wait_for(lambda: (value if value['operation']['phase'] == 'succeeded'
                              else None) if (value := status(operation)) else None,
                     seconds=600, reason='explicit_recovery_not_terminal')
    final_op = final['operation']
    after_oneoff = oneoff(operation)
    require(after_oneoff is not None and after_oneoff['id'] == running['id']
            and not after_oneoff['running'] and after_oneoff['exit_code'] == 0
            and after_oneoff['restart_count'] == 0
            and final['active_operation'] is None
            and final['generation'] == after['generation']
            and final_op['operation_id'] == operation
            and final_op['request_id'] == op['request_id']
            and final_op['plan_id'] == op['plan_id']
            and final_op['checkpoint'] == 'serving_verified'
            and final_op['mutation_started'] is True
            and final_op['apply']['migration_verified'] is True
            and final_op['protection']['archive_sha256'] == expected
            and final_op['protection']['custody_verified'] is True
            and events(operation)[0] == intent_revision,
            'migration_replayed_or_recovery_unverified')
    archive(operation, expected)
    require(complete_receipt(operation, 'migration-complete-after-recovery.json') == receipt_sha,
            'migration_receipt_changed')
    at('final_receipt')
    receipt = {
        'schema': 1, 'kind': 'interrupted_migration', 'operation_id': operation,
        'request_id': op['request_id'], 'plan_id': op['plan_id'],
        'source_release': 'v1.7.1', 'target_release': 'v1.7.2',
        'generation_before': before['generation'], 'generation_after': after['generation'],
        'revision_at_intent': op['revision'], 'revision_after_restart': after_revision,
        'revision_terminal': final_op['revision'], 'intent_event_revision': intent_revision,
        'migration_intent_events': 1, 'gate_original_docker_sha256': gate.original_sha,
        'gate_observed_exact_oneoff': True, 'gate_original_binary_restored': True,
        'relation_lock_granted_before_oneoff': True,
        'migration_oneoff_waited_on_relation': True,
        'phase_at_interruption': before['operation']['phase'],
        'checkpoint_at_interruption': before['operation']['checkpoint'],
        'phase_after_restart': after['operation']['phase'],
        'checkpoint_after_restart': after['operation']['checkpoint'],
        'held_operation': held, 'source_role_ids': source_roles,
        'postgres_and_redis_verified_in_maintenance': True,
        'five_source_roles_safely_stopped': True,
        'held_origin_status_before': origin_before,
        'held_origin_status_after': origin_after,
        'held_origin_tls_verified': True,
        'mutation_started_at_interruption': True,
        'migration_verified_at_interruption': False,
        'maintenance_and_protection_holds_retained': True,
        'archive_sha256': expected, 'archive_bytes': archive_bytes,
        'oneoff_name': running['name'], 'oneoff_id': running['id'],
        'oneoff_exit_code': settled['exit_code'],
        'oneoff_restart_count': settled['restart_count'],
        'oneoff_id_unchanged_after_recovery': True,
        'complete_migration_receipt_sha256': receipt_sha,
        'pending_migrations': 0, 'automatic_resume_refused': True,
        'explicit_recover_apply': True, 'phase_terminal': final_op['phase'],
        'checkpoint_terminal': final_op['checkpoint'],
        'observed_at': now(),
    }
    path = PROOF / 'm12-interrupted-migration.json'
    require(not path.exists(), 'public_receipt_already_exists')
    path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)
    print('M12 held one real migration command, interrupted the helper, and explicitly recovered it.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(diagnostic(DIAGNOSTIC_STAGE, error), file=sys.stderr)
        raise
