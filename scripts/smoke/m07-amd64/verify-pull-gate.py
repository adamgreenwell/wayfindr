#!/usr/bin/env python3
"""Fail before Start unless the published helper can see the M07 pull gate."""

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys


GATE = Path('/run/wayfindr-updater/m07-pull-gate')
DOCKER = Path('/usr/bin/docker')
ORIGINAL = Path('/usr/local/lib/wayfindr-updater/m07-docker-original')
WRAPPER = Path('/root/m07-amd64/docker-pull-wrapper.sh')
UNIT = 'wayfindr-updater.service'
EXPECTED = re.compile(rb'ghcr\.io/adamgreenwell/wayfindr@sha256:[0-9a-f]{64}\n\Z')
CODES = {
    'gate_directory', 'expected_ref', 'original_binary', 'helper_pid',
    'helper_expected_ref', 'helper_docker_wrapper', 'helper_original_binary',
    'helper_gate_writable', 'helper_original_exec', 'helper_wrapper_exec', 'probe_unavailable',
}


class GatePreflightError(Exception):
    def __init__(self, code):
        assert code in CODES
        self.code = code
        super().__init__(code)


def command(args):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=8, check=False)


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1_048_576), b''):
            value.update(chunk)
    return value.hexdigest()


def helper_pid():
    result = command(['systemctl', 'show', '--value', '--property', 'MainPID', UNIT])
    value = result.stdout.decode('ascii').strip() if result.returncode == 0 else ''
    if not value.isdecimal() or int(value) <= 1:
        raise GatePreflightError('helper_pid')
    return value


def helper_command(pid, *args):
    return command(['nsenter', '--target', pid, '--mount', '--root', '--', *args])


def helper_sha(pid, path, code):
    result = helper_command(pid, 'sha256sum', str(path))
    fields = result.stdout.decode('ascii').strip().split() if result.returncode == 0 else []
    if len(fields) != 2 or fields[1] != str(path) or not re.fullmatch(r'[0-9a-f]{64}', fields[0]):
        raise GatePreflightError(code)
    return fields[0]


def helper_docker_version(pid, path, code):
    # Match the published helper's root UID, group, empty capabilities and
    # Docker subprocess environment inside its actual mount namespace.
    result = helper_command(
        pid, '/usr/bin/setpriv', '--reuid=0', '--regid=1000', '--clear-groups',
        '--bounding-set=-all', '--inh-caps=-all', '--ambient-caps=-all',
        '--no-new-privs', '/usr/bin/env', '-i',
        'PATH=/usr/sbin:/usr/bin:/sbin:/bin', 'LANG=C.UTF-8', 'HOME=/nonexistent',
        'DOCKER_CONFIG=/etc/wayfindr-updater/docker',
        str(path), '--host', 'unix:///var/run/docker.sock', '--config',
        '/etc/wayfindr-updater/docker', '--version',
    )
    if result.returncode != 0 or not result.stdout.startswith(b'Docker version '):
        raise GatePreflightError(code)
    return result.stdout


def verify():
    if (not GATE.is_dir() or GATE.is_symlink() or GATE.stat().st_mode & 0o077
            or GATE.stat().st_uid != os.geteuid()):
        raise GatePreflightError('gate_directory')
    expected_path = GATE / 'expected-ref'
    expected = expected_path.read_bytes()
    if not EXPECTED.fullmatch(expected) or expected_path.is_symlink():
        raise GatePreflightError('expected_ref')
    original = ORIGINAL
    parent = original.parent
    if (not parent.is_dir() or parent.is_symlink() or parent.stat().st_uid != os.geteuid()
            or parent.stat().st_mode & 0o022 or not original.is_file()
            or original.is_symlink() or original.stat().st_uid != os.geteuid()
            or original.stat().st_mode & 0o777 != 0o500):
        raise GatePreflightError('original_binary')
    original_sha = digest(original)
    wrapper_sha = digest(WRAPPER)
    pid = helper_pid()
    result = helper_command(pid, 'cat', str(expected_path))
    if result.returncode != 0 or result.stdout != expected:
        raise GatePreflightError('helper_expected_ref')
    mode = helper_command(pid, 'stat', '-c', '%u:%g:%a', str(DOCKER))
    if mode.returncode != 0 or mode.stdout != b'0:0:500\n':
        raise GatePreflightError('helper_docker_wrapper')
    if helper_sha(pid, DOCKER, 'helper_docker_wrapper') != wrapper_sha:
        raise GatePreflightError('helper_docker_wrapper')
    if helper_sha(pid, original, 'helper_original_binary') != original_sha:
        raise GatePreflightError('helper_original_binary')
    if helper_command(pid, 'test', '-w', str(GATE)).returncode != 0:
        raise GatePreflightError('helper_gate_writable')
    original_version = helper_docker_version(pid, original, 'helper_original_exec')
    if helper_docker_version(pid, DOCKER, 'helper_wrapper_exec') != original_version:
        raise GatePreflightError('helper_wrapper_exec')
    if helper_pid() != pid:
        raise GatePreflightError('helper_pid')


if __name__ == '__main__':
    try:
        verify()
    except GatePreflightError as error:
        print(f'M07_GATE_PREFLIGHT {error.code}', file=sys.stderr)
        sys.exit(1)
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired):
        print('M07_GATE_PREFLIGHT probe_unavailable', file=sys.stderr)
        sys.exit(1)
