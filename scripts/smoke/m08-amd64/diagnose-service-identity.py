#!/usr/bin/env python3
"""Bounded, read-only role diagnostics after the published observer refuses.

The published observer remains the authority. This helper reports only fixed
role/status tokens; Docker output, identifiers, digests and labels stay private.
"""

import json
import re
import subprocess


DOCKER = ['/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
          '--config', '/etc/wayfindr-updater/docker']
COMPOSE = DOCKER + ['compose', '--project-name', 'wayfindr-self-hosting',
                    '--env-file', '/opt/wayfindr/.env',
                    '-f', '/opt/wayfindr/compose.yml',
                    '-f', '/opt/wayfindr/compose.updater.yml']
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
SAFE_ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LANG': 'C'}
IDENTIFIER = re.compile(r'[0-9a-f]{64}')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')


def capture(command):
    try:
        result = subprocess.run(command, env=SAFE_ENV, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=15, check=False)
        if result.returncode or len(result.stdout) > 4096:
            return None
        return result.stdout.decode('utf-8')
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None


def classify(role):
    output = capture(COMPOSE + ['ps', '--all', '--quiet', '--no-trunc', role])
    if output is None:
        return 'compose_unavailable'
    identifiers = [line.strip() for line in output.splitlines() if line.strip()]
    if not identifiers:
        return 'missing'
    if len(identifiers) != 1:
        return 'multiple'
    identifier = identifiers[0]
    if not IDENTIFIER.fullmatch(identifier):
        return 'id_malformed'
    raw = capture(DOCKER + ['inspect', '--format',
        '{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"project":{{json (index .Config.Labels "com.docker.compose.project")}},"service":{{json (index .Config.Labels "com.docker.compose.service")}}}', identifier])
    if raw is None:
        return 'inspect_unavailable'
    try:
        record = json.loads(raw)
    except ValueError:
        return 'inspect_invalid'
    if not isinstance(record, dict) or set(record) != {'id', 'image', 'running', 'project', 'service'}:
        return 'inspect_invalid'
    if record['id'] != identifier:
        return 'id_mismatch'
    if record['project'] != 'wayfindr-self-hosting':
        return 'project_mismatch'
    if record['service'] != role:
        return 'service_mismatch'
    if type(record['running']) is not bool:
        return 'running_invalid'
    if not isinstance(record['image'], str) or not DIGEST.fullmatch(record['image']):
        return 'image_invalid'
    return 'valid_running' if record['running'] else 'valid_stopped'


if __name__ == '__main__':
    for role in ROLES:
        print(f'M08_SERVICE_ROLE {role} {classify(role)}')
