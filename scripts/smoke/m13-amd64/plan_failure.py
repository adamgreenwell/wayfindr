"""Classify one failed M13 or M14 Plan without replaying its operation.

This intentionally mirrors the M10 custody fence. A diagnostic is only
permitted for an unstarted, terminal preparation failure on the published
v1.7.1 to v1.7.2 pair; its output is a fixed code, not CLI contents.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryFile
from typing import Literal

INSTALL = Path('/opt/wayfindr')
STORE = Path('/root/m01-amd64/store')
UPDATER = '/usr/local/bin/wayfindr-updater'
DOCKER = ('/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
          '--config', '/etc/wayfindr-updater/docker')
COMPOSE = (*DOCKER, 'compose', '--project-name', 'wayfindr-self-hosting',
           '--project-directory', str(INSTALL), '--env-file', str(INSTALL / '.env'),
           '-f', str(INSTALL / 'compose.yml'))
CONFIG_FILES = (INSTALL / '.env', INSTALL / 'compose.yml', INSTALL / 'compose.updater.yml',
                INSTALL / '.updater-enrolled', Path('/etc/wayfindr-updater/installation.json'),
                Path('/etc/wayfindr-updater/credential.json'))
APP_ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
SAFE_ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent',
            'DOCKER_CONFIG': '/etc/wayfindr-updater/docker'}
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z')
HEX = re.compile(r'[0-9a-f]{64}\Z')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}\Z')
MAX_OUTPUT = 2_000_000
BLOCKED_STATUSES = ('blocked', 'identity_conflict', 'identity_unknown',
                    'downgrade_refused', 'requirements_outstanding')
SUCCESS_STATUSES = ('update_available', 'up_to_date')
REFUSALS = ('assessment_failed', 'metadata_rate_limited', 'metadata_unavailable',
            'metadata_forbidden', 'metadata_missing', 'metadata_http_error', 'metadata_too_large',
            'malformed_release', 'malformed_manifest', 'malformed_digest', 'malformed_history',
            'release_history_incomplete', 'identity_mismatch',
            'helper_disabled', 'helper_unavailable', 'helper_response_invalid',
            'authentication_failed', 'configuration_changed', 'operation_busy')
PROBE_FIELD = (r'(0|1|78|other|timeout|skipped|unverified)/(1|unknown)/('
               + '|'.join((*SUCCESS_STATUSES, *BLOCKED_STATUSES, 'failed', 'unknown')) + ')/('
               + '|'.join((*REFUSALS, 'none', 'other', 'custody_unverified', 'custody_changed')) + ')')
PROBE_LINE = re.compile(r'M01_PLAN_PROBE ' + PROBE_FIELD + r'\Z')

FAILED_STATE = {'phase': 'blocked', 'checkpoint': 'prepare_started', 'error': 'prepare_failed',
                'mutation_started': False, 'plan_id': None, 'source': None, 'target': None}


def failed_before_start(operation):
    if not isinstance(operation, dict):
        return False
    operator = operation.get('operator')
    return (isinstance(operator, dict) and 'start' in operator and operator['start'] is None
            and FAILED_STATE.keys() <= operation.keys() and operation['mutation_started'] is False
            and all(operation[key] == value for key, value in FAILED_STATE.items()))


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate_json_key')
        value[key] = item
    return value


def classify(code, raw):
    exit_code = str(code) if code in {0, 1, 78} else 'other'
    try:
        value = json.loads(raw, object_pairs_hook=unique_object) if len(raw) <= MAX_OUTPUT else None
    except (ValueError, RecursionError):
        value = None
    if not isinstance(value, dict) or type(value.get('schema')) is not int or value['schema'] != 1:
        return f'{exit_code}/unknown/unknown/other'
    status = value.get('status')
    if code == 1 and status == 'failed' and value.keys() == {'schema', 'status', 'reason'}:
        reason = value['reason']
        return f'1/1/failed/{reason if reason in REFUSALS else "other"}'
    if (code == 0 and status in SUCCESS_STATUSES) or (code == 78 and status in BLOCKED_STATUSES):
        if isinstance(value.get('plan_id'), str) and HEX.fullmatch(value['plan_id']):
            return f'{exit_code}/1/{status}/none'
    return f'{exit_code}/1/unknown/other'


def command(args, timeout):
    # Keep even private source configuration and the planner's stderr out of
    # the nested operator log. Only the diagnostic tuple can be returned.
    with TemporaryFile() as output:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=output,
                                stderr=subprocess.DEVNULL, env=SAFE_ENV, timeout=timeout)
        output.seek(0)
        return result.returncode, output.read(MAX_OUTPUT + 1)


def read_output(args, timeout=15):
    code, raw = command(args, timeout)
    if code or len(raw) > MAX_OUTPUT:
        raise ValueError('observation_unavailable')
    return raw


def custody(operation, source_image_id, *,
            expected_helper_version: Literal['0.11.0', '0.11.1'] = '0.11.1'):
    if expected_helper_version not in ('0.11.0', '0.11.1'):
        raise ValueError('operation_custody_unverified')
    current = json.loads(read_output((UPDATER, 'status', '--operation', operation['operation_id'], '--json')))
    marker = (INSTALL / '.updater-enrolled').read_text().strip()
    binding = ('operation_id', 'request_id', 'release_tag', 'revision', 'executor_generation')
    if expected_helper_version == '0.11.0':
        binding += ('executor_version',)
        if operation.get('executor_version') != expected_helper_version:
            raise ValueError('operation_custody_unverified')
    if (current['active_operation'] is not None or current['helper_version'] != expected_helper_version
            or current['installation_id'] != marker or not UUID.fullmatch(marker)
            or current['generation'] != operation['executor_generation']
            or not failed_before_start(current['operation'])
            or any(current['operation'][key] != operation[key] for key in binding)):
        raise ValueError('operation_custody_unverified')
    ids = read_output((*COMPOSE, 'ps', '--status', 'running', '--no-trunc', '--quiet', *APP_ROLES)).decode('ascii').splitlines()
    if len(set(ids)) != len(APP_ROLES) or len(ids) != len(APP_ROLES) or not all(HEX.fullmatch(i) for i in ids):
        raise ValueError('serving_roles_unverified')
    roles = {}
    containers = json.loads(read_output((*DOCKER, 'inspect', *ids)))
    for item in containers:
        labels, state = item['Config']['Labels'], item['State']
        role = labels['com.docker.compose.service']
        if (role not in APP_ROLES or role in roles or item['Id'] not in ids
                or labels['com.docker.compose.project'] != 'wayfindr-self-hosting'
                or labels['com.docker.compose.oneoff'].lower() != 'false'
                or item['Image'] != source_image_id or state['Running'] is not True):
            raise ValueError('serving_roles_unverified')
        roles[role] = (item['Id'], item['Image'], state['StartedAt'], item['RestartCount'])
    if set(roles) != set(APP_ROLES):
        raise ValueError('serving_roles_unverified')
    files = tuple(hashlib.sha256(path.read_bytes()).digest() for path in CONFIG_FILES)
    # The helper's periodic heartbeat is allowed to move without journal changes.
    return current['generation'], current['revision'], current['operation'], roles, files


def diagnose(operation, target, source_image_id, *, expected_store='classic'):
    """Classify a subsequent CLI observation without changing the failed Plan."""
    if not failed_before_start(operation) or os.geteuid() != 0:
        return None
    operation_id = operation.get('operation_id')
    if (target != 'v1.7.2' or operation.get('release_tag') != target
            or not isinstance(operation_id, str) or not UUID.fullmatch(operation_id)
            or not isinstance(source_image_id, str) or not DIGEST.fullmatch(source_image_id)
            or expected_store not in {'classic', 'containerd'}):
        return None
    # Unknown custody never grants permission to run even this read-only command.
    try:
        if STORE.read_text().strip() != expected_store:
            return None
        before = custody(operation, source_image_id)
    except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired):
        return 'skipped/unknown/unknown/custody_unverified'

    try:
        # Match the published helper's fixed command and clean environment.
        code, raw = command((*COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                             'wayfindr:update-plan', '--ref=' + target, '--json'), 90)
        observed = classify(code, raw)
    except subprocess.TimeoutExpired:
        observed = 'timeout/unknown/unknown/other'
    except OSError:
        observed = 'other/unknown/unknown/other'

    try:
        unchanged = custody(operation, source_image_id) == before
    except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired):
        unchanged = False
    if not unchanged:
        return 'unverified/unknown/unknown/custody_changed'
    return observed


def filter_log(path, marker='M13_PLAN_PROBE'):
    """Project only the last allowlisted diagnostic from a private log."""
    if marker not in {'M13_PLAN_PROBE', 'M14_PLAN_PROBE'}:
        raise ValueError('invalid_public_marker')
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 8192))
        lines = source.read().decode('utf-8', errors='replace').splitlines()
    for line in reversed(lines):
        if PROBE_LINE.fullmatch(line):
            return marker + ' ' + line.removeprefix('M01_PLAN_PROBE ')
    return None


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in {'filter', 'filter-m14'}:
        raise SystemExit(2)
    marker = filter_log(Path(sys.argv[2]), 'M14_PLAN_PROBE' if sys.argv[1] == 'filter-m14'
                        else 'M13_PLAN_PROBE')
    if marker is not None:
        print(marker)
