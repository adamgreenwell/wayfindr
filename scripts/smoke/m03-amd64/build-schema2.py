#!/usr/bin/env python3
"""Build one AMD64 M03 cell from two guests' bounded receipts."""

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
sha_many = lambda *names: hashlib.sha256(b''.join((root / n).read_bytes() for n in names)).hexdigest()
pair = json.loads(Path(__file__).parent.parent.joinpath('m01-amd64/release-pairs.json').read_text())['identity']
report = json.loads(args.template.read_text())
assert report['schema'] == 2 and len(report['scenarios']) == 1
assert report['scenarios'][0]['id'] == 'legacy_identity'
assert [x['tag'] for x in report['artifacts']] == [pair['source_tag'], pair['target_tag']]
source, target = read('source-image.json'), read('target-image.json')
projection = read('source-projection.json')
before, after, erased, restored = [read('native-' + stage + '.json')
                                  for stage in ('before', 'after', 'post_erasure', 'restored')]
boot = read('restore-post-restart-boot.json')
source_roles_before = read('source-roles-before.json')['roles']
source_roles_after = read('source-roles-after.json')['roles']
restored_roles = read('restored-roles.json')['roles']
refusal = read('identity-refusal-receipt.json')
guidance = read('identity-guidance.json')
fault = read('release-state-conflict.json')
backup_receipt = read('manual-backup-public.json')
offsite = read('offsite-backup-verified.json')
source_smoke = read('support-loop-refused_source.json')
source_wss = read('refused-source-wss.json')
restore_smoke = read('support-loop-independent_restore.json')
restored_wss = read('restored-wss.json')
compare = read('compare-restored.json')
store_label = 'classic overlay2' if args.store == 'classic' else 'containerd'
assert source['revision'] == pair['source_commit']
assert source['index_digest'] == pair['source_index']
assert source['platform_manifest_digest'] == pair['source_amd64_manifest']
assert source['config_digest'] == pair['source_amd64_config']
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
assert guidance['plan_status'] == 'identity_conflict'
assert {'source_state_identity_mismatch', 'release_identity_conflict'} <= set(guidance['blockers'])
assert guidance['managed_eligible'] is False and guidance['manual_prerequisites_clear'] is False
assert fault['recorded_commit'] == pair['recorded_conflict_commit']
assert fault['running_commit'] == pair['source_commit']
assert fault['semantic_fields_unchanged'] is True
assert refusal['phase'] == 'blocked' and refusal['checkpoint'] == 'plan_reported'
assert refusal['error'] == 'identity_unverified' and refusal['mutation_started'] is False
assert refusal['review_and_start_refused'] == {
    'review': {'status': 409, 'reason': 'plan_not_ready'},
    'start': {'status': 409, 'reason': 'plan_not_ready'}}
assert projection['operator_refusal'] == refusal
assert projection['managed_protection_created'] is False
assert projection['managed_apply_created'] is False
assert projection['helper_version'] == '0.11.1'
assert projection['source_role_ids'] == source_roles_before == source_roles_after
assert source_smoke['stage'] == 'refused_source' and source_smoke['passed'] is True
assert source_smoke['expected_version'] == pair['source_tag']
assert source_wss['stage'] == 'refused_source'
assert all(source_wss[key] is True for key in
           ('configured_wss', 'private_subscription_authenticated',
            'published_nonce_received', 'peer_verification'))
assert restore_smoke['stage'] == 'independent_restore' and restore_smoke['passed'] is True
assert restore_smoke['expected_version'] == pair['source_tag']
assert restored_wss['stage'] == 'independent_restore'
assert all(restored_wss[key] is True for key in
           ('configured_wss', 'private_subscription_authenticated',
            'published_nonce_received', 'peer_verification'))
assert compare['all_nine_invariants_source_matched'] is True
assert backup_receipt['kind'] == 'ordinary_manual_backup'
assert backup_receipt['managed_protection_archive'] is False
assert backup_receipt['offsite_exact_bytes_verified'] is True
assert offsite == {'offsite_exists': True, 'size_and_sha256_match': True}
assert before['machine_id'] != restored['machine_id']
assert before['boot_id'] != restored['boot_id']
assert boot['machine_id'] == restored['machine_id']
assert boot['boot_id'] != restored['boot_id']
assert boot['all_nine_verified'] is True and boot['s3_readiness_verified'] is True
assert boot['reboot_requested_at'] <= boot['reboot_observed_at']
assert all(stage['app_snapshot']['all_nine_verified'] is True
           for stage in (before, after, erased, restored))
started = before['app_snapshot']['observed_at_utc']
finished = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert started < after['app_snapshot']['observed_at_utc'] < finished
assert started <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= finished
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
                                  'wayfindr-m03-amd64-' + refusal['operation_id']))
report['started_at'] = started
report['finished_at'] = finished

for artifact, image, role in zip(report['artifacts'], (source, target), ('source', 'target')):
    assert artifact['tag'] == pair[role + '_tag']
    assert artifact['commit'] == pair[role + '_commit']
    assert artifact['index_digest'] == pair[role + '_index']
    artifact.update({
        'architecture': 'amd64', 'execution_platform': 'linux/amd64',
        'platform_manifest_digest': image['platform_manifest_digest'],
        'config_digest': image['config_digest'],
        'local_image_id': image['local_image_id'],
        'local_image_descriptor': image.get('local_image_descriptor'),
        'execution_reference': 'ghcr.io/adamgreenwell/wayfindr:'
            + artifact['tag'].removeprefix('v') + '@' + image['index_digest'],
        'resolved_at': started if role == 'source' else after['app_snapshot']['observed_at_utc'],
    })

