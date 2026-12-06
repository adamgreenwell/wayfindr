#!/usr/bin/env python3
import json
from pathlib import Path
import subprocess

proof = Path('/var/tmp/wayfindr-m01-proof')
source = json.loads((proof / 'handoff/source-image.json').read_text())
span = Path('/root/m01-amd64/span').read_text().strip()
assert span in {'patch', 'minor', 'skipped', 'identity', 'failures', 'disk', 'backup',
                'network', 'restart', 'long', 'duplicate', 'conflict', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'}
pair_name = ('patch' if span in {'failures', 'disk', 'backup', 'network', 'duplicate', 'conflict'}
             else 'identity' if span in {'restart', 'long', 'reboot', 'migration', 'm14', 'stale', 'origin', 'realtime'} else 'minor' if span == 'm15' else span)
pair = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())[pair_name]
roles = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
expected_process = {'web': 'frankenphp', 'queue': 'php', 'backup-queue': 'php',
                    'scheduler': 'php', 'reverb': 'php'}
compose = ['docker', 'compose', '--env-file', '/opt/wayfindr/.env',
           '-f', '/opt/wayfindr/compose.yml']
def run(*args):
    return subprocess.check_output(args, text=True).strip()

observed = {}
for role in roles:
    cid = run(*compose, 'ps', '-q', role)
    assert len(cid) == 64 and all(ch in '0123456789abcdef' for ch in cid)
    data = json.loads(run('docker', 'inspect', cid))[0]
    state = data['State']
    assert state['Running'] is True and state['Status'] == 'running'
    assert data['Image'] == source['local_image_id']
    pid = state['Pid']
    assert pid > 1
    process = Path(f'/proc/{pid}/comm').read_text().strip()
    assert process == expected_process[role], (role, process)
    health = state.get('Health', {}).get('Status', 'unconfigured')
    assert health in ('healthy', 'unconfigured')
    observed[role] = {'container_id': cid, 'local_image_id': data['Image'],
                      'state': state['Status'], 'health': health,
                      'process_verified': True}
assert len({value['container_id'] for value in observed.values()}) == 5
assert all(observed[role]['container_id'] != source.get('source_role_ids', {}).get(role)
           for role in roles)
output = {'schema': 1, 'stage': 'independent_restore', 'source_release': pair['source_tag'],
          'source_index_digest': source['index_digest'], 'roles': observed}
path = proof / 'restored-roles.json'
assert not path.exists()
path.write_text(json.dumps(output, sort_keys=True, indent=2) + '\n')
print(json.dumps({'roles_verified': list(observed), 'image_verified': True,
                  'processes_verified': True}))
