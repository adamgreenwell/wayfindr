#!/usr/bin/env python3
"""Bind all five source services and their live processes before M08 Start."""

import json
from pathlib import Path
import subprocess


proof = Path('/var/tmp/wayfindr-m01-proof')
source = json.loads((proof / 'source-image.json').read_text())
expected = source['local_image_id']
processes = {'web': 'frankenphp', 'queue': 'php', 'backup-queue': 'php',
             'scheduler': 'php', 'reverb': 'php'}
compose = ('docker', 'compose', '--env-file', '/opt/wayfindr/.env',
           '-f', '/opt/wayfindr/compose.yml')


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()


observed = {}
for role, process in processes.items():
    cid = run(*compose, 'ps', '-q', role)
    assert len(cid) == 64 and all(ch in '0123456789abcdef' for ch in cid)
    record = json.loads(run('docker', 'inspect', cid))[0]
    state = record['State']
    assert record['Image'] == expected and state['Running'] is True
    assert state['OOMKilled'] is False and state['ExitCode'] != 137
    assert state['Pid'] > 1 and Path(f"/proc/{state['Pid']}/comm").read_text().strip() == process
    observed[role] = cid
assert len(set(observed.values())) == 5
path = proof / 'm08-source-roles-before.json'
assert not path.exists()
path.write_text(json.dumps({'schema': 1, 'source_local_image_id': expected,
                            'roles': observed}, sort_keys=True, indent=2) + '\n')
print(json.dumps({'five_source_roles_and_processes_verified': True}, sort_keys=True))
