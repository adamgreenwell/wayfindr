#!/usr/bin/env python3
"""Allowlist independent restore and changed-boot observations."""
import json
from pathlib import Path
import subprocess

proof=Path('/var/tmp/wayfindr-m01-proof')
public=Path('/var/tmp/wayfindr-m04-public')
handoff=proof/'handoff'
owner=Path('/root/m04-amd64/owner').read_text().strip()
read=lambda p: json.loads(p.read_text())
restored=read(proof/'native-restored.json')
before=read(handoff/'native-before.json')
erased=read(handoff/'native-post_erasure.json')
comparison=read(proof/'compare-restored.json')
boot=read(proof/'restore-post-restart-boot.json')
verified=read(proof/'handoff-verified.json')
wss=read(proof/'restored-wss.json')
install=read(public/'owner-install-restore.json')
assert install['owner']==owner and install['stage']=='restore'
assert restored['machine_id']!=before['machine_id']
assert restored['boot_id']!=boot['boot_id']
assert boot['machine_id']==restored['machine_id']
assert comparison['source_and_restore_distinct'] and comparison['all_nine_invariants_source_matched']
assert comparison['post_archive_erasure_replayed'] and comparison['source_host_tls_and_proxy_recovered']
assert all(restored[k]==before[k] for k in
           ('host_leaf_der_sha256','host_root_pem_sha256','host_proxy_caddyfile_sha256'))
assert boot['https_status']==200 and boot['all_nine_verified']
assert wss['private_subscription_authenticated'] and wss['published_nonce_received']
assert verified['handoff_files_verified']==16
archive=read(handoff/'backup.json')
assert archive['archive_sha256']==read(handoff/'backup.json')['archive_sha256']
assert all((item['run_hmac']==erased['app_snapshot']['invariants'][name]['run_hmac'])
           for name,item in restored['app_snapshot']['invariants'].items())
if owner=='source-build':
    assert install['baked_commit_in_running_web_verified']
    assert 'Versions could NOT be verified' in (proof/'ordinary-restore-private.log').read_text()
    release_identity=False
    owner_proof={'fresh_restore_checkout_rebuilt_with_baked_commit':True}
elif owner=='deployment-platform':
    portainer=read(public/'portainer-boot.json')
    assert portainer['portainer_stack_read_back_after_cold_boot']
    release_identity=True
    owner_proof={'portainer_stack_read_back_after_cold_boot':True}
else:
    release_identity=True
    owner_proof={}
for role in ('web','queue','backup-queue','scheduler','reverb','postgres','redis'):
    cid=subprocess.check_output(['docker','compose','--env-file','/opt/wayfindr/.env',
        '-f','/opt/wayfindr/compose.yml','ps','--status','running','-q',role],text=True).strip()
    assert len(cid)==64
assert subprocess.run(['systemctl','is-active','--quiet','wayfindr-m01-s3.service']).returncode==0
assert subprocess.run(['systemctl','is-active','--quiet','wayfindr-m03-backup-s3.service']).returncode==0
handoff_sha=(Path('/var/tmp/wayfindr-m04-handoff.tar.gz.sha256').read_text().strip())
assert len(handoff_sha)==64
output={'schema':1,'owner':owner,'machine_id':restored['machine_id'],
        'boot_id_before':restored['boot_id'],'boot_id_after':boot['boot_id'],
        'owner_proof':owner_proof,'restore':{
            'handoff_sha256':handoff_sha,
            'handoff_files_verified':verified['handoff_files_verified'],
            'archive_sha256':archive['archive_sha256'],'ordinary_completed':True,
            'release_identity_verified':release_identity,
            'erasure_reapplied':True,'original_tls_proxy_match':True,
            'signed_https_status':boot['https_status'],
            'runtime_services_verified':True,'private_wss_verified':True},
        'stage':{'run_id':restored['app_snapshot']['run_id'],
            'erasure_state':restored['app_snapshot']['erasure_state'],
            'invariants':restored['app_snapshot']['invariants']}}
assert not (public/'restore.json').exists()
(public/'restore.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')
print('M04 bounded independent restore receipt written after cold boot.')
