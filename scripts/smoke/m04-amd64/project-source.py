#!/usr/bin/env python3
"""Allowlist source observations after all live checks have passed."""
import json
from pathlib import Path

proof=Path('/var/tmp/wayfindr-m01-proof')
public=Path('/var/tmp/wayfindr-m04-public')
owner=Path('/root/m04-amd64/owner').read_text().strip()
read=lambda p: json.loads(p.read_text())
stages={name:read(proof/f'native-{name}.json') for name in
        ('before','after','post_erasure')}
before,after,erased=(stages[k] for k in ('before','after','post_erasure'))
assert len({s['machine_id'] for s in stages.values()})==1
assert len({s['boot_id'] for s in stages.values()})==1
assert [s['app_snapshot']['erasure_state'] for s in (before,after,erased)]==[
    'not_yet_erased','not_yet_erased','erased']
assert all(s['app_snapshot']['all_nine_verified'] for s in stages.values())
names=set(before['app_snapshot']['invariants'])
assert len(names)==9 and all(set(s['app_snapshot']['invariants'])==names
                             for s in stages.values())
for name in names:
    values=[s['app_snapshot']['invariants'][name]['run_hmac']
            for s in (before,after,erased)]
    assert values[0]==values[1]
    assert (values[1]!=values[2])==(name=='erasure_tombstones')
    assert all(s['app_snapshot']['invariants'][name]['verified']
               for s in stages.values())
assert all(before[k]==after[k]==erased[k] for k in
           ('host_leaf_der_sha256','host_root_pem_sha256','host_proxy_caddyfile_sha256'))
plan=read(public/'plan.json'); backup=read(public/'backup.json')
install=read(public/'owner-install-source.json')
source=read(proof/'source-public.json'); target=read(proof/'target-public.json')
assert source['published_chain_verified'] and target['published_chain_verified']
assert install['owner']==owner and install['stage']=='source'
assert plan['reported_owner']==owner and backup['ordinary_command_exit']==0
assert read(proof/'refused-source-wss.json')['private_subscription_authenticated']
if owner=='external-docker':
    assert install['manual_compose_install_verified']
    owner_proof={'manual_compose_install_verified':True}
elif owner=='source-build':
    assert install['clean_public_checkout_verified'] and install['baked_commit_in_running_web_verified']
    owner_proof={'clean_public_checkout_verified':True,
                 'baked_commit_in_running_web_verified':True}
else:
    assert owner=='deployment-platform'
    created=read(public/'portainer-create.json')
    reconciled=read(public/'portainer-reconcile.json')
    assert (created['portainer_stack_created_and_read_back'] and
            reconciled['portainer_stack_redeployed_and_read_back'])
    owner_proof={'portainer_stack_created_and_read_back':True}
output={'schema':1,'owner':owner,'machine_id':before['machine_id'],
        'boot_id':before['boot_id'],'source_public':source,'target_public':target,
        'source':{'tag':source['tag'],'commit':source['commit'],
                  'provenance':('public_source_build' if owner=='source-build' else 'published_image'),
                  'baked_version':backup['archive_version'],'identity_verified':True},
        'owner_proof':owner_proof,'plan':plan,'backup':{
            key:backup[key] for key in ('ordinary_command_exit','archive_sha256',
                'archive_bytes','archive_version','local_remote_bytes_equal')},
        'stages':{stage:{'machine_id':record['machine_id'],
            'boot_id':record['boot_id'],'host_leaf_der_sha256':record['host_leaf_der_sha256'],
            'host_root_pem_sha256':record['host_root_pem_sha256'],
            'host_proxy_caddyfile_sha256':record['host_proxy_caddyfile_sha256'],
            'run_id':record['app_snapshot']['run_id'],
            'erasure_state':record['app_snapshot']['erasure_state'],
            'invariants':record['app_snapshot']['invariants']}
            for stage,record in stages.items()},
        'source_wss_verified':True}
assert not (public/'source.json').exists()
(public/'source.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')
print('M04 bounded source receipt written after four-stage prerequisite checks.')