env_source, env_restore = report['environments']
for env in (env_source, env_restore):
    env['architecture'] = 'amd64'
    env['image_store'] = args.store
env_source['boot_id_before'] = env_source['boot_id_after'] = before['boot_id']
env_source['observer_receipt_sha256'] = sha('native-before.json')
env_restore['boot_id_before'] = restored['boot_id']
env_restore['boot_id_after'] = boot['boot_id']
env_restore['reboot_requested_at'] = boot['reboot_requested_at']
env_restore['reboot_observed_at'] = boot['reboot_observed_at']
env_restore['observer_receipt_sha256'] = sha_many(
    'native-restored.json', 'restore-post-restart-boot.json')

invariants = {}
for name, first in before['app_snapshot']['invariants'].items():
    values = {stage: record['app_snapshot']['invariants'][name]
              for stage, record in (('before', before), ('after', after),
                                    ('post_erasure', erased), ('restored', restored))}
    hashes = {stage: value['run_hmac'] for stage, value in values.items()}
    assert all(value['verified'] is True for value in values.values())
    if name == 'erasure_tombstones':
        assert hashes['before'] == hashes['after']
        assert hashes['post_erasure'] == hashes['restored']
        assert hashes['before'] != hashes['post_erasure']
    else:
        assert len(set(hashes.values())) == 1, name
    assert all(value['count'] == first['count'] for value in values.values())
    invariants[name] = {**hashes, 'count': first['count'], 'verified': True}
assert len(invariants) == 9
report['synthetic']['fixture_id'] = str(uuid.uuid5(
    uuid.NAMESPACE_URL, 'wayfindr-m03-amd64-fixture-' + before['app_snapshot']['run_id']))
report['synthetic']['invariants'] = invariants
report['synthetic']['erased_content_absent'] = True

backup = report['backup']
backup.update({
    'archive_bytes': backup_receipt['archive_bytes'],
    'archive_sha256': backup_receipt['archive_sha256'],
    'manifest_sha256': backup_receipt['manifest_sha256'],
    'installation_identity_sha256': invariants['installation_identity']['before'],
    'observer_receipt_sha256': sha_many(
        'manual-backup-public.json', 'offsite-backup-verified.json',
        'native-post_erasure.json'),
})
assert backup['local_disks'] == backup['remote_disks'] == 1


def serving(ids, observed_image, before_ids=None, receipts=()):
    value = copy.deepcopy(report['scenarios'][0]['serving'])
    value['artifact_id'] = 'artifact-1'
    value['posture'] = 'previous'
    value['support_loop_verified'] = True
    value['observer_receipt_sha256'] = sha_many(*receipts)
    for role, entry in value['services'].items():
        entry['before_id'] = ids[role] if before_ids is None else before_ids[role]
        entry['after_id'] = ids[role]
        entry['image_digest'] = observed_image['local_image_id']
        entry['platform_manifest_digest'] = (observed_image['platform_manifest_digest']
                                              if args.store == 'containerd' else None)
        entry['healthy'] = True
        entry['process_verified'] = True
    return value


restored_ids = {role: entry['container_id'] for role, entry in restored_roles.items()}
assert set(source_roles_before) == set(restored_ids) == {
    'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
assert all(restored_ids[role] != source_roles_before[role] for role in restored_ids)
assert all(entry['process_verified'] and entry['state'] == 'running'
           and entry['local_image_id'] == source['local_image_id']
           for entry in restored_roles.values())
restore = report['restore']
restore['archive_sha256'] = backup_receipt['archive_sha256']
restore['installation_identity_sha256'] = invariants['installation_identity']['before']
restore['observer_receipt_sha256'] = sha_many(
    'native-restored.json', 'restored-roles.json', 'restored-wss.json',
    'support-loop-independent_restore.json', 'restore-post-restart-boot.json')
restore['serving'] = serving(restored_ids, source, receipts=(
    'native-restored.json', 'restored-roles.json', 'restored-wss.json',
    'support-loop-independent_restore.json', 'restore-post-restart-boot.json'))

scenario = report['scenarios'][0]
op = projection['operation']
assert op['operation_id'] == refusal['operation_id']
scenario.update({
    'started_at': started,
    'finished_at': after['app_snapshot']['observed_at_utc'],
    'executor_generation_before': projection['generation'],
    'executor_generation_after': projection['generation'],
    'helper_before': '0.11.1', 'helper_after': '0.11.1',
    'observer_receipt_sha256': sha_many(
        'identity-refusal-receipt.json', 'identity-guidance.json',
        'release-state-conflict.json', 'source-roles-before.json',
        'source-roles-after.json', 'refused-source-wss.json', 'native-after.json'),
    'operation': {
        'operation_id': op['operation_id'], 'request_id': op['request_id'],
        'plan_id': op['plan_id'], 'phase': op['phase'],
        'checkpoint': op['checkpoint'], 'error': op['error'],
        'mutation_started': op['mutation_started'], 'revision': op['revision'],
        'requested_tag': op['release_tag'], 'source': None, 'target': None,
        'apply': None, 'protection': None,
    },
    'serving': serving(source_roles_after, source, source_roles_before,
                       ('native-after.json', 'support-loop-refused_source.json',
                        'source-roles-after.json', 'refused-source-wss.json')),
    'synthetic_before': {name: value['before'] for name, value in invariants.items()},
    'synthetic_after': {name: value['after'] for name, value in invariants.items()},
})
assert scenario['mutation_count'] == 0 and scenario['request_attempt_count'] == 3
assert scenario['target_artifact_id'] == 'artifact-2'
assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
