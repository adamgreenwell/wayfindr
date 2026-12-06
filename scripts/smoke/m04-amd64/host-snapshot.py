#!/usr/bin/env python3
"""Stable host custody fields around each read-only refusal surface."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

assert len(sys.argv) == 2
owner = Path('/root/m04-amd64/owner').read_text().strip()
assert owner in {'external-docker', 'source-build', 'deployment-platform'}
base = Path('/opt/wayfindr')
def call(*args):
    return subprocess.check_output(args, text=True, timeout=25).strip()
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
compose = ['docker', 'compose', '--env-file', str(base/'.env'), '-f', str(base/'compose.yml')]
services = {}
for role in ('web', 'queue', 'backup-queue', 'scheduler', 'reverb', 'postgres', 'redis'):
    cid = call(*compose, 'ps', '-q', role)
    assert len(cid) == 64
    data = json.loads(call('docker', 'inspect', cid))[0]
    assert data['State']['Running'] and data['State']['Pid'] > 1
    services[role] = {
        'id': cid, 'image': data['Image'], 'pid': data['State']['Pid'],
        'mounts': sorted((m['Type'], m['Name'] if m['Type']=='volume' else m['Source'], m['Destination'])
                         for m in data['Mounts']),
    }
volume_names = sorted(call('docker', 'volume', 'ls', '--format', '{{.Name}}').splitlines())
assert all(name.startswith('wayfindr-self-hosting_') or
           (owner == 'deployment-platform' and name == 'wayfindr_m04_portainer_data')
           for name in volume_names)
snapshot = {
    'owner': owner, 'services': services, 'volume_names': volume_names,
    'env_sha256': sha(base/'.env'), 'compose_sha256': sha(base/'compose.yml'),
    'host_caddy_sha256': sha('/etc/caddy/Caddyfile'),
    'caddy_pid': int(call('systemctl', 'show', '-p', 'MainPID', '--value', 'caddy')),
    'updater_paths_absent': all(not Path(path).exists() for path in
        ('/etc/wayfindr-updater', '/var/lib/wayfindr-updater',
         '/opt/wayfindr/.updater-enrolled', '/usr/local/bin/wayfindr-updater')),
}
assert snapshot['caddy_pid'] > 1 and snapshot['updater_paths_absent']
Path(sys.argv[1]).write_text(json.dumps(snapshot, sort_keys=True, indent=2)+'\n')
