#!/usr/bin/env python3
"""Read-only, fixed-enum diagnosis after an M05 source-role check fails."""

import json
from pathlib import Path
import re
import subprocess


PROOF = Path('/var/tmp/wayfindr-m01-proof')
ROLES = {'web': 'frankenphp', 'queue': 'php', 'backup-queue': 'php',
         'scheduler': 'php', 'reverb': 'php'}
COMPOSE = ('docker', 'compose', '--env-file', '/opt/wayfindr/.env',
           '-f', '/opt/wayfindr/compose.yml')
CID = re.compile(r'[0-9a-f]{64}\Z')
IMAGE = re.compile(r'sha256:[0-9a-f]{64}\Z')


def invoke(*command):
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or len(result.stdout) > 1024:
        return None
    return result.stdout.strip()


def references(proof):
    try:
        source = json.loads((proof / 'source-image.json').read_text())
        before = json.loads((proof / 'source-roles-before.json').read_text())
        image = source['local_image_id']
        roles = before['roles']
        if (not isinstance(image, str) or not IMAGE.fullmatch(image)
                or before['source_local_image_id'] != image
                or not isinstance(roles, dict) or set(roles) != set(ROLES)
                or any(not isinstance(cid, str) or not CID.fullmatch(cid)
                       for cid in roles.values())):
            return None
        return image, roles
    except (OSError, ValueError, KeyError, TypeError):
        return None


def role_reason(role, image, before, call, read_comm):
    cid = call(*COMPOSE, 'ps', '-q', role)
    if cid is None:
        return 'compose_unavailable'
    if cid == '':
        return 'missing'
    if not CID.fullmatch(cid):
        return 'id_malformed'
    if cid != before[role]:
        return 'id_changed'
    state = call('docker', 'inspect', '--format',
                 '{{.Image}} {{.State.Running}} {{.State.Pid}}', cid)
    if state is None:
        return 'inspect_unavailable'
    fields = state.split()
    if len(fields) != 3 or not IMAGE.fullmatch(fields[0]) or fields[1] not in {'true', 'false'}:
        return 'inspect_invalid'
    if fields[0] != image:
        return 'image_mismatch'
    if fields[1] != 'true':
        return 'stopped'
    if not fields[2].isdigit() or int(fields[2]) <= 1:
        return 'pid_invalid'
    try:
        process = read_comm(int(fields[2]))
    except OSError:
        return 'process_unavailable'
    if process != ROLES[role]:
        return 'process_mismatch'
    return 'valid_running'


def diagnose(proof=PROOF, call=invoke, read_comm=None):
    if read_comm is None:
        read_comm = lambda pid: Path(f'/proc/{pid}/comm').read_text().strip()
    live = call('docker', 'info', '--format', '{{.LiveRestoreEnabled}}')
    live = {'true': 'enabled', 'false': 'disabled'}.get(live, 'unavailable' if live is None else 'invalid')
    lines = [f'M05_DOCKER_LIVE_RESTORE {live}']
    reference = references(proof)
    if reference is None:
        return lines + ['M05_ROLE_DIAG role=all reason=reference_unavailable']
    image, before = reference
    for role in ROLES:
        reason = role_reason(role, image, before, call, read_comm)
        lines.append(f'M05_ROLE_DIAG role={role} reason={reason}')
    return lines


if __name__ == '__main__':
    try:
        for line in diagnose():
            print(line, flush=True)
    except Exception:
        print('M05_ROLE_DIAG role=all reason=diagnostic_unavailable', flush=True)
