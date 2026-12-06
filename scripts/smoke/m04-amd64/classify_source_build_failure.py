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


def permission_target(message):
    """Map a denied executable to a fixed public category, never its path."""
    saw_denial = False
    for line in message.lower().splitlines():
        if 'permission denied' not in line and 'operation not permitted' not in line:
            continue
        saw_denial = True
        if 'wayfindr-entrypoint' in line:
            return 'entrypoint'
        if '/usr/bin/env' in line or 'env: bash' in line:
            return 'env_interpreter'
        if '/bin/bash' in line or 'bash:' in line:
            return 'bash_interpreter'
        if 'frankenphp' in line:
            return 'web_binary'
        if 'artisan' in line:
            return 'artisan'
        if 'php' in line:
            return 'php_binary'
    return 'other' if saw_denial else 'none'


def probe_result(result):
    if result is None:
        return 'unavailable'
    return 'passed' if result.returncode == 0 else 'failed'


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
        'reverb_permission_target': 'unavailable',
        'web_log_class': 'unavailable',
        'web_permission_target': 'unavailable',
        'php_probe': 'unavailable',
        'entrypoint_executable': 'unavailable',
        'entrypoint_probe': 'unavailable',
        'bash_probe': 'unavailable',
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
        mode = run(
            'docker', 'run', '--rm', '--pull', 'never', '--entrypoint', 'php',
            IMAGE, '-r',
            'exit(is_executable("/usr/local/bin/wayfindr-entrypoint") ? 0 : 1);',
            timeout=20,
        )
        if mode is not None:
            receipt['entrypoint_executable'] = (
                'yes' if mode.returncode == 0 else
                'no' if mode.returncode == 1 else 'unavailable'
            )
        receipt['entrypoint_probe'] = probe_result(run(
            'docker', 'run', '--rm', '--pull', 'never', IMAGE, '/usr/bin/true',
            timeout=20,
        ))
        receipt['bash_probe'] = probe_result(run(
            'docker', 'run', '--rm', '--pull', 'never', '--entrypoint', 'bash',
            IMAGE, '-c', 'exit 0', timeout=20,
        ))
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
        output = logs.stdout + logs.stderr
        receipt['reverb_log_class'] = classify(output)
        receipt['reverb_permission_target'] = permission_target(output)
    web = run(
        'docker', 'ps', '-aq', '--no-trunc',
        '--filter', 'label=com.docker.compose.project=wayfindr-self-hosting',
        '--filter', 'label=com.docker.compose.service=web',
    )
    if web is not None and web.returncode == 0:
        web_ids = web.stdout.splitlines()
        if len(web_ids) == 1 and CONTAINER_ID.fullmatch(web_ids[0]):
            web_logs = run('docker', 'logs', '--tail', '100', web_ids[0])
            if web_logs is not None:
                output = web_logs.stdout + web_logs.stderr
                receipt['web_log_class'] = classify(output)
                receipt['web_permission_target'] = permission_target(output)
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
