#!/usr/bin/env python3
"""Observe one failed M05 containerd pull Plan without replaying it."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

import plan_failure_custody as guard


PROOF = Path('/var/tmp/wayfindr-m01-proof')
PROXY = Path('/etc/systemd/system/docker.service.d/wayfindr-m05-proxy.conf')
PROC = Path('/proc')
SOURCE_INDEX = 'sha256:d7e7903b0cbfcc6e7f5c29f72cd673e73baca136c4940c049083f7aa6e2c2840'
SOURCE_COMMIT = '4b9c621da22c8528173fb585d324ba4afd958f19'
TARGET = 'v1.7.1'
HELPER_VERSION = '0.11.0'
PROCESSES = dict.fromkeys(guard.APP_ROLES, 'php') | {'web': 'frankenphp'}
MARKER = 'M05_PULL_PLAN_PROBE '
PROBE_LINE = re.compile(MARKER + guard.PROBE_FIELD + r'\Z')
CUSTODY_ERRORS = (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired)


def read_receipt(name):
    return json.loads((PROOF / name).read_bytes(), object_pairs_hook=guard.unique_object)


def custody(operation):
    state = guard.custody(operation, SOURCE_INDEX, expected_helper_version=HELPER_VERSION)
    generation, _, _, roles, _ = state
    role_ids = {role: fields[0] for role, fields in roles.items()}
    source = read_receipt('source-image.json')
    original = read_receipt('source-roles-before.json')
    metadata = read_receipt('metadata-refusal.json')
    metadata_op = metadata['operation']
    if (source['store'] != 'containerd' or source['platform'] != 'linux/amd64'
            or source['revision'] != SOURCE_COMMIT
            or source['index_digest'] != SOURCE_INDEX or source['local_image_id'] != SOURCE_INDEX
            or original['stage'] != 'before' or original['source_local_image_id'] != SOURCE_INDEX
            or original['roles'] != role_ids or set(role_ids) != set(guard.APP_ROLES)
            or metadata['kind'] != 'metadata_failure' or metadata['helper_version'] != HELPER_VERSION
            or metadata['generation'] != generation or metadata['source_role_ids'] != role_ids
            or metadata['source_serving_verified'] is not True
            or metadata_op['operation_id'] == operation['operation_id']
            or metadata_op['requested_tag'] != TARGET
            or (metadata_op['phase'], metadata_op['checkpoint'], metadata_op['error'])
               != ('blocked', 'prepare_started', 'prepare_failed')
            or metadata_op['mutation_started'] is not False):
        raise ValueError('source_custody_unverified')

    records = json.loads(guard.read_output((*guard.DOCKER, 'inspect', *role_ids.values())),
                         object_pairs_hook=guard.unique_object)
    containers = {item['Id']: item for item in records}
    if len(records) != len(role_ids) or set(containers) != set(role_ids.values()):
        raise ValueError('serving_roles_unverified')
    pids = {}
    for role, cid in role_ids.items():
        item = containers[cid]
        runtime = item['State']
        pid = runtime['Pid']
        if (item['Image'] != SOURCE_INDEX or runtime['Running'] is not True
                or type(pid) is not int or pid <= 1
                or (PROC / str(pid) / 'comm').read_text().strip() != PROCESSES[role]):
            raise ValueError('serving_roles_unverified')
        pids[role] = pid

    hosts = (PROOF / 'm05-web-hosts-private').read_bytes()
    if not hosts or guard.read_output((*guard.DOCKER, 'exec', role_ids['web'], 'cat', '/etc/hosts')) != hosts:
        raise ValueError('metadata_fault_not_cleared')
    environment = guard.read_output(('systemctl', 'show', 'docker.service', '--property=Environment', '--value'))
    if PROXY.exists() or PROXY.is_symlink() or b'127.0.0.1:9' in environment:
        raise ValueError('pull_fault_already_enabled')
    return state, pids, hosts, environment


def diagnose(operation, target, source_index):
    if (not guard.failed_before_start(operation) or os.geteuid() != 0
            or target != TARGET or operation.get('release_tag') != TARGET
            or source_index != SOURCE_INDEX or operation.get('executor_version') != HELPER_VERSION
            or not isinstance(operation.get('operation_id'), str)
            or not guard.UUID.fullmatch(operation['operation_id'])):
        return None
    try:
        if guard.STORE.read_text().strip() != 'containerd':
            return None
        before = custody(operation)
    except CUSTODY_ERRORS:
        return 'skipped/unknown/unknown/custody_unverified'

    try:
        code, raw = guard.command((*guard.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                                   'wayfindr:update-plan', '--ref=' + TARGET, '--json'), 90)
        observed = guard.classify(code, raw)
    except subprocess.TimeoutExpired:
        observed = 'timeout/unknown/unknown/other'
    except OSError:
        observed = 'other/unknown/unknown/other'

    try:
        unchanged = custody(operation) == before
    except CUSTODY_ERRORS:
        unchanged = False
    return observed if unchanged else 'unverified/unknown/unknown/custody_changed'


def filter_log(path):
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 8192))
        lines = source.read().decode('utf-8', errors='replace').splitlines()
    return next((line for line in reversed(lines) if PROBE_LINE.fullmatch(line)), None)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != 'filter':
        raise SystemExit(2)
    marker = filter_log(Path(sys.argv[2]))
    if marker is not None:
        print(marker)
