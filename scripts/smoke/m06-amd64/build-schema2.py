#!/usr/bin/env python3
"""Bind one AMD64 M06 fault to a separate clean update and independent restore."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
parser.add_argument('--kind', choices=('disk', 'backup'), required=True)
args = parser.parse_args()
root = args.evidence_dir
read = lambda name: json.loads((root / name).read_text())
sha = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
repo = Path(__file__).resolve().parents[3]
pair = json.loads((repo / 'scripts/smoke/m01-amd64/release-pairs.json').read_text())['patch']
template = json.loads(args.template.read_text())
scenario_id = args.kind + '_failure'
assert template['schema'] == 2 and template['claim'] == 'qualification'
assert [scenario['id'] for scenario in template['scenarios']] == [scenario_id]
assert [artifact['tag'] for artifact in template['artifacts']] == [pair['source_tag'], pair['target_tag']]
with tempfile.TemporaryDirectory(prefix='m06-clean-context-') as temp:
    clean_path = Path(temp) / 'clean-context.json'
    m01_template = repo / ('docs/self-hosting/evidence/managed-update/'
        '2026-12-04-m01-stable-patch-arm64-' + args.store + '-schema2.json')
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
        '--evidence-dir', str(root), '--template', str(m01_template),
        '--output', str(clean_path), '--store', args.store, '--span', 'patch'],
        check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean_path.read_text())

source = read('source-image.json')
target = read('target-image.json')
projected = read('source-projection.json')
fault = read('fault-refusal.json')
injection = read('fault-injection.json')
before, after_fault, after, erased, restored = (
    read('native-' + stage + '.json') for stage in
    ('before', 'after_fault', 'after', 'post_erasure', 'restored'))
roles_before = read('source-roles-before.json')['roles']
roles_after_fault = read('source-roles-after_fault.json')['roles']
roles_after = read('source-roles-after.json')['roles']
roles_after_cleanup = read('source-roles-after_cleanup.json')['roles']
oneoff_cleanup = read('fault-oneoff-cleanup.json')
support, wss = read('support-loop-refused_source.json'), read('refused-source-wss.json')
boot = read('restore-post-restart-boot.json')

assert fault['schema'] == injection['schema'] == 1
assert fault['kind'] == injection['kind'] == scenario_id
assert fault['injection'] == injection
assert fault['helper_version'] == projected['helper_version'] == '0.11.0'
assert fault['generation'] == projected['generation'] == projected['operation']['executor_generation']
assert str(uuid.UUID(fault['generation'])) == fault['generation']
assert fault['source_role_ids'] == roles_before == roles_after_fault == roles_after == roles_after_cleanup
assert oneoff_cleanup == {
    'schema': 1, 'kind': 'fault_oneoff_cleanup',
    'fault_kind': scenario_id, 'fault_operation_id': fault['operation']['operation_id'],
    'expected_exited_backup_oneoff_removed': True,
    'five_source_roles_preserved': True, 'no_other_oneoffs': True,
    'custody_files_unchanged': True}
assert roles_before == projected['source_role_ids']
assert len(roles_before) == len(set(roles_before.values())) == 5
assert fault['source_serving_verified'] is True
assert fault['start_replayed'] is False and fault['protective_archive_created'] is False
assert fault['failed_protection'] == {
    'phase': 'resuming', 'custody_verified': False, 'services_recovered': True,
    'hold_owned': False, 'archive_sha256': None, 'manifest_sha256': None,
    'archive_bytes': None}
assert before['machine_id'] == after_fault['machine_id'] == after['machine_id']
assert before['boot_id'] == after_fault['boot_id'] == after['boot_id']
assert before['machine_id'] != restored['machine_id']
assert boot['machine_id'] == restored['machine_id'] and boot['boot_id'] != restored['boot_id']
assert boot['all_nine_verified'] is True and boot['s3_readiness_verified'] is True
assert boot['reboot_requested_at'] <= boot['reboot_observed_at']
assert all(record['app_snapshot']['all_nine_verified'] is True for record in
           (before, after_fault, after, erased, restored))
assert all(record['local_origin_route'] is True and record['host_default_tls_verified'] is True
           for record in (before, after_fault, after, erased, restored))
assert support['stage'] == wss['stage'] == 'refused_source'
assert support['passed'] is True and support['expected_version'] == pair['source_tag']
assert all(wss[key] is True for key in
           ('configured_wss', 'private_subscription_authenticated',
            'published_nonce_received', 'peer_verification'))
assert source['revision'] == pair['source_commit']
assert source['index_digest'] == pair['source_index']
assert target == projected['target_image']
assert target['revision'] == pair['target_commit']
assert target['index_digest'] == pair['target_index']
assert target['platform_manifest_digest'] == pair['target_amd64_manifest']
assert target['config_digest'] == pair['target_amd64_config']
assert source['platform'] == target['platform'] == 'linux/amd64'
store_label = 'classic overlay2' if args.store == 'classic' else 'containerd'
assert source['store'] == target['store'] == store_label

op = fault['operation']
clean_op = projected['operation']
ids = (op['operation_id'], clean_op['operation_id'])
assert all(str(uuid.UUID(value)) == value for value in ids) and ids[0] != ids[1]
assert op['phase'] == 'failed_safe' and op['checkpoint'] == 'previous_serving_verified'
assert op['error'] == ('custody_failed' if args.kind == 'disk' else 'backup_failed')
assert op['requested_tag'] == clean_op['release_tag'] == pair['target_tag']
assert op['source'] == clean_op['source'] and op['target'] == clean_op['target']
assert op['mutation_started'] is False and op['protection'] is None
assert op['apply']['phase'] == 'fallback' and op['apply']['error'] == op['error']
assert op['apply']['migration_started'] is False and op['apply']['migration_verified'] is False
assert op['apply']['configuration_committed'] is False
assert op['apply']['services_verified'] is True and op['apply']['origin_verified'] is True
assert clean_op['phase'] == 'succeeded' and clean_op['checkpoint'] == 'serving_verified'
assert clean_op['protection']['phase'] == 'retained' and clean_op['protection']['custody_verified'] is True
assert clean_op['apply']['migration_started'] and clean_op['apply']['migration_verified']
assert projected['active_operation'] is None
if args.kind == 'disk':
    assert injection['scope'] == 'helper_protection_tmpfs'
    assert injection['quota_bytes'] == 16 * 1024 * 1024
    assert 0 < injection['custody_free_bytes_before_start'] < 64 * 1024 * 1024
    assert injection['root_disk_headroom_verified'] is True
else:
    assert injection['scope'] == 'separate_backup_s3_gateway'
    assert all(injection[key] is True for key in
               ('backup_gateway_inactive', 'attachment_gateway_active',
                'direct_backup_transport_denied', 'ordinary_offsite_backup_before'))
    for stage in ('before', 'after_fault'):
        ordinary = read('ordinary-backup-' + stage + '.json')
        assert ordinary['stage'] == stage and ordinary['source_tag'] == pair['source_tag']
        assert ordinary['offsite_exact_bytes_verified'] is True
        assert ordinary['managed_protection_archive'] is False
        assert ordinary['archive_bytes'] > 1000
    offsite = read('protective-offsite-verified.json')
    assert offsite['operation_id'] == clean_op['operation_id']
    assert offsite['offsite_exact_bytes_verified'] is True
    assert offsite['archive_sha256'] == clean_op['protection']['archive_sha256']
    assert offsite['archive_bytes'] == clean_op['protection']['archive_bytes']
    assert clean_op['protection']['offsite_uploaded'] is True
    assert clean_op['protection']['offsite_verification'] == 'existence-and-size'

invariants = report['synthetic']['invariants']
assert len(invariants) == 9
for name, first in before['app_snapshot']['invariants'].items():
    fault_value = after_fault['app_snapshot']['invariants'][name]
    assert first['verified'] is True and fault_value['verified'] is True
    assert first['run_hmac'] == fault_value['run_hmac'] == invariants[name]['before']
    assert first['count'] == fault_value['count'] == invariants[name]['count']
    assert invariants[name]['before'] == invariants[name]['after']
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert report['backup']['local_disks'] == report['backup']['remote_disks'] == 1
assert report['restore']['serving']['artifact_id'] == 'artifact-1'

started = before['app_snapshot']['observed_at_utc']
fault_finished = after_fault['app_snapshot']['observed_at_utc']
clean_finished = projected['support_loop_completed_at']
finished = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert started < fault_finished < clean_finished < finished
assert started <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= finished
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
    'wayfindr-m06-amd64-' + args.kind + '-' + op['operation_id']))
report['started_at'], report['finished_at'] = started, finished
source_env = report['environments'][0]
source_env['observer_receipt_sha256'] = sha_many(
    'native-before.json', 'native-after_fault.json', 'native-after.json')
assert source_env['architecture'] == 'amd64' and source_env['image_store'] == args.store
restore_env = report['environments'][1]
assert restore_env['architecture'] == 'amd64' and restore_env['image_store'] == args.store
assert restore_env['boot_id_before'] == restored['boot_id']
assert restore_env['boot_id_after'] == boot['boot_id']
restore_env['reboot_requested_at'] = boot['reboot_requested_at']
restore_env['reboot_observed_at'] = boot['reboot_observed_at']

scenario = copy.deepcopy(template['scenarios'][0])
assert scenario['source_artifact_id'] == 'artifact-1'
assert scenario['target_artifact_id'] == 'artifact-2'
assert set(op) == set(scenario['operation'])
scenario['started_at'], scenario['finished_at'] = started, fault_finished
receipt_names = ['fault-injection.json', 'fault-refusal.json', 'native-after_fault.json',
                 'source-roles-before.json', 'source-roles-after_fault.json',
                 'source-roles-after_cleanup.json', 'fault-oneoff-cleanup.json',
                 'support-loop-refused_source.json', 'refused-source-wss.json']
if args.kind == 'backup':
    receipt_names += ['ordinary-backup-before.json', 'ordinary-backup-after_fault.json']
scenario['observer_receipt_sha256'] = sha_many(*receipt_names)
scenario['operation'] = op
scenario['helper_before'] = scenario['helper_after'] = fault['helper_version']
scenario['executor_generation_before'] = scenario['executor_generation_after'] = fault['generation']
scenario['synthetic_before'] = {name: value['before'] for name, value in invariants.items()}
scenario['synthetic_after'] = {name: value['after'] for name, value in invariants.items()}
scenario['request_attempt_count'] = 1
scenario['mutation_count'] = scenario['conflicting_mutation_count'] = 0
serving = copy.deepcopy(report['scenarios'][0]['serving'])
serving['posture'] = 'previous'
serving['artifact_id'] = 'artifact-1'
serving['observer_receipt_sha256'] = scenario['observer_receipt_sha256']
for role, value in serving['services'].items():
    value['before_id'] = roles_before[role]
    value['after_id'] = roles_after_fault[role]
    value['image_digest'] = source['local_image_id']
    value['platform_manifest_digest'] = (source['platform_manifest_digest']
                                         if args.store == 'containerd' else None)
    value['healthy'] = value['process_verified'] = True
scenario['serving'] = serving
report['scenarios'] = [scenario]
if args.kind == 'backup':
    report['backup']['observer_receipt_sha256'] = sha_many(
        'native-post_erasure.json', 'protective-offsite-verified.json')

assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
