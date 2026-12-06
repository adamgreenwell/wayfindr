#!/usr/bin/env python3
"""Build two bounded AMD64 M05 cells from one source and one restore VM."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
args = parser.parse_args()
root = args.evidence_dir
read = lambda name: json.loads((root / name).read_text())
sha = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
pairs = json.loads(Path(__file__).parent.parent.joinpath('m01-amd64/release-pairs.json').read_text())
pair = pairs['patch']
previous = pairs['minor']
report = json.loads(args.template.read_text())
assert report['schema'] == 2 and report['claim'] == 'qualification'
assert [scenario['id'] for scenario in report['scenarios']] == ['metadata_failure', 'pull_failure']
assert [artifact['tag'] for artifact in report['artifacts']] == [pair['source_tag'], pair['target_tag']]
assert pair['source_tag'] == previous['target_tag'] == 'v1.7.0'
assert pair['target_tag'] == 'v1.7.1'
store_label = 'classic overlay2' if args.store == 'classic' else 'containerd'
source, projected = read('source-image.json'), read('source-projection.json')
target = projected['target_image']
metadata, pull = read('metadata-refusal.json'), read('pull-refusal.json')
pull_post_start = read('pull-after-start-uncached.json')
roles_before = read('source-roles-before.json')['roles']
roles_metadata = read('source-roles-after_metadata.json')['roles']
roles_proxy = read('source-roles-after_proxy.json')['roles']
roles_pull = read('source-roles-after_pull.json')['roles']
roles_final = read('source-roles-after.json')['roles']
metadata_smoke, metadata_wss = read('support-loop-refused_metadata.json'), read('refused-metadata-wss.json')
source_smoke, source_wss = read('support-loop-refused_source.json'), read('refused-source-wss.json')
restore_smoke, restore_wss = read('support-loop-independent_restore.json'), read('restored-wss.json')
restore_roles = read('restored-roles.json')['roles']
compare = read('compare-restored.json')
boot = read('restore-post-restart-boot.json')
before, after_metadata, after_pull, after, erased, restored = (
    read('native-' + stage + '.json') for stage in
    ('before', 'after_metadata', 'after_pull', 'after', 'post_erasure', 'restored'))
assert all(record['app_snapshot']['all_nine_verified'] is True for record in
           (before, after_metadata, after_pull, after, erased, restored))
assert all(record['local_origin_route'] is True and record['host_default_tls_verified'] is True
           for record in (before, after_metadata, after_pull, after, erased, restored))
assert before['machine_id'] == after_metadata['machine_id'] == after_pull['machine_id'] == after['machine_id']
assert before['machine_id'] != restored['machine_id']
assert before['boot_id'] == after_metadata['boot_id'] == after_pull['boot_id'] == after['boot_id']
assert before['boot_id'] != restored['boot_id']
assert boot['machine_id'] == restored['machine_id'] and boot['boot_id'] != restored['boot_id']
assert boot['all_nine_verified'] is True and boot['s3_readiness_verified'] is True
assert boot['reboot_requested_at'] <= boot['reboot_observed_at']
for smoke, stage in ((metadata_smoke, 'refused_metadata'), (source_smoke, 'refused_source')):
    assert smoke['stage'] == stage and smoke['passed'] is True
    assert smoke['expected_version'] == pair['source_tag']
assert restore_smoke['stage'] == 'independent_restore' and restore_smoke['passed'] is True
assert restore_smoke['expected_version'] == pair['source_tag']
for receipt, stage in ((metadata_wss, 'refused_metadata'),
                       (source_wss, 'refused_source'), (restore_wss, 'independent_restore')):
    assert receipt['stage'] == stage
    assert all(receipt[key] is True for key in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))

assert source['revision'] == pair['source_commit']
assert source['index_digest'] == pair['source_index']
assert source['platform_manifest_digest'] == previous['target_amd64_manifest']
assert source['config_digest'] == previous['target_amd64_config']
assert target['revision'] == pair['target_commit']
assert target['index_digest'] == pair['target_index']
assert target['platform_manifest_digest'] == pair['target_amd64_manifest']
assert target['config_digest'] == pair['target_amd64_config']
for image in (source, target):
    assert image['platform'] == 'linux/amd64' and image['store'] == store_label
    assert image['local_image_id'] == (image['config_digest'] if args.store == 'classic'
                                       else image['index_digest'])
    descriptor = image.get('local_image_descriptor')
    if args.store == 'classic':
        assert descriptor is None
    else:
        assert descriptor['digest'] == image['index_digest']
        assert descriptor['mediaType'] == 'application/vnd.oci.image.index.v1+json'
        assert isinstance(descriptor['size'], int) and descriptor['size'] > 0
assert set(roles_before) == set(roles_metadata) == set(roles_proxy) == set(roles_pull) == set(roles_final) == set(projected['source_role_ids'])
assert len(roles_before) == 5 and len(set(roles_before.values())) == 5
assert roles_before == roles_metadata == roles_proxy == roles_pull == roles_final == projected['source_role_ids']
assert metadata['schema'] == pull['schema'] == 1
assert metadata['kind'] == 'metadata_failure' and pull['kind'] == 'pull_failure'
assert metadata['helper_version'] == pull['helper_version'] == projected['helper_version'] == '0.11.0'
generations = (metadata['generation'], pull['generation'], projected['generation'])
assert all(str(uuid.UUID(value)) == value for value in generations)
assert generations[0] == generations[1] == generations[2]
assert metadata['source_role_ids'] == pull['source_role_ids'] == roles_before
assert metadata['direct_denial_exit'] == 7 and metadata['transport_denial_observed'] is True
assert pull['target_uncached'] is True and pull['direct_pull_denied'] is True
assert pull['target_uncached_after_start'] is True
assert pull['failed_protection'] == {
    'phase': 'resuming', 'custody_verified': False, 'services_recovered': True,
    'hold_owned': False, 'archive_sha256': None, 'manifest_sha256': None,
    'archive_bytes': None, 'offsite_uploaded': None, 'offsite_verification': None}
assert pull_post_start == {
    'schema': 1, 'scope': 'docker_daemon_https_proxy_127_0_0_1_9',
    'operation_id': pull['operation']['operation_id'], 'phase': 'failed_safe',
    'checkpoint': 'previous_serving_verified',
    'proxy_enabled_at_observation': True, 'target_uncached_after_start': True}
assert pull['start_replayed'] is False and pull['protective_archive_created'] is False
assert metadata['source_serving_verified'] is True and pull['source_serving_verified'] is True
assert compare['all_nine_invariants_source_matched'] is True
meta_op, pull_op, clean_op = metadata['operation'], pull['operation'], projected['operation']
operation_ids = (meta_op['operation_id'], pull_op['operation_id'], clean_op['operation_id'])
assert all(str(uuid.UUID(value)) == value for value in operation_ids)
assert len(set(operation_ids)) == 3
assert clean_op['executor_generation'] == generations[0]
for op, template in ((meta_op, report['scenarios'][0]['operation']),
                     (pull_op, report['scenarios'][1]['operation'])):
    assert set(op) == set(template) and op['requested_tag'] == pair['target_tag']
    assert op['revision'] >= 1 and op['mutation_started'] is False
assert meta_op['phase'] == 'blocked' and meta_op['checkpoint'] == 'prepare_started'
assert meta_op['error'] == 'prepare_failed' and meta_op['plan_id'] is None
assert all(meta_op[key] is None for key in ('source', 'target', 'apply', 'protection'))
assert pull_op['phase'] == 'failed_safe' and pull_op['checkpoint'] == 'previous_serving_verified'
assert pull_op['error'] == 'artifact_verification_failed' and pull_op['protection'] is None
assert pull_op['source'] == {'version': pair['source_tag'][1:], 'commit': pair['source_commit']}
assert pull_op['target'] == {'tag': pair['target_tag'], 'version': pair['target_tag'][1:],
                             'commit': pair['target_commit'], 'image_digest': pair['target_index']}
assert pull_op['apply']['phase'] == 'fallback'
assert pull_op['apply']['migration_started'] is False
assert pull_op['apply']['services_verified'] is True and pull_op['apply']['origin_verified'] is True
assert pull_op['apply']['configuration_committed'] is False
assert clean_op['phase'] == 'succeeded' and clean_op['checkpoint'] == 'serving_verified'
assert clean_op['release_tag'] == pair['target_tag'] and clean_op['mutation_started'] is True
assert clean_op['source'] == pull_op['source'] and clean_op['target'] == pull_op['target']
assert clean_op['apply']['phase'] == 'verified' and clean_op['protection']['phase'] == 'retained'
assert clean_op['apply']['migration_started'] and clean_op['apply']['migration_verified']
assert clean_op['apply']['services_verified'] and clean_op['apply']['origin_verified']
assert clean_op['protection']['custody_verified'] is True
assert projected['active_operation'] is None and projected['support_loop']['passed'] is True
assert projected['support_loop']['expected_version'] == pair['target_tag']

started = before['app_snapshot']['observed_at_utc']
metadata_finished = after_metadata['app_snapshot']['observed_at_utc']
pull_finished = after_pull['app_snapshot']['observed_at_utc']
clean_finished = projected['support_loop_completed_at']
finished = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert started < metadata_finished < pull_finished < clean_finished < finished
assert started <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= finished
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
    'wayfindr-m05-amd64-' + metadata['operation']['operation_id'] + '-' + pull['operation']['operation_id']))
report['started_at'], report['finished_at'] = started, finished

source_artifact = copy.deepcopy(report['artifacts'][0])
source_artifact.update({'id': 'artifact-1', 'resolved_at': started,
    'architecture': 'amd64', 'execution_platform': 'linux/amd64',
    'index_digest': source['index_digest'], 'platform_manifest_digest': source['platform_manifest_digest'],
    'config_digest': source['config_digest'], 'local_image_id': source['local_image_id'],
    'local_image_descriptor': source.get('local_image_descriptor'),
    'execution_reference': 'ghcr.io/adamgreenwell/wayfindr:1.7.0@' + source['index_digest']})
target_artifact = copy.deepcopy(report['artifacts'][1])
target_artifact.update({'id': 'artifact-2',
    'resolved_at': datetime.fromtimestamp(projected['target_artifact']['resolved_at'],
                                           timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    'architecture': 'amd64', 'execution_platform': 'linux/amd64',
    'index_digest': target['index_digest'], 'platform_manifest_digest': target['platform_manifest_digest'],
    'config_digest': target['config_digest'], 'local_image_id': target['local_image_id'],
    'local_image_descriptor': target.get('local_image_descriptor'),
    'manifest_sha256': projected['target_artifact']['manifest_sha256'],
    'history_sha256': projected['target_artifact']['history_sha256'],
    'actions_sha256': projected['target_artifact']['actions_sha256'],
    'execution_reference': 'ghcr.io/adamgreenwell/wayfindr:1.7.1@' + target['index_digest']})
report['artifacts'] = [source_artifact, target_artifact]
source_env, restore_env = report['environments']
source_env['architecture'] = restore_env['architecture'] = 'amd64'
source_env['image_store'] = restore_env['image_store'] = args.store
source_env['boot_id_before'] = source_env['boot_id_after'] = before['boot_id']
source_env['observer_receipt_sha256'] = sha_many('native-before.json', 'native-after_metadata.json',
                                                'native-after_pull.json')
restore_env['boot_id_before'] = restored['boot_id']
restore_env['boot_id_after'] = boot['boot_id']
restore_env['reboot_requested_at'] = boot['reboot_requested_at']
restore_env['reboot_observed_at'] = boot['reboot_observed_at']
restore_env['observer_receipt_sha256'] = sha_many('native-restored.json',
                                                  'restore-post-restart-boot.json')

invariants = {}
for name, first in before['app_snapshot']['invariants'].items():
    values = {stage: record['app_snapshot']['invariants'][name] for stage, record in
              (('before', before), ('after_metadata', after_metadata), ('after_pull', after_pull),
               ('after', after), ('post_erasure', erased), ('restored', restored))}
    assert all(value['verified'] is True for value in values.values())
    hashes = {stage: value['run_hmac'] for stage, value in values.items()}
    assert hashes['before'] == hashes['after_metadata'] == hashes['after_pull'] == hashes['after']
    if name == 'erasure_tombstones':
        assert hashes['post_erasure'] == hashes['restored'] and hashes['before'] != hashes['post_erasure']
    else:
        assert hashes['before'] == hashes['post_erasure'] == hashes['restored']
    assert all(value['count'] == first['count'] for value in values.values())
    invariants[name] = {stage: hashes[stage] for stage in ('before', 'after', 'post_erasure', 'restored')}
    invariants[name].update({'count': first['count'], 'verified': True})
report['synthetic']['fixture_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
    'wayfindr-m05-amd64-fixture-' + before['app_snapshot']['run_id']))
report['synthetic']['invariants'] = invariants
report['synthetic']['erased_content_absent'] = True

protection = clean_op['protection']
backup = report['backup']
backup.update({'source_artifact_id': 'artifact-1',
    'installation_identity_sha256': invariants['installation_identity']['before'],
    'archive_sha256': protection['archive_sha256'], 'manifest_sha256': protection['manifest_sha256'],
    'archive_bytes': protection['archive_bytes'],
    'local_disks': protection['local_attachment_disks'],
    'remote_disks': protection['external_attachment_disks'],
    'observer_receipt_sha256': sha('native-post_erasure.json')})
assert backup['archive_sha256'] and backup['manifest_sha256']
assert backup['local_disks'] == backup['remote_disks'] == 1

source_ids, target_ids = projected['source_role_ids'], projected['target_role_ids']
restored_ids = {role: value['container_id'] for role, value in restore_roles.items()}
assert set(source_ids) == set(target_ids) == set(restored_ids) == set(roles_before)
assert all(source_ids[role] != target_ids[role] for role in source_ids)
assert all(restored_ids[role] != source_ids[role] for role in source_ids)
assert all(value['process_verified'] and value['state'] == 'running' and
           value['local_image_id'] == source['local_image_id'] for value in restore_roles.values())

def serving(image, artifact_id, before_ids, after_ids, *receipts):
    value = copy.deepcopy(report['scenarios'][0]['serving'])
    value['posture'] = 'target' if artifact_id == 'artifact-2' else 'previous'
    value['artifact_id'] = artifact_id
    value['observer_receipt_sha256'] = sha_many(*receipts)
    value['support_loop_verified'] = True
    for role, entry in value['services'].items():
        entry.update({'before_id': before_ids[role], 'after_id': after_ids[role],
                      'image_digest': image['local_image_id'],
                      'platform_manifest_digest': image['platform_manifest_digest']
                          if args.store == 'containerd' else None,
                      'healthy': True, 'process_verified': True})
    return value

restore = report['restore']
restore.update({'artifact_id': 'artifact-1',
    'installation_identity_sha256': invariants['installation_identity']['before'],
    'archive_sha256': protection['archive_sha256'],
    'observer_receipt_sha256': sha_many('native-restored.json',
        'support-loop-independent_restore.json', 'restored-roles.json', 'restored-wss.json',
        'restore-post-restart-boot.json'),
    'serving': serving(source, 'artifact-1', restored_ids, restored_ids,
        'native-restored.json', 'support-loop-independent_restore.json',
        'restored-roles.json', 'restored-wss.json', 'restore-post-restart-boot.json')})

for scenario, receipt, observed, ids, receipt_names, scenario_started, scenario_finished in (
    (report['scenarios'][0], metadata, after_metadata, roles_metadata,
     ('metadata-refusal.json', 'native-after_metadata.json', 'source-roles-after_metadata.json',
      'support-loop-refused_metadata.json', 'refused-metadata-wss.json'),
     started, metadata_finished),
    (report['scenarios'][1], pull, after_pull, roles_pull,
     ('pull-refusal.json', 'pull-after-start-uncached.json',
      'native-after_pull.json', 'source-roles-after_pull.json',
      'source-roles-after_proxy.json', 'support-loop-refused_source.json',
      'refused-source-wss.json'),
     metadata_finished, pull_finished),
):
    scenario['started_at'], scenario['finished_at'] = scenario_started, scenario_finished
    scenario['observer_receipt_sha256'] = sha_many(*receipt_names)
    scenario['source_artifact_id'], scenario['target_artifact_id'] = 'artifact-1', 'artifact-2'
    scenario['operation'] = receipt['operation']
    scenario['helper_before'] = scenario['helper_after'] = receipt['helper_version']
    scenario['executor_generation_before'] = scenario['executor_generation_after'] = receipt['generation']
    scenario['synthetic_before'] = {name: value['before'] for name, value in invariants.items()}
    scenario['synthetic_after'] = {name: value['after'] for name, value in invariants.items()}
    scenario['serving'] = serving(source, 'artifact-1', roles_before, ids, *receipt_names)
    scenario['request_attempt_count'] = 1
    scenario['mutation_count'] = 0
    scenario['conflicting_mutation_count'] = 0

assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
