#!/usr/bin/env python3
"""Build one bounded schema-2 published-update case from observed receipts."""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid


def verified_target_wss(root: Path) -> dict:
    """Require the bounded private WSS observation from the updated source."""
    value = json.loads((root / 'updated-source-wss.json').read_text())
    checks = ('configured_wss', 'private_subscription_authenticated',
              'published_nonce_received', 'peer_verification')
    assert type(value) is dict and set(value) == {
        'stage', 'user_session_broadcast_authorization_covered', *checks}
    assert value['stage'] == 'updated_source'
    assert all(value[key] is True for key in checks)
    assert value['user_session_broadcast_authorization_covered'] is False
    return value


def bind_m15_target_wss(root: Path, scenario: dict, receipts: tuple, sha_many) -> None:
    """Bind the post-update private WSS receipt to target serving."""
    value = verified_target_wss(root)
    name = 'updated-source-wss.json'
    scenario['observer_receipt_sha256'] = sha_many(*(receipts + (name,)))
    scenario['serving']['observer_receipt_sha256'] = sha_many(
        'native-after.json', 'source-projection.json', name)
    scenario['serving']['realtime_verified'] = all(value[key] for key in
        ('configured_wss', 'private_subscription_authenticated',
         'published_nonce_received', 'peer_verification'))

parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
parser.add_argument('--span', choices=('patch', 'minor', 'skipped', 'restart', 'long', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'), default='patch')
args = parser.parse_args()
store = args.store
span = args.span
pair_name = 'identity' if span in {'restart', 'long', 'reboot', 'migration', 'm14', 'stale', 'origin', 'realtime'} else 'minor' if span == 'm15' else span
pair = json.loads(Path(__file__).with_name('release-pairs.json').read_text())[pair_name]
scenario_id = ('helper_restart' if span in {'stale', 'origin', 'realtime'} else 'authorization' if span == 'm14' else 'old_app_new_helper' if span == 'm15' else 'interrupted_migration' if span == 'migration' else 'vm_reboot' if span == 'reboot'
               else 'helper_restart' if span == 'restart' else 'long_jobs' if span == 'long'
               else 'skipped_span' if span == 'skipped' else 'stable_' + span)
run_namespace = ('wayfindr-m13-' + span if span in {'stale', 'origin', 'realtime'} else 'wayfindr-m14' if span == 'm14' else 'wayfindr-m15-compatible-helper' if span == 'm15' else 'wayfindr-m12-migration' if span == 'migration' else 'wayfindr-m11-reboot'
                 if span == 'reboot' else 'wayfindr-m10-restart' if span == 'restart'
                 else 'wayfindr-m08-long' if span == 'long' else 'wayfindr-m02-skipped'
                 if span == 'skipped' else 'wayfindr-m01-' + span)
store_label = 'classic overlay2' if store == 'classic' else 'containerd'
root = args.evidence_dir
old_path = args.template
read = lambda name: json.loads((root / name).read_text())
sha = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
report = json.loads(old_path.read_text())
assert report['scenarios'][0]['id'] == ('stable_minor' if span == 'm15' else scenario_id)
assert report['artifacts'][0]['tag'] == pair['source_tag']
assert report['artifacts'][-1]['tag'] == pair['target_tag']
if span == 'skipped':
    assert len(report['artifacts']) == 3
    assert report['artifacts'][1]['tag'] == pair['skipped_tag']
else:
    assert len(report['artifacts']) == 2
source = read('source-image.json')
skipped = read('skipped-image.json') if span == 'skipped' else None
skipped_published = read('skipped-published.json') if span == 'skipped' else None
helper_upgrade = read('helper-upgrade.json') if span in {'skipped', 'restart', 'long', 'reboot', 'migration', 'm15', 'stale', 'origin', 'realtime'} else None
projected = read('source-projection.json')
target = projected['target_image']
restore_roles = read('restored-roles.json')['roles']
before, after, erased, restored = (read('native-'+name+'.json') for name in
                                    ('before','after','post_erasure','restored'))
source_smoke = projected['support_loop']
restore_smoke = read('support-loop-independent_restore.json')
restored_wss = read('restored-wss.json')
restored_boot = read('restore-post-restart-boot.json')
op = projected['operation']
assert source_smoke['passed'] and restore_smoke['passed']
assert source_smoke['expected_version']==pair['target_tag']
assert restore_smoke['expected_version']==pair['source_tag']
assert restored_wss['stage']=='independent_restore'
assert all(restored_wss[k] is True for k in
           ('configured_wss','private_subscription_authenticated',
            'published_nonce_received','peer_verification'))
assert all(s['app_snapshot']['all_nine_verified'] for s in (before,after,erased,restored))
assert before['machine_id']!=restored['machine_id']
assert before['boot_id']!=restored['boot_id']
assert op['phase']=='succeeded' and op['checkpoint']=='serving_verified'
assert op['source']['version']==pair['source_tag'].removeprefix('v')
assert op['target']['version']==pair['target_tag'].removeprefix('v')
assert op['release_tag']==pair['target_tag'] and projected['active_operation'] is None
assert projected['helper_version']==('0.11.1' if span in {'skipped', 'restart', 'long', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'} else '0.11.0')
if span in {'long', 'reboot'}:
    import sys
    directory = 'm08-amd64' if span == 'long' else 'm11-amd64'
    sys.path.insert(0, str(Path(__file__).parent.parent / directory))
    from validate import validate
    validate(root, pair, projected)
assert source['index_digest']==pair['source_index']==report['artifacts'][0]['index_digest']
assert source['revision']==pair['source_commit']==report['artifacts'][0]['commit']
assert source['platform']=='linux/amd64' and source['store']==store_label
assert source['local_image_id']==(source['config_digest'] if store=='classic' else source['index_digest'])
assert target['index_digest']==pair['target_index']==report['artifacts'][-1]['index_digest']
assert target['revision']==pair['target_commit']==report['artifacts'][-1]['commit']
assert target['platform_manifest_digest']==pair['target_amd64_manifest']
assert target['config_digest']==pair['target_amd64_config']
assert target['platform']=='linux/amd64' and target['store']==store_label
assert target['local_image_id']==(target['config_digest'] if store=='classic' else target['index_digest'])
if helper_upgrade is not None:
    assert helper_upgrade['schema']==1 and helper_upgrade['from_helper_version']=='0.11.0'
    assert helper_upgrade['helper_version']=='0.11.1' and helper_upgrade['protocol']==1
    assert helper_upgrade['preserved'] is True and helper_upgrade['application_changed'] is False
    assert helper_upgrade['bundle_sha256']=='78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'
if skipped is not None:
    assert skipped_published['schema'] == 1 and skipped_published['status'] == 'ready'
    assert skipped_published['public_release_metadata'] is True
    assert skipped_published['source_tree_declarations'] is True
    for role in ('source', 'skipped'):
        assert skipped_published[role+'_tag'] == pair[role+'_tag']
        assert skipped_published[role+'_commit'] == pair[role+'_commit']
        assert skipped_published[role+'_index'] == pair[role+'_index']
    assert skipped['index_digest']==pair['skipped_index']==report['artifacts'][1]['index_digest']
    assert skipped['revision']==pair['skipped_commit']==report['artifacts'][1]['commit']
    assert skipped['platform_manifest_digest']==pair['skipped_amd64_manifest']
    assert skipped['config_digest']==pair['skipped_amd64_config']
    assert skipped['platform']=='linux/amd64' and skipped['store']==store_label
    assert skipped['local_image_id']==(skipped['config_digest'] if store=='classic' else skipped['index_digest'])
for image in (source,skipped,target) if skipped is not None else (source,target):
    descriptor=image.get('local_image_descriptor')
    if store=='classic':
        assert descriptor is None
    else:
        assert descriptor['digest']==image['index_digest']
        assert descriptor['mediaType']=='application/vnd.oci.image.index.v1+json'
        assert isinstance(descriptor['size'],int) and descriptor['size']>0

started=before['app_snapshot']['observed_at_utc']
source_finished=read('m11-final.json')['observed_at'] if span == 'reboot' else projected['support_loop_completed_at']
finished=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert started < source_finished < finished
report['run_id']=str(uuid.uuid5(uuid.NAMESPACE_URL,run_namespace+'-'+op['operation_id']))
report['started_at']=started
report['finished_at']=finished

source_artifact=copy.deepcopy(report['artifacts'][0])
source_artifact['id']='artifact-1'
source_artifact['resolved_at']=started
source_artifact['architecture']='amd64'
source_artifact['execution_platform']='linux/amd64'
source_artifact['platform_manifest_digest']=source['platform_manifest_digest']
source_artifact['config_digest']=source['config_digest']
source_artifact['local_image_id']=source['local_image_id']
source_artifact['local_image_descriptor']=source.get('local_image_descriptor')
target_artifact=copy.deepcopy(source_artifact)
target_artifact.update({
    'id':'artifact-3' if skipped is not None else 'artifact-2',
    'tag':pair['target_tag'], 'commit':target['revision'],
    'architecture':'amd64', 'execution_platform':'linux/amd64',
    'index_digest':target['index_digest'],
    'platform_manifest_digest':target['platform_manifest_digest'],
    'config_digest':target['config_digest'],
    'manifest_sha256':projected['target_artifact']['manifest_sha256'],
    'history_sha256':projected['target_artifact']['history_sha256'],
    'actions_sha256':projected['target_artifact']['actions_sha256'],
    'local_image_id':target['local_image_id'],
    'local_image_descriptor':target.get('local_image_descriptor'),
    'execution_reference':'ghcr.io/adamgreenwell/wayfindr:'+pair['target_tag'].removeprefix('v')+'@'+target['index_digest'],
})
if skipped is not None:
    target_artifact['resolved_at']=datetime.fromtimestamp(
        projected['target_artifact']['resolved_at'], timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    skipped_artifact=copy.deepcopy(report['artifacts'][1])
    assert skipped_artifact['manifest_sha256']==skipped_published['skipped_manifest_sha256']
    skipped_artifact.update({
        'id':'artifact-2', 'resolved_at':skipped_published['observed_at_utc'], 'architecture':'amd64',
        'execution_platform':'linux/amd64',
        'index_digest':skipped['index_digest'],
        'platform_manifest_digest':skipped['platform_manifest_digest'],
        'config_digest':skipped['config_digest'],
        'local_image_id':skipped['local_image_id'],
        'local_image_descriptor':skipped.get('local_image_descriptor'),
        'execution_reference':'ghcr.io/adamgreenwell/wayfindr:'+pair['skipped_tag'].removeprefix('v')+'@'+skipped['index_digest'],
    })
    report['artifacts']=[source_artifact,skipped_artifact,target_artifact]
else:
    report['artifacts']=[source_artifact,target_artifact]
    if span == 'reboot':
        target_artifact['resolved_at']=datetime.fromtimestamp(
            projected['target_artifact']['resolved_at'], timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

env_source,env_restore=report['environments']
env_source['architecture']=env_restore['architecture']='amd64'
env_source['image_store']=store
env_restore['image_store']=store
if span == 'reboot':
    pre, post = read('m11-before-reboot.json'), read('m11-after-reboot.json')
    env_source['boot_id_before']=pre['boot_id']
    env_source['boot_id_after']=post['boot_id_after']
    env_source['reboot_requested_at']=post['reboot_requested_at']
    env_source['reboot_observed_at']=post['reboot_observed_at']
    assert before['boot_id']==pre['boot_id'] and after['boot_id']==post['boot_id_after']
    assert env_source['boot_id_before']!=env_source['boot_id_after']
    env_source['observer_receipt_sha256']=sha_many('native-before.json','m11-before-reboot.json',
                                                   'm11-after-reboot.json','m11-final.json')
else:
    env_source['boot_id_before']=env_source['boot_id_after']=before['boot_id']
    env_source['observer_receipt_sha256']=(sha_many('native-before.json', 'native-after_fault.json',
        'm15-old-journal-before.json', 'm15-upgrade-complete.json',
        'm15-old-journal-after.json', 'm15-helper-provenance.json')
        if span == 'm15' else sha('native-before.json'))
env_restore['boot_id_before']=restored['boot_id']
assert restored_boot['machine_id']==restored['machine_id']
env_restore['boot_id_after']=restored_boot['boot_id']
assert env_restore['boot_id_before']!=env_restore['boot_id_after']
if span in {'skipped', 'restart', 'long', 'reboot', 'migration', 'm14', 'm15',
            'stale', 'origin', 'realtime'}:
    env_restore['reboot_requested_at']=restored_boot['reboot_requested_at']
    env_restore['reboot_observed_at']=restored_boot['reboot_observed_at']
    assert started <= env_restore['reboot_requested_at'] <= env_restore['reboot_observed_at'] <= finished
restore_environment_receipts=('native-restored.json','restore-post-restart-boot.json')
if span == 'long':
    restore_environment_receipts+=('m08-restored-writers.json','m08-restored-after-boot-writers.json')
env_restore['observer_receipt_sha256']=sha_many(*restore_environment_receipts)

invariants={}
for name, first in before['app_snapshot']['invariants'].items():
    values={stage:record['app_snapshot']['invariants'][name] for stage,record in
            (('before',before),('after',after),('post_erasure',erased),('restored',restored))}
    hashes={stage:value['run_hmac'] for stage,value in values.items()}
    assert all(value['verified'] is True for value in values.values())
    if name=='erasure_tombstones':
        assert hashes['before']==hashes['after']
        assert hashes['post_erasure']==hashes['restored']
        assert hashes['before']!=hashes['post_erasure']
    else:
        assert len(set(hashes.values()))==1, name
    assert all(record['app_snapshot']['invariants'][name]['count'] == first['count']
               for record in (after,erased,restored))
    invariants[name]={**hashes,'count':first['count'],'verified':True}
report['synthetic']['fixture_id']=str(uuid.uuid5(
    uuid.NAMESPACE_URL,run_namespace+'-fixture-'+before['app_snapshot']['run_id']))
report['synthetic']['invariants']=invariants
report['synthetic']['erased_content_absent']=True

protection=op['protection']
backup=report['backup']
backup.update({
    'source_artifact_id':'artifact-1',
    'installation_identity_sha256':invariants['installation_identity']['before'],
    'archive_sha256':protection['archive_sha256'],
    'manifest_sha256':protection['manifest_sha256'],
    'archive_bytes':protection['archive_bytes'],
    'local_disks':protection['local_attachment_disks'],
    'remote_disks':protection['external_attachment_disks'],
    'observer_receipt_sha256':sha('native-post_erasure.json'),
})
assert protection['custody_verified'] is True
assert backup['local_disks']==1 and backup['remote_disks']==1

def serving(image, artifact_id, ids, before_ids=None, support_receipts=()):
    result=copy.deepcopy(report['scenarios'][0]['serving'])
    result['posture']='target' if artifact_id==('artifact-3' if skipped is not None else 'artifact-2') else 'previous'
    result['artifact_id']=artifact_id
    result['support_loop_verified']=True
    result['observer_receipt_sha256']=sha_many(*support_receipts)
    for role,entry in result['services'].items():
        entry['before_id']=None if before_ids is None else before_ids[role]
        entry['after_id']=ids[role]
        entry['image_digest']=image['local_image_id']
        entry['platform_manifest_digest']=image['platform_manifest_digest'] if store=='containerd' else None
        entry['healthy']=True
        entry['process_verified']=True
    return result

source_ids=projected['source_role_ids']
target_ids=projected['target_role_ids']
restored_ids={role:value['container_id'] for role,value in restore_roles.items()}
assert set(source_ids)==set(target_ids)==set(restored_ids)==set(('web','queue','backup-queue','scheduler','reverb'))
assert all(source_ids[role]!=target_ids[role] for role in source_ids)
assert all(restored_ids[role]!=source_ids[role] for role in source_ids)
assert all(value['process_verified'] and value['state']=='running' and
           value['local_image_id']==source['local_image_id'] for value in restore_roles.values())

restore=report['restore']
restore_receipts=('native-restored.json','support-loop-independent_restore.json',
                  'restored-roles.json','restored-wss.json','restore-post-restart-boot.json')
if span == 'long':
    restore_receipts+=('m08-restored-writers.json','m08-restored-after-boot-writers.json')
restore.update({
    'artifact_id':'artifact-1',
    'installation_identity_sha256':invariants['installation_identity']['before'],
    'archive_sha256':protection['archive_sha256'],
    'observer_receipt_sha256':sha_many(*restore_receipts),
    'serving':serving(source,'artifact-1',restored_ids,
        support_receipts=restore_receipts),
})

scenario=report['scenarios'][0]
assert scenario['skipped_artifact_ids']==(['artifact-2'] if skipped is not None else [])
if span == 'm15':
    scenario['helper_before']=scenario['helper_after']='0.11.1'
assert scenario['helper_before']==scenario['helper_after']==('0.11.1' if span in {'skipped', 'restart', 'long', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'} else '0.11.0')
if span == 'm15':
    journal_before=read('m15-old-journal-before.json')
    journal_after=read('m15-old-journal-after.json')
    upgrade_complete=read('m15-upgrade-complete.json')
    helper_provenance=read('m15-helper-provenance.json')
    after_helper=read('native-after_fault.json')
    assert {key:value for key,value in journal_before.items() if key!='observed_at'} == \
           {key:value for key,value in journal_after.items() if key!='observed_at'}
    assert started<=journal_before['observed_at']<upgrade_complete['observed_at']<journal_after['observed_at']<=source_finished
    assert helper_provenance['upgrade_completed_at']==upgrade_complete['observed_at']
    assert upgrade_complete['transaction_id']==helper_upgrade['transaction_id']
    assert upgrade_complete['helper_version']=='0.11.1'
    assert helper_provenance['upgrade_transaction_id']==helper_upgrade['transaction_id']
    assert helper_provenance['helper_bundle_sha256']==helper_upgrade['bundle_sha256']
    assert after_helper['machine_id']==before['machine_id']
    assert after_helper['boot_id']==before['boot_id']
    assert before['app_snapshot']['observed_at_utc']<=after_helper['app_snapshot']['observed_at_utc']<=after['app_snapshot']['observed_at_utc']
    assert all(after_helper['app_snapshot']['invariants'][name]['run_hmac']==value['before']
               for name,value in invariants.items())
    assert after_helper['app_snapshot']['all_nine_verified'] is True
    assert after_helper['host_leaf_der_sha256']==before['host_leaf_der_sha256']
    assert after_helper['host_proxy_caddyfile_sha256']==before['host_proxy_caddyfile_sha256']
    scenario['helper_compatibility']={**helper_provenance,
        'old_journal_before':journal_before,'old_journal_after':journal_after}
if span == 'm14':
    import importlib.util
    module_path=Path(__file__).parent.parent/'m14-amd64/verify_refusals.py'
    spec=importlib.util.spec_from_file_location('m14_verify_refusals',module_path)
    m14=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m14)
    verified=m14.verify(root,pair,source,projected)
    refusal=verified['operation']
    fault=verified['fault']
    assert all(fault['app_snapshot']['invariants'][name]['run_hmac']==value['after']
               for name,value in invariants.items())
    assert len(report['scenarios'])==2 and report['scenarios'][1]['id']=='protocol_boundary'
    report['environments'][0]['observer_receipt_sha256']=sha_many(
        'native-before.json','native-after_fault.json','native-after.json')
    refusal_finished=read('m14-browser-auth-before_start.json')['observed_at_utc']
    assert started < fault['app_snapshot']['observed_at_utc'] <= refusal_finished < source_finished
    common_receipts=('native-after_fault.json','source-roles-before.json',
        'source-roles-after_fault.json','support-loop-refused_source.json',
        'refused-source-wss.json','m14-browser-auth-before_start.json',
        'm14-browser-auth-updated_source.json','helper-upgrade.json','m14-final.json')
    for cell in report['scenarios']:
        assert cell['id'] in {'authorization','protocol_boundary'}
        assert cell['operation']['phase']=='blocked' and cell['operation']['apply'] is None
        cell['started_at'],cell['finished_at']=started,refusal_finished
        cell['source_artifact_id'],cell['target_artifact_id']='artifact-1','artifact-2'
        cell['operation']={key:refusal[key] for key in cell['operation']
                           if key not in ('requested_tag','apply','protection')}
        cell['operation'].update({'requested_tag':refusal['release_tag'],
                                  'apply':None,'protection':None})
        cell['serving']=serving(source,'artifact-1',source_ids,before_ids=source_ids,
            support_receipts=('native-after_fault.json','support-loop-refused_source.json',
                              'refused-source-wss.json'))
        cell['synthetic_before']={name:value['before'] for name,value in invariants.items()}
        cell['synthetic_after']={name:fault['app_snapshot']['invariants'][name]['run_hmac']
                                 for name in invariants}
        cell['executor_generation_before']=projected['generation']
        cell['executor_generation_after']=op['executor_generation']
        cell['mutation_count']=0
        cell['conflicting_mutation_count']=0
        names=(('m14-operator-pre.json','m14-operator-refusals.json')
               if cell['id']=='authorization' else ('m14-socket-refusals.json',))
        cell['observer_receipt_sha256']=sha_many(*(names+common_receipts))
        cell['request_attempt_count']=(verified['http_request_count']
            if cell['id']=='authorization' else verified['socket_request_count'])
        assert all(cell['checks'].values())
else:
    scenario['id']=scenario_id
    scenario['started_at']=started
    scenario['finished_at']=source_finished
    scenario_receipts=('native-after.json','source-projection.json')
    if skipped is not None:
        scenario_receipts+=('skipped-image.json','skipped-published.json','helper-upgrade.json')
    if span == 'reboot':
        scenario_receipts+=('m11-before-reboot.json','m11-after-reboot.json',
                            'm11-final.json','updated-source-wss.json','helper-upgrade.json')
    elif span in {'restart', 'migration', 'stale', 'origin', 'realtime'}:
        scenario_receipts+=('helper-upgrade.json',)
    if span == 'm15':
        scenario_receipts+=('helper-upgrade.json','m15-old-journal-before.json',
                            'm15-upgrade-complete.json','m15-old-journal-after.json',
                            'm15-helper-provenance.json',
                            'native-after_fault.json')
    if span == 'long':
        scenario_receipts+=('helper-upgrade.json','m08-long-jobs.json','m08-timeout-held.json',
                            'm08-timeout-recovered.json','m08-timeout-oneoff-cleanup.json',
                            'm08-settled-drained.json',
                            'm08-writer-timeout-commit.json','m08-writer-settled-commit.json')
    scenario['observer_receipt_sha256']=sha_many(*scenario_receipts)
    scenario['source_artifact_id']='artifact-1'
    scenario['target_artifact_id']='artifact-3' if skipped is not None else 'artifact-2'
    template_operation=copy.deepcopy(scenario['operation'])
    operation_keys=set(template_operation)
    scenario['operation']={key:op[key] for key in operation_keys if key not in ('requested_tag','apply','protection')}
    scenario['operation']['requested_tag']=op['release_tag']
    scenario['operation']['apply']={key:op['apply'][key] for key in template_operation['apply']}
    scenario['operation']['protection']={key:op['protection'][key] for key in template_operation['protection']}
    scenario['serving']=serving(target,scenario['target_artifact_id'],target_ids,before_ids=source_ids,
        support_receipts=('native-after.json','source-projection.json'))
    scenario['synthetic_before']={name:value['before'] for name,value in invariants.items()}
    scenario['synthetic_after']={name:value['after'] for name,value in invariants.items()}
    scenario['executor_generation_before']=projected['generation']
    scenario['executor_generation_after']=op['executor_generation']
    if span == 'reboot':
        pre, post = read('m11-before-reboot.json'), read('m11-after-reboot.json')
        scenario['executor_generation_before']=pre['helper_generation']
        scenario['executor_generation_after']=post['helper_generation_after']
        scenario['journey_before']={key: pre[key] for key in ('operation_id','plan_id','request_id','revision')}
        scenario['serving']['observer_receipt_sha256']=sha_many(
            'native-after.json','source-projection.json','updated-source-wss.json')
    if span == 'm15':
        bind_m15_target_wss(root, scenario, scenario_receipts, sha_many)

out=args.output
assert not out.exists()
out.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(out)
