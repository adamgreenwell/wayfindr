#!/usr/bin/env python3
"""Classify M06 Compose roles after a published observer identity refusal.

The published observer remains authoritative. This read-only probe emits only
fixed categories; container IDs, names, digests, labels and command output
stay inside the disposable guest.
"""

import json
from pathlib import Path
import re
import subprocess
import sys
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
DOCKER = ('/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
          '--config', '/etc/wayfindr-updater/docker')
COMPOSE = DOCKER + ('compose', '--project-name', 'wayfindr-self-hosting',
                    '--env-file', '/opt/wayfindr/.env',
                    '-f', '/opt/wayfindr/compose.yml',
                    '-f', '/opt/wayfindr/compose.updater.yml')
INSPECT = ('{"id":{{json .Id}},"name":{{json .Name}},'
           '"image":{{json .Image}},"running":{{json .State.Running}},'
           '"status":{{json .State.Status}},"exit_code":{{json .State.ExitCode}},'
           '"paused":{{json .State.Paused}},"restarting":{{json .State.Restarting}},'
           '"dead":{{json .State.Dead}},"oom_killed":{{json .State.OOMKilled}},'
           '"error":{{json .State.Error}},'
           '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
           '"service":{{json (index .Config.Labels "com.docker.compose.service")}},'
           '"oneoff":{{json (index .Config.Labels "com.docker.compose.oneoff")}}}')
SAFE_ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LANG': 'C'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}\Z')


def command(*args):
    try:
        result = subprocess.run(args, env=SAFE_ENV, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=15, check=False)
        if result.returncode or len(result.stdout) > 8192:
            return None
        return result.stdout.decode('utf-8')
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None


def read(proof, name):
    path = proof / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError('proof_unavailable')
    return json.loads(path.read_text())


def context(kind, proof):
    if kind not in {'disk', 'backup'}:
        raise ValueError('proof_unavailable')
    operation = (proof / 'operator-fault/operation-id.txt').read_text().strip()
    if str(uuid.UUID(operation)) != operation:
        raise ValueError('proof_unavailable')
    source = read(proof, 'source-image.json')
    before = read(proof, 'source-roles-before.json')
    fault = read(proof, 'fault-refusal.json')
    image, roles = source['local_image_id'], before['roles']
    if (not isinstance(image, str) or not DIGEST.fullmatch(image)
            or before['source_local_image_id'] != image
            or not isinstance(roles, dict) or set(roles) != set(ROLES)
            or len(set(roles.values())) != len(ROLES)
            or any(not isinstance(value, str) or not HEX.fullmatch(value)
                   for value in roles.values())
            or fault['kind'] != kind + '_failure'
            or fault['operation']['operation_id'] != operation
            or fault['operation']['phase'] != 'failed_safe'
            or fault['operation']['checkpoint'] != 'previous_serving_verified'
            or fault['operation']['error'] != ('custody_failed' if kind == 'disk' else 'backup_failed')
            or fault['operation']['mutation_started'] is not False
            or fault['source_role_ids'] != roles
            or fault['source_serving_verified'] is not True):
        raise ValueError('proof_unavailable')
    return operation, image, roles


def inspect(identifier, role, call):
    raw = call(*(DOCKER + ('inspect', '--format', INSPECT, identifier)))
    if raw is None or len(raw) > 8192:
        raise ValueError('probe_unavailable')
    record = json.loads(raw)
    if (not isinstance(record, dict)
            or set(record) != {'id', 'name', 'image', 'running', 'status',
                               'exit_code', 'paused', 'restarting', 'dead',
                               'oom_killed', 'error', 'project', 'service', 'oneoff'}
            or record['id'] != identifier
            or not isinstance(record['name'], str)
            or not isinstance(record['image'], str) or not DIGEST.fullmatch(record['image'])
            or type(record['running']) is not bool
            or not isinstance(record['status'], str)
            or type(record['exit_code']) is not int
            or any(type(record[key]) is not bool for key in
                   ('paused', 'restarting', 'dead', 'oom_killed'))
            or not isinstance(record['error'], str)
            or record['project'] != 'wayfindr-self-hosting'
            or record['service'] != role
            or record['oneoff'] not in {'True', 'False'}):
        raise ValueError('probe_unavailable')
    return record


def classify(role, operation, image, source_id, source_ids, call):
    raw = call(*(COMPOSE + ('ps', '--all', '--quiet', '--no-trunc', role)))
    if raw is None or len(raw) > 8192:
        return 'regular_unavailable', 'oneoff_unavailable'
    identifiers = raw.splitlines()
    if (len(identifiers) > 32 or len(set(identifiers)) != len(identifiers)
            or any(not HEX.fullmatch(item) for item in identifiers)):
        return 'regular_unavailable', 'oneoff_unavailable'
    try:
        records = [inspect(identifier, role, call) for identifier in identifiers]
    except (KeyError, TypeError, ValueError):
        return 'regular_unavailable', 'oneoff_unavailable'
    regular = [item for item in records if item['oneoff'] == 'False']
    oneoffs = [item for item in records if item['oneoff'] == 'True']
    if not regular:
        regular_code = 'regular_none'
    elif len(regular) > 1:
        regular_code = 'regular_multiple'
    else:
        item = regular[0]
        healthy = (item['id'] == source_id and item['image'] == image
                   and item['running'] is True and item['status'] == 'running'
                   and all(item[key] is False for key in
                           ('paused', 'restarting', 'dead', 'oom_killed'))
                   and item['error'] == '')
        regular_code = 'regular_one_source_running' if healthy else 'regular_one_other'
    if not oneoffs:
        oneoff_code = 'oneoff_none'
    elif len(oneoffs) > 1:
        oneoff_code = 'oneoff_multiple'
    else:
        item = oneoffs[0]
        expected = (role == 'web' and item['id'] not in source_ids
                    and item['name'] == '/wayfindr-updater-backup-' + operation
                    and item['image'] == image and item['running'] is False
                    and item['status'] == 'exited' and item['exit_code'] >= 0
                    and all(item[key] is False for key in
                            ('paused', 'restarting', 'dead', 'oom_killed'))
                    and item['error'] == '')
        if expected:
            oneoff_code = ('oneoff_one_expected_backup_exited_zero'
                           if item['exit_code'] == 0
                           else 'oneoff_one_expected_backup_exited_nonzero')
        else:
            oneoff_code = 'oneoff_one_other'
    return regular_code, oneoff_code


def diagnose(kind, proof=PROOF, call=command):
    try:
        operation, image, roles = context(kind, proof)
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return [f'M06_SERVICE_ROLE {role} regular_unavailable oneoff_unavailable'
                for role in ROLES]
    lines = []
    for role in ROLES:
        regular, oneoff = classify(role, operation, image, roles[role],
                                   set(roles.values()), call)
        lines.append(f'M06_SERVICE_ROLE {role} {regular} {oneoff}')
    return lines


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in {'disk', 'backup'}:
        raise SystemExit(2)
    print('\n'.join(diagnose(sys.argv[1])))
