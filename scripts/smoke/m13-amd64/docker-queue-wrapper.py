#!/usr/bin/python3
"""Disposable Docker gate: stop the target queue at its exact verification call."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


GATE = Path('/run/wayfindr-updater/m13-queue-gate')
REAL = Path('/usr/local/bin/wayfindr-m13-docker-original')
PREFIX = ('--host', 'unix:///var/run/docker.sock', '--config',
          '/etc/wayfindr-updater/docker')
CID = re.compile(r'[0-9a-f]{64}\Z')


def docker(*args):
    return subprocess.run([str(REAL), *PREFIX, *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          check=True, timeout=90)


def inspect(cid):
    value = json.loads(docker('inspect', cid).stdout)
    assert len(value) == 1 and value[0]['Id'] == cid
    return value[0]


def save(name, value):
    path = GATE / name
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600)
    with os.fdopen(fd, 'w') as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write('\n')


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def queue_verify(args, operation):
    return (len(args) == 16 and tuple(args[:4]) == PREFIX
            and args[4] == 'exec' and CID.fullmatch(args[5])
            and args[6:9] == ['php', 'artisan', 'wayfindr:managed-apply']
            and args[9:11] == [operation, '--action=verify']
            and args[11].startswith('--plan-id=')
            and args[12].startswith('--target-version=')
            and args[13].startswith('--commit=')
            and args[14].startswith('--binding=')
            and args[15] == '--json')


def main(args):
    assert REAL.is_file() and os.access(REAL, os.X_OK)
    parent = GATE.parent.lstat()
    directory = GATE.lstat()
    assert (stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.geteuid()
            and not parent.st_mode & 0o022
            and stat.S_ISDIR(directory.st_mode)
            and directory.st_uid == os.geteuid()
            and stat.S_IMODE(directory.st_mode) == 0o700)
    operation = (GATE / 'operation').read_text().strip()
    if not queue_verify(args, operation):
        os.execv(REAL, [str(REAL), *args])
    cid = args[5]
    before = inspect(cid)
    labels = before['Config']['Labels']
    if labels.get('io.wayfindr.managed-operation') != operation \
            or labels.get('com.docker.compose.service') != 'queue':
        os.execv(REAL, [str(REAL), *args])
    assert (labels.get('com.docker.compose.project') == 'wayfindr-self-hosting'
            and labels.get('com.docker.compose.oneoff', '').lower() == 'false'
            and before['Image'] == (GATE / 'target-image').read_text().strip()
            and cid != (GATE / 'source-queue').read_text().strip()
            and before['State']['Running'] is True)
    save('m13-queue-stop-intent.json',
         {'schema': 1, 'container_id': cid, 'target_image_verified': True,
          'observed_at': now()})
    docker('stop', '--time', '10', cid)
    stopped = inspect(cid)
    assert (stopped['Image'] == before['Image']
            and stopped['State']['Running'] is False
            and stopped['State']['OOMKilled'] is False
            and stopped['State']['ExitCode'] == 0)
    save('m13-queue-stopped.json',
         {'schema': 1, 'container_id': cid, 'running': False,
          'oom_killed': False, 'exit_code': 0, 'gate_synchronous': True,
          'stopped_at': now()})
    # The published helper receives the real Docker exec result. An exited
    # queue cannot provide its runtime receipt, so the helper must hold.
    os.execv(REAL, [str(REAL), *args])


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception:
        # This output stays in the guest's private updater log. The public
        # operation must fail closed if exact target-queue custody is lost.
        print('M13 queue gate refused verification.', file=sys.stderr)
        raise SystemExit(70)
