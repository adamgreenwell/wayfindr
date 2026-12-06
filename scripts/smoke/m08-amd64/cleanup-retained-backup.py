#!/usr/bin/env python3
"""Remove only the verified stopped timeout one-off before the next Plan."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
HEX = re.compile(r'[0-9a-f]{64}\Z')
IMAGE = re.compile(r'sha256:[0-9a-f]{64}\Z')
COMPOSE = ('docker', 'compose', '--project-name', 'wayfindr-self-hosting',
           '--env-file', '/opt/wayfindr/.env', '-f', '/opt/wayfindr/compose.yml',
           '-f', '/opt/wayfindr/compose.updater.yml')
INSPECT = ('{"id":{{json .Id}},"name":{{json .Name}},"image":{{json .Image}},'
           '"running":{{json .State.Running}},"status":{{json .State.Status}},'
           '"exit_code":{{json .State.ExitCode}},"paused":{{json .State.Paused}},'
           '"restarting":{{json .State.Restarting}},"dead":{{json .State.Dead}},'
           '"oom_killed":{{json .State.OOMKilled}},"error":{{json .State.Error}},'
           '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
           '"service":{{json (index .Config.Labels "com.docker.compose.service")}},'
           '"oneoff":{{json (index .Config.Labels "com.docker.compose.oneoff")}}}')


def require(condition):
    if not condition:
        raise ValueError('m08_timeout_cleanup_refused')


def command(*arguments):
    try:
        result = subprocess.run(arguments, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=25, check=False)
        require(result.returncode == 0 and len(result.stdout) <= 8192)
        return result.stdout.decode('utf-8').strip()
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        raise ValueError('m08_timeout_cleanup_unavailable') from None


def read(proof, name):
    return json.loads((proof / name).read_text())


def inspect(identifier, call):
    value = json.loads(call('docker', 'inspect', '--format', INSPECT, identifier))
    require(isinstance(value, dict) and set(value) == {
        'id', 'name', 'image', 'running', 'status', 'exit_code', 'paused',
        'restarting', 'dead', 'oom_killed', 'error', 'project', 'service', 'oneoff'})
    require(isinstance(value['id'], str) and HEX.fullmatch(value['id'])
            and isinstance(value['image'], str) and IMAGE.fullmatch(value['image'])
            and value['project'] == 'wayfindr-self-hosting'
            and type(value['oneoff']) is str and value['oneoff'] in {'True', 'False'}
            and type(value['running']) is bool)
    return value


def compose_ids(role, call):
    values = call(*COMPOSE, 'ps', '--all', '--quiet', '--no-trunc', role).splitlines()
    require(values and len(values) <= 2 and len(values) == len(set(values))
            and all(HEX.fullmatch(value) for value in values))
    return set(values)


def cleanup(operation, proof=PROOF, call=command):
    require(isinstance(operation, str) and str(uuid.UUID(operation)) == operation)
    receipt = proof / 'm08-timeout-oneoff-cleanup.json'
    require(not receipt.exists())
    recovered = read(proof, 'm08-timeout-recovered.json')
    require(recovered['operation_id'] == operation
            and recovered['phase'] == 'failed_safe'
            and recovered['checkpoint'] == 'previous_serving_verified'
            and recovered['error'] == 'writer_unverified'
            and recovered['same_five_source_roles_verified'] is True)
    image = read(proof, 'source-image.json')['local_image_id']
    roles = read(proof, 'm08-source-roles-before.json')
    require(isinstance(image, str) and IMAGE.fullmatch(image)
            and roles['source_local_image_id'] == image
            and set(roles['roles']) == set(ROLES)
            and len(set(roles['roles'].values())) == len(ROLES))

    def safe_status():
        value = json.loads(call('/usr/local/bin/wayfindr-updater', 'status',
                                '--operation', operation, '--json'))
        item = value['operation']
        require(value['active_operation'] is None and item['operation_id'] == operation
                and item['phase'] == 'failed_safe'
                and item['checkpoint'] == 'previous_serving_verified'
                and item['error'] == 'writer_unverified'
                and item['mutation_started'] is False)

    safe_status()
    for role in ROLES:
        identifier = roles['roles'][role]
        require(isinstance(identifier, str) and HEX.fullmatch(identifier))
        item = inspect(identifier, call)
        require(item['id'] == identifier and item['image'] == image
                and item['service'] == role and item['oneoff'] == 'False'
                and item['running'] is True and item['status'] == 'running')

    name = 'wayfindr-updater-backup-' + operation
    backup = inspect(name, call)
    require(backup['id'] not in roles['roles'].values()
            and backup['name'] == '/' + name and backup['image'] == image
            and backup['service'] == 'web' and backup['oneoff'] == 'True'
            and backup['running'] is False and backup['status'] == 'exited'
            and type(backup['exit_code']) is int and backup['exit_code'] == 79
            and all(backup[key] is False for key in
                    ('paused', 'restarting', 'dead', 'oom_killed'))
            and backup['error'] == '')
    for role in ROLES:
        expected = {roles['roles'][role]}
        if role == 'web':
            expected.add(backup['id'])
        require(compose_ids(role, call) == expected)
    safe_status()
    call('docker', 'rm', backup['id'])
    for role in ROLES:
        require(compose_ids(role, call) == {roles['roles'][role]})
        item = inspect(roles['roles'][role], call)
        require(item['id'] == roles['roles'][role] and item['image'] == image
                and item['service'] == role and item['oneoff'] == 'False'
                and item['running'] is True and item['status'] == 'running')
    safe_status()
    value = {'schema': 1, 'operation_id': operation, 'backup_exit_code': 79,
             'exact_backup_oneoff_verified': True, 'source_image_verified': True,
             'five_source_roles_intact': True, 'active_operation_absent': True,
             'one_stopped_oneoff_removed': True,
             'observed_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    with receipt.open('x') as output:
        json.dump(value, output, sort_keys=True)
        output.write('\n')
    receipt.chmod(0o600)
    return value


if __name__ == '__main__':
    require(len(sys.argv) == 2)
    cleanup(sys.argv[1])
    print('M08_TIMEOUT_ONEOFF_CLEANUP verified')
