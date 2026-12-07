#!/usr/bin/env python3
"""Assemble M04 only from seven completed AMD64 VM-pair receipt directories.

This is an evidence projection. It never turns a source build into a stable
release claim, and it refuses to emit either case until all four owners pass.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

OWNERS=('external-docker','source-build','deployment-platform','host-php')
STORES=('classic','containerd')
NAMES=('conversations','local_attachments','remote_attachments',
       'encrypted_settings','application_key','erasure_tombstones',
       'installation_identity','tls_certificates','proxy_configuration')
SOURCE_COMMIT='c47a3d6f342d4ba98c11b1e7353942320b45f0ec'
TARGET_COMMIT='91d020ec85091bf3269a70feea65f0bd0b625897'
INDEXES=('sha256:7c9a2ded545981b0ec99377cb4ee24799212482c4f22045ccde4b539663643d1',
         'sha256:36d7ebdc918666a09f1f58a3c22569730d6c354f909089838dacd49bfed40700')
PLATFORMS=(('sha256:601920d48a7eec7d16deca16ccaa8c994afcc686f6eef9c334801ba33e574213',
            'sha256:92acf6f4f4cc91c204c53d0f3a9201a8b7ee8d07af6578f0e0e1d68cabfd7590'),
           ('sha256:7c365c59571767b6f7945b39e0ed14ef0824d6b6f83b63b97737512fb3998235',
            'sha256:c682118c498f8b0a1980f0c20e26c14e2ac47bc76ee90c7a4710c93ce76c31eb'))

def require(test, reason):
    if not test: raise ValueError(reason)

def read(path):
    value=json.loads(path.read_text())
    require(isinstance(value,dict), 'receipt_invalid')
    return value

def digest(*paths):
    value=hashlib.sha256()
    for path in paths: value.update(path.read_bytes())
    return value.hexdigest()

def iso(value):
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(parsed.tzinfo==timezone.utc, 'time_invalid')
    return parsed

def pair(root,owner,store):
    name='m04-host-php' if owner=='host-php' else f'm04-{owner}-{store}'
    base=root/name
    source_path,restore_path,vm_path=(base/f'{name}.json' for name in ('source','restore','vm'))
    source,restore,vm=map(read,(source_path,restore_path,vm_path))
    require(source.get('owner')==restore.get('owner')==vm.get('owner')==owner,
            'owner_mismatch')
    require(vm.get('store')==(None if owner=='host-php' else store),'store_mismatch')
    require(source.get('machine_id')==vm.get('source_machine_id') and
            restore.get('machine_id')==vm.get('restore_machine_id') and
            source.get('boot_id')==vm.get('source_boot_id') and
            restore.get('boot_id_before')==vm.get('restore_boot_id_before') and
            restore.get('boot_id_after')==vm.get('restore_boot_id_after') and
            source['machine_id']!=restore['machine_id'] and
            restore['boot_id_before']!=restore['boot_id_after'], 'vm_identity_mismatch')
    require(vm['private_handoff_sha256']==restore['restore']['handoff_sha256'],
            'handoff_mismatch')
    require(iso(vm['pair_started_at'])<=iso(vm['reboot_requested_at'])<=
            iso(vm['reboot_observed_at'])<=iso(vm['pair_finished_at']), 'time_invalid')
    if owner=='host-php':
        require(vm['source_docker'] is None and vm['restore_docker'] is None,
                'host_docker_present')
    else:
        require(all(runtime['engine']=='29.1.3' and runtime['empty'] and
                    runtime['store']==('classic overlay2' if store=='classic' else 'containerd')
                    for runtime in (vm['source_docker'],vm['restore_docker'])),
                'docker_store_mismatch')
    return source,restore,vm,digest(source_path,restore_path,vm_path)

def public_pair(source):
    result=[]
    for key,tag,commit,index,platform in zip(('source_public','target_public'),
            ('v1.7.1','v1.7.2'),(SOURCE_COMMIT,TARGET_COMMIT),INDEXES,PLATFORMS):
        item=source[key]
        require(item['tag']==tag and item['commit']==commit and
                item['index_digest']==index and
                item['platform_manifest_digest']==platform[0] and
                item['config_digest']==platform[1] and
                item['architecture']=='amd64' and
                item['published_chain_verified'] is True,'public_chain_mismatch')
        result.append(item)
    return result

def vm_shape(machine,boot_before,boot_after,owner,store):
    return {'machine_id':machine,'kind':'actual_vm','os':'ubuntu_24_04',
            'architecture':'amd64','image_store':None if owner=='host-php' else store,
            'fresh_os':True,'dedicated':True,'no_developer_mounts':True,
            'no_reused_data':True,'systemd':True,'docker_engine':owner!='host-php',
            'boot_id_before':boot_before,'boot_id_after':boot_after}

def synthetic(source,restore):
    stages=source['stages']; restored=restore['stage']
    require(set(stages)=={'before','after','post_erasure'},'source_stages_missing')
    run_ids={stages[name]['run_id'] for name in stages}|{restored['run_id']}
    require(len(run_ids)==1 and len(next(iter(run_ids)))==16,'fixture_identity_mismatch')
    require([stages[name]['erasure_state'] for name in ('before','after','post_erasure')]
            ==['not_yet_erased','not_yet_erased','erased'] and
            restored['erasure_state']=='erased','erasure_not_observed')
    values={}
    for name in NAMES:
        items=[stages[stage]['invariants'][name] for stage in ('before','after','post_erasure')]
        items.append(restored['invariants'][name])
        hmacs=[item['run_hmac'] for item in items]
        require(all(item['verified'] is True for item in items) and
                all(isinstance(item['count'],int) and item['count']>=1 for item in items) and
                hmacs[0]==hmacs[1] and hmacs[2]==hmacs[3] and
                ((hmacs[1]!=hmacs[2])==(name=='erasure_tombstones')),
                'synthetic_invariant_mismatch')
        values[name]={'before':hmacs[0],'after':hmacs[1],
                      'post_erasure':hmacs[2],'restored':hmacs[3],
                      'count':items[0]['count'],'verified':True}
    run_id=next(iter(run_ids))
    return {'content':'synthetic_only','digest_method':'run_keyed_logical_sha256',
            'fixture_id':str(uuid.uuid5(uuid.NAMESPACE_URL,'wayfindr-m04-'+run_id)),
            'erased_content_absent':True,'invariants':values}

def owner_entry(root,owner,store,source_public,target_public):
    source,restore,vm,receipt_sha=pair(root,owner,store)
    identity=source['source']
    require(identity['tag']=='v1.7.1' and identity['commit']==SOURCE_COMMIT and
            identity['provenance']=={'external-docker':'published_image',
                'source-build':'public_source_build','deployment-platform':'published_image',
                'host-php':'public_host_source'}[owner] and
            identity['baked_version']==('1.7.1-dev' if owner=='source-build' else '1.7.1') and
            identity['identity_verified'] is True,'source_identity_mismatch')
    if owner!='host-php':
        require(source['source_public']==source_public and
                source['target_public']==target_public,'public_chain_mismatch')
    proof={**source['owner_proof'],**restore['owner_proof']}
    expected={'external-docker':{'manual_compose_install_verified'},
              'source-build':{'clean_public_checkout_verified',
                  'baked_commit_in_running_web_verified',
                  'fresh_restore_checkout_rebuilt_with_baked_commit'},
              'deployment-platform':{'portainer_stack_created_and_read_back',
                  'portainer_stack_read_back_after_cold_boot'},
              'host-php':{'docker_absent_after_cold_boot',
                  'php_fpm_postgres_redis_caddy_after_cold_boot','runtime_profile','php_version'}}[owner]
    require(set(proof)==expected,'owner_proof_incomplete')
    require(all(v is True for v in proof.values() if isinstance(v,bool)),
            'owner_proof_failed')
    plan=source['plan']; saved=source['backup']; restored=restore['restore']
    expected_plan={'external-docker':(('update_available',0),),
                   'deployment-platform':(('update_available',0),),
                   'source-build':(('identity_unknown',78),),
                   'host-php':(('blocked',78),('update_available',0))}
    require(type(plan['planner_exit']) is int and
            (plan['status'],plan['planner_exit']) in expected_plan[owner] and
            plan['reported_owner']==owner and plan['authenticated_http_status']==503 and
            plan['authenticated_reason']=='installation_ineligible' and
            saved['ordinary_command_exit']==0 and saved['local_remote_bytes_equal'] is True and
            restored['archive_sha256']==saved['archive_sha256'] and
            restored['release_identity_verified']==(owner!='source-build') and
            restored['private_wss_verified']==(None if owner=='host-php' else True),
            'refusal_or_restore_mismatch')
    return {'owner':owner,
        'source_vm':vm_shape(vm['source_machine_id'],vm['source_boot_id'],
                             vm['source_boot_id'],owner,store),
        'restore_vm':vm_shape(vm['restore_machine_id'],vm['restore_boot_id_before'],
                              vm['restore_boot_id_after'],owner,store),
        'source':identity,'owner_proof':proof,'plan':plan,'backup':saved,
        'restore':restored,'synthetic':synthetic(source,restore),
        'observer_receipt_sha256':receipt_sha}, vm

def build(root,store):
    ext=pair(root,'external-docker',store)[0]
    source_public,target_public=public_pair(ext)
    require(source_public['image_store']==target_public['image_store']==store,
            'store_mismatch')
    entries=[]; vms=[]
    for owner in OWNERS:
        entry,vm=owner_entry(root,owner,store,source_public,target_public)
        entries.append(entry); vms.append(vm)
    machine_ids=[id for entry in entries for id in
                 (entry['source_vm']['machine_id'],entry['restore_vm']['machine_id'])]
    require(len(set(machine_ids))==8,'vm_reuse_detected')
    start=min(vm['pair_started_at'] for vm in vms)
    end=max(vm['pair_finished_at'] for vm in vms)
    require(iso(start)<=iso(end),'time_invalid')
    representative=entries[0]
    source_vm,restore_vm=representative['source_vm'],representative['restore_vm']
    envs=[]
    for num,guest in enumerate((source_vm,restore_vm),1):
        env={key:guest[key] for key in ('kind','os','architecture','image_store',
            'fresh_os','dedicated','no_developer_mounts','no_reused_data',
            'systemd','docker_engine','boot_id_before','boot_id_after')}
        env.update({'id':f'vm-{num}','observer_receipt_sha256':
                    entries[0]['observer_receipt_sha256'],
                    'reboot_requested_at':None if num==1 else vms[0]['reboot_requested_at'],
                    'reboot_observed_at':None if num==1 else vms[0]['reboot_observed_at']})
        envs.append(env)
    chain_sha=hashlib.sha256(json.dumps([source_public,target_public],
        sort_keys=True,separators=(',',':')).encode()).hexdigest()
    observer_sha=hashlib.sha256(''.join(entry['observer_receipt_sha256']
        for entry in entries).encode()).hexdigest()
    return {'schema':2,'claim':'qualification','run_id':str(uuid.uuid4()),
        'started_at':start,'finished_at':end,'artifacts':[],
        'environments':envs,'backup':None,'restore':None,'synthetic':None,
        'scenarios':[{'id':'unsupported_ownership','environment_id':'vm-1',
            'source_public':source_public,'target_public':target_public,
            'artifact_chain_report_sha256':chain_sha,'started_at':start,
            'finished_at':end,'execution':'actual_vm',
            'command_profile':'manual_owner_refusal_ordinary_restore_v1',
            'observer':'vm_probe_v1','observer_receipt_sha256':observer_sha,
            'owners':entries}], 'limitations':['matrix_incomplete']}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    reports={store:build(args.root,store) for store in STORES}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    validator=Path(__file__).resolve().parents[2]/'self-host/update_vm_evidence.py'
    for store,report in reports.items():
        temp=args.output_dir/f'.m04-amd64-{store}.json.tmp'
        temp.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
        checked=subprocess.run([sys.executable,str(validator),str(temp)],
                               capture_output=True,text=True)
        result=json.loads(checked.stdout)
        expected={'image_store_matrix_unverified','qualification_limited',
                  'reboot_unverified','scenario_missing'}
        require(checked.returncode==2 and result['schema']==2 and
                result['scenario_count']==1 and set(result['issues'])==expected and
                'unsupported_ownership' not in result['missing_scenarios'],
                f'local_validator_rejected_{store}:'+','.join(result['issues']))
        temp.replace(args.output_dir/f'm04-amd64-{store}-schema2.json')
    print('M04 AMD64 classic and containerd four-owner local cases have zero local issues.')

if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,AssertionError,OSError) as error:
        print(f'M04 report assembly refused: {error}',file=sys.stderr)
        raise SystemExit(1)
