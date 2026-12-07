#!/usr/bin/env python3
"""Emit only fixed codes when the disposable source never observes its pull."""

import hashlib
import json
from pathlib import Path
import re
import subprocess


PROOF = Path('/var/tmp/wayfindr-m01-proof')
GATE = Path('/run/wayfindr-updater/m07-pull-gate')
DOCKER = Path('/usr/bin/docker')
ORIGINAL = Path('/usr/local/lib/wayfindr-updater/m07-docker-original')
WRAPPER = Path('/root/m07-amd64/docker-pull-wrapper.sh')
OPERATION = PROOF / 'operator/operation-id.txt'
HELPER = '/usr/local/bin/wayfindr-updater'
UNIT = 'wayfindr-updater.service'
HEX = re.compile(r'[0-9a-f]{64}\Z')
UUID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\Z')
DOCKER_STATES = {'wrapper', 'original', 'other', 'unmounted', 'unavailable'}
GATE_STATES = {'visible', 'hidden', 'unavailable'}
PHASES = {'downloading', 'succeeded', 'failed_safe', 'blocked', 'other', 'unavailable'}
CHECKPOINTS = {'target_download_intent', 'serving_verified', 'other', 'unavailable'}
ERRORS = {'none', 'download_failed', 'source_changed', 'other', 'unavailable'}


def sha(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1_048_576), b''):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def classify_docker(actual: str | None, wrapper: str | None,
                    original: str | None, *, mounted: bool = True) -> str:
    if not mounted:
        return 'unmounted'
    if actual is None or wrapper is None or original is None:
        return 'unavailable'
    if not all(HEX.fullmatch(value) for value in (actual, wrapper, original)):
        return 'unavailable'
    if actual == wrapper:
        return 'wrapper'
    if actual == original:
        return 'original'
    return 'other'


def bounded_status(value: object) -> tuple[str, str, str]:
    if not isinstance(value, dict) or not isinstance(value.get('operation'), dict):
        return 'unavailable', 'unavailable', 'unavailable'
    operation = value['operation']
    phase = operation.get('phase')
    checkpoint = operation.get('checkpoint')
    error = operation.get('error')
    phase = phase if isinstance(phase, str) and phase in PHASES - {'other', 'unavailable'} else 'other'
    checkpoint = (checkpoint if isinstance(checkpoint, str)
                  and checkpoint in CHECKPOINTS - {'other', 'unavailable'} else 'other')
    error = ('none' if error is None else error if isinstance(error, str)
             and error in ERRORS - {'none', 'other', 'unavailable'} else 'other')
    return phase, checkpoint, error


def marker(*, observed: str, host_docker: str, helper_docker: str,
           helper_gate: str, phase: str, checkpoint: str, error: str) -> str:
    if (observed not in {'present', 'absent'} or host_docker not in DOCKER_STATES
            or helper_docker not in DOCKER_STATES or helper_gate not in GATE_STATES
            or phase not in PHASES or checkpoint not in CHECKPOINTS or error not in ERRORS):
        raise ValueError('M07 diagnostic code is invalid')
    return ('M07_PULL_GATE_DIAG observed=' + observed + ' host_docker=' + host_docker
            + ' helper_docker=' + helper_docker + ' helper_gate=' + helper_gate
            + ' phase=' + phase + ' checkpoint=' + checkpoint + ' error=' + error)


def command(argv: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=8, check=False)


def helper_pid() -> str | None:
    try:
        result = command(['systemctl', 'show', '--value', '--property', 'MainPID', UNIT])
        value = result.stdout.decode('ascii').strip()
        return value if result.returncode == 0 and value.isdecimal() and int(value) > 1 else None
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None


def helper_probe(pid: str, argv: list[str]) -> subprocess.CompletedProcess | None:
    try:
        return command(['nsenter', '--target', pid, '--mount', '--root', '--', *argv])
    except (OSError, subprocess.TimeoutExpired):
        return None


def collect() -> str:
    wrapper_sha = sha(WRAPPER)
    original_sha = sha(ORIGINAL)
    host_mount = command(['mountpoint', '-q', str(DOCKER)]).returncode == 0
    host_docker = classify_docker(sha(DOCKER), wrapper_sha, original_sha,
                                    mounted=host_mount)
    helper_docker = 'unavailable'
    helper_gate = 'unavailable'
    pid = helper_pid()
    if pid is not None:
        result = helper_probe(pid, ['sha256sum', str(DOCKER)])
        if result is not None and result.returncode == 0:
            fields = result.stdout.decode('ascii', errors='ignore').strip().split()
            actual = fields[0] if len(fields) == 2 and fields[1] == str(DOCKER) else None
            helper_docker = classify_docker(actual, wrapper_sha, original_sha)
        result = helper_probe(pid, ['test', '-s', str(GATE / 'expected-ref')])
        if result is not None:
            helper_gate = ('visible' if result.returncode == 0 else
                           'hidden' if result.returncode == 1 else 'unavailable')
    phase = checkpoint = error = 'unavailable'
    try:
        operation = OPERATION.read_text().strip()
        if UUID.fullmatch(operation):
            result = command([HELPER, 'status', '--operation', operation, '--json'])
            if result.returncode == 0 and len(result.stdout) <= 65536:
                phase, checkpoint, error = bounded_status(json.loads(result.stdout))
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired):
        pass
    return marker(observed='present' if (GATE / 'observed-ref').is_file() else 'absent',
                  host_docker=host_docker, helper_docker=helper_docker,
                  helper_gate=helper_gate, phase=phase, checkpoint=checkpoint,
                  error=error)


if __name__ == '__main__':
    try:
        print(collect())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        print(marker(observed='absent', host_docker='unavailable',
                     helper_docker='unavailable', helper_gate='unavailable',
                     phase='unavailable', checkpoint='unavailable', error='unavailable'))
