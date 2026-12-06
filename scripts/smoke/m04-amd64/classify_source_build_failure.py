#!/usr/bin/env python3
"""Report bounded source-build Reverb startup diagnostics without raw logs."""

import json
import re
import subprocess
import sys

IMAGE = 'wayfindr-local:m04-source'
EXPECTED_COMMAND = ['php', 'artisan', 'reverb:start', '--host=0.0.0.0', '--port=8080']
CONTAINER_ID = re.compile(r'[a-f0-9]{64}\Z')


def run(*args, timeout=10):
    try:
        return subprocess.run(
            args, capture_output=True, text=True, errors='replace', timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def classify(message):
    """Only fixed categories can cross the private guest log boundary."""
    value = message.lower()
    if not value.strip():
        return 'empty'
    if 'exec format error' in value:
        return 'exec_format'
    if ('permission denied' in value or 'operation not permitted' in value):
        if 'exec:' in value or 'entrypoint' in value:
            return 'exec_permission'
        if '/storage/' in value or '/bootstrap/cache' in value:
            return 'storage_permission'
        return 'permission'
    if ('no such file or directory' in value or 'not found' in value):
        if 'entrypoint' in value or 'exec:' in value:
            return 'missing_executable'
        return 'missing_file'
    if ('sqlstate' in value or 'connection refused' in value
            or 'could not connect' in value):
        return 'dependency'
    if ('fatal error' in value or 'exception' in value
            or 'in connection.php line' in value):
        return 'application_error'
    return 'other'


def inspect_one(target):
    result = run('docker', 'inspect', target)
    if result is None or result.returncode != 0:
        return None
    try:
        records = json.loads(result.stdout)
    except (ValueError, TypeError):
        return None
    return records[0] if isinstance(records, list) and len(records) == 1 else None


def report():
    receipt = {
        'schema': 1,
        'container': 'unavailable',
        'container_image_matches_built': None,
        'entrypoint_matches': None,
        'command_matches': None,
        'image_architecture': 'unavailable',
        'state_error_class': 'unavailable',
        'reverb_log_class': 'unavailable',
        'php_probe': 'unavailable',
    }
    ids = run(
        'docker', 'ps', '-aq', '--no-trunc',
        '--filter', 'label=com.docker.compose.project=wayfindr-self-hosting',
        '--filter', 'label=com.docker.compose.service=reverb',
    )
    if ids is None or ids.returncode != 0:
        return receipt
    candidates = ids.stdout.splitlines()
    if len(candidates) != 1 or not CONTAINER_ID.fullmatch(candidates[0]):
        receipt['container'] = 'missing' if not candidates else 'ambiguous'
        return receipt
    receipt['container'] = 'found'

    image = inspect_one(IMAGE)
    container = inspect_one(candidates[0])
    if image is not None:
        receipt['image_architecture'] = (
            'amd64' if image.get('Architecture') == 'amd64' else 'other'
        )
        probe = run(
            'docker', 'run', '--rm', '--pull', 'never', '--entrypoint', 'php',
            IMAGE, '-v', timeout=20,
        )
        receipt['php_probe'] = (
            'passed' if probe is not None and probe.returncode == 0 else 'failed'
        )
    if container is None:
        return receipt

    config = container.get('Config') or {}
    state = container.get('State') or {}
    receipt['container_image_matches_built'] = (
        container.get('Image') == image.get('Id') if image is not None else None
    )
    receipt['entrypoint_matches'] = (
        config.get('Entrypoint') == ['wayfindr-entrypoint']
    )
    receipt['command_matches'] = config.get('Cmd') == EXPECTED_COMMAND
    receipt['state_error_class'] = classify(str(state.get('Error') or ''))
    logs = run('docker', 'logs', '--tail', '100', candidates[0])
    if logs is not None:
        receipt['reverb_log_class'] = classify(logs.stdout + logs.stderr)
    return receipt


def bounded_report():
    try:
        return report()
    except Exception:
        # Unexpected Docker/JSON data must never spill a private value.
        return {'schema': 1, 'diagnostic': 'unavailable'}


if __name__ == '__main__':
    print(
        'M04_SOURCE_BUILD_REVERB_DIAG ' + json.dumps(bounded_report(), sort_keys=True),
        file=sys.stderr,
    )
