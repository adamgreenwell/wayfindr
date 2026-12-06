#!/usr/bin/env python3
"""Prove that the five published source containers survive each M05 fault."""

import json
from pathlib import Path
import subprocess
import sys

assert len(sys.argv) == 2 and sys.argv[1] in {'before', 'after_metadata', 'after_proxy', 'after_pull', 'after'}
stage = sys.argv[1]
proof = Path('/var/tmp/wayfindr-m01-proof')
source = json.loads((proof / 'source-image.json').read_text())
expected = source['local_image_id']
roles = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
processes = {'web': 'frankenphp', 'queue': 'php', 'backup-queue': 'php',
             'scheduler': 'php', 'reverb': 'php'}
compose = ('docker', 'compose', '--env-file', '/opt/wayfindr/.env',
           '-f', '/opt/wayfindr/compose.yml')


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()


observed = {}
for role in roles:
    cid = run(*compose, 'ps', '-q', role)
    assert len(cid) == 64 and all(ch in '0123456789abcdef' for ch in cid)
    record = json.loads(run('docker', 'inspect', cid))[0]
    state = record['State']
    assert record['Image'] == expected and state['Running'] is True
    pid = state['Pid']
    assert pid > 1 and Path(f'/proc/{pid}/comm').read_text().strip() == processes[role]
    observed[role] = cid

assert len(set(observed.values())) == len(roles)
path = proof / f'source-roles-{stage}.json'
assert not path.exists()
if stage != 'before':
    before = json.loads((proof / 'source-roles-before.json').read_text())
    assert before['roles'] == observed and before['source_local_image_id'] == expected
path.write_text(json.dumps({'stage': stage, 'roles': observed,
                            'source_local_image_id': expected}, sort_keys=True) + '\n')
print(json.dumps({'stage': stage, 'five_source_roles_verified': True,
                  'roles_unchanged': stage != 'before'}))
