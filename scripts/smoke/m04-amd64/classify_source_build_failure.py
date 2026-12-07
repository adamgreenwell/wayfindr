#!/usr/bin/env python3
"""Report bounded source-build Reverb startup diagnostics without raw logs."""

import json
import re
import subprocess
import sys

IMAGE = 'wayfindr-local:m04-source'
EXPECTED_COMMAND = ['php', 'artisan', 'reverb:start', '--host=0.0.0.0', '--port=8080']
CONTAINER_ID = re.compile(r'[a-f0-9]{64}\Z')
DENIAL = re.compile(r'(?:permission denied|operation not permitted)\b', re.IGNORECASE)
COMPOSE = (
    'docker', 'compose', '--env-file', '/opt/wayfindr/.env',
    '-f', '/opt/wayfindr/compose.yml',
)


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
        target = permission_target(message)
        if target == 'storage':
            return 'storage_permission'
        if (target in {'entrypoint', 'env_interpreter', 'bash_interpreter',
                       'web_binary', 'php_binary', 'artisan'} or 'exec:' in value):
            return 'exec_permission'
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
    """Map the denied operand to a fixed public category, never its path."""
    saw_denial = False
    for line in message.splitlines():
        match = DENIAL.search(line)
        if not match:
            continue
        saw_denial = True
        # Bash may say "entrypoint: line N: exec: php: cannot execute:
        # Permission denied". Strip the explanation, then use only the last
        # colon-delimited operand, never the shell/entrypoint prefix.
        prefix = line[:match.start()].rstrip()
        if not prefix.endswith(':'):
            continue
        segments = [part.strip() for part in prefix[:-1].split(':') if part.strip()]
        if segments and segments[-1].lower() == 'cannot execute':
            segments.pop()
        if not segments:
            continue
        tokens = segments[-1].split()
        if not tokens:
            continue
        operand = tokens[-1]
        operand = operand.strip('"\'').lower()
        name = operand.rsplit('/', 1)[-1]
        if ('/storage/' in operand or operand.startswith('storage/')
                or '/bootstrap/cache' in operand):
            return 'storage'
        if name == 'wayfindr-entrypoint':
            return 'entrypoint'
        if name == 'env':
            return 'env_interpreter'
        if name in {'bash', 'sh'}:
            return 'bash_interpreter'
        if name == 'frankenphp':
            return 'web_binary'
        if name == 'artisan':
            return 'artisan'
        if name == 'php':
            return 'php_binary'
    return 'other' if saw_denial else 'none'


def probe_result(result):
    if result is None:
        return 'unavailable'
    return 'passed' if result.returncode == 0 else 'failed'


def probe_exit(result):
    """Keep Docker's exit status useful without exporting its raw output."""
    if result is None:
        return 'unavailable'
    return {
        0: 'zero', 1: 'one', 126: 'exec_denied', 127: 'missing_command',
    }.get(result.returncode, 'other')


def storage_checks(result):
    """Accept only the three fixed booleans printed by the read-only PHP probe."""
    unavailable = {key: 'unavailable' for key in (
        'storage_root', 'framework_cache', 'bootstrap_cache',
    )}
    if result is None or len(result.stdout) > 256:
        return unavailable
    try:
        value = json.loads(result.stdout)
    except (TypeError, ValueError):
        return unavailable
    if not isinstance(value, dict) or set(value) != set(unavailable):
        return unavailable
    if any(type(item) is not bool for item in value.values()):
        return unavailable
    return {key: 'writable' if value[key] else 'not_writable'
            for key in unavailable}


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
        'image_entrypoint_probe': 'unavailable',
        'image_entrypoint_exit': 'unavailable',
        'image_entrypoint_error_class': 'unavailable',
        'env_interpreter_probe': 'unavailable',
        'bash_entrypoint_probe': 'unavailable',
        'bash_probe': 'unavailable',
        'mounted_storage_probe': 'unavailable',
        'mounted_storage_exit': 'unavailable',
        'mounted_storage_error_class': 'unavailable',
        'mounted_storage_checks': storage_checks(None),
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
        # This uses only the image's disposable filesystem. The live Compose
        # volume is never attached to an entrypoint that can mkdir in storage.
        entrypoint = run(
            'docker', 'run', '--rm', '--pull', 'never',
            '--env', 'WAYFINDR_AUTO_MIGRATE=0', IMAGE, '/usr/bin/true',
            timeout=20,
        )
        receipt['image_entrypoint_probe'] = probe_result(entrypoint)
        receipt['image_entrypoint_exit'] = probe_exit(entrypoint)
        if entrypoint is not None:
            receipt['image_entrypoint_error_class'] = classify(
                entrypoint.stdout + entrypoint.stderr)
        # Both probes use only the image's disposable filesystem. Running the
        # script with bash bypasses its shebang, separating script-body failure
        # from an execve/interpreter failure without touching the live volume.
        receipt['env_interpreter_probe'] = probe_result(run(
            'docker', 'run', '--rm', '--pull', 'never',
            '--entrypoint', '/usr/bin/env', IMAGE, 'bash', '-c', 'exit 0',
            timeout=20,
        ))
        receipt['bash_entrypoint_probe'] = probe_result(run(
            'docker', 'run', '--rm', '--pull', 'never',
            '--env', 'WAYFINDR_AUTO_MIGRATE=0', '--entrypoint', 'bash',
            IMAGE, '/usr/local/bin/wayfindr-entrypoint', '/usr/bin/true',
            timeout=20,
        ))
        receipt['bash_probe'] = probe_result(run(
            'docker', 'run', '--rm', '--pull', 'never', '--entrypoint', 'bash',
            IMAGE, '-c', 'exit 0', timeout=20,
        ))
        mounted = run(
            *COMPOSE, 'run', '--rm', '--no-deps', '-T',
            '--entrypoint', 'php', 'reverb', '-r',
            '$checks = ['
            '"storage_root" => is_dir("/app/apps/server/storage") && '
            'is_writable("/app/apps/server/storage"), '
            '"framework_cache" => is_writable("/app/apps/server/storage/framework/cache"), '
            '"bootstrap_cache" => is_writable("/app/apps/server/bootstrap/cache")]; '
            'echo json_encode($checks, JSON_THROW_ON_ERROR); '
            'exit(in_array(false, $checks, true) ? 1 : 0);',
            timeout=30,
        )
        receipt['mounted_storage_probe'] = probe_result(mounted)
        receipt['mounted_storage_exit'] = probe_exit(mounted)
        receipt['mounted_storage_checks'] = storage_checks(mounted)
        if mounted is not None:
            receipt['mounted_storage_error_class'] = classify(
                mounted.stdout + mounted.stderr)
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
