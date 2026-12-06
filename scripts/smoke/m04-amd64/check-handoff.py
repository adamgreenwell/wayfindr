#!/usr/bin/env python3
"""Integrity and exact membership for the private ordinary restore bundle."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

FILES = {'archive.tar.gz','native-before.json','native-after.json',
         'native-post_erasure.json','source-caddy-private-before.tar.gz',
         'seaweedfs-4.55-linux-amd64.tar.gz','source-public.json','target-public.json',
         'backup.json','plan.json','operator-password.txt','source-Caddyfile',
         'source-host-root.crt','m01-private.json','erasure-ledger.json','keys.json'}
assert len(sys.argv)==3 and sys.argv[1] in {'create','check'}
base=Path(sys.argv[2]); manifest=base/'handoff-files.json'
assert base.is_dir()
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
if sys.argv[1]=='create':
    assert {p.name for p in base.iterdir()}==FILES
    hashes={name:sha(base/name) for name in sorted(FILES)}
    manifest.write_text(json.dumps({'schema':1,'files':hashes},sort_keys=True)+'\n')
else:
    assert {p.name for p in base.iterdir()}==FILES|{'handoff-files.json'}
    data=json.loads(manifest.read_text())
    assert data['schema']==1 and set(data['files'])==FILES
    assert all(re.fullmatch('[a-f0-9]{64}',v) and sha(base/k)==v
               for k,v in data['files'].items())
assert all((base/name).is_file() and not (base/name).is_symlink() and
           0 < (base/name).stat().st_size <= 128*1024*1024
           for name in FILES|{'handoff-files.json'})
backup=json.loads((base/'backup.json').read_text())
assert backup['archive_sha256']==sha(base/'archive.tar.gz')
with tarfile.open(base/'archive.tar.gz','r:gz') as archive:
    names={m.name for m in archive.getmembers()}
    assert {'./database.sql','./manifest.json'}<=names
    release=json.loads(archive.extractfile('./manifest.json').read())
assert release['wayfindr_version'].removeprefix('v')==backup['archive_version']
keys=json.loads((base/'keys.json').read_text())
assert release['app_key_fingerprints']==keys['fingerprints']
stages=[json.loads((base/f'native-{stage}.json').read_text()) for stage in
        ('before','after','post_erasure')]
assert len({s['machine_id'] for s in stages})==1
assert len({s['boot_id'] for s in stages})==1
assert all(s['app_snapshot']['all_nine_verified'] for s in stages)
names=set(stages[0]['app_snapshot']['invariants'])
assert len(names)==9 and all(set(s['app_snapshot']['invariants'])==names for s in stages)
for name in names:
    values=[s['app_snapshot']['invariants'][name]['run_hmac'] for s in stages]
    assert values[0]==values[1]
    assert (values[1]!=values[2])==(name=='erasure_tombstones')
assert sha(base/'source-Caddyfile')==stages[0]['host_proxy_caddyfile_sha256']
assert sha(base/'source-host-root.crt')==stages[0]['host_root_pem_sha256']
print(json.dumps({'handoff_files_verified':len(FILES),'source_nine_invariants_verified':True},sort_keys=True))
