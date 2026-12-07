#!/usr/bin/env python3
"""Bind three observed AMD64 helper restarts to one successful case and restore."""

import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import tempfile
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
root = args.evidence_dir
repo = Path(__file__).resolve().parents[3]
read = lambda name: json.loads((root / name).read_text())
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
with tempfile.TemporaryDirectory(prefix='m10-context-') as temp:
    clean = Path(temp) / 'successful-context.json'
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
                    '--evidence-dir', str(root), '--template', str(args.template),
                    '--store', args.store, '--span', 'restart', '--output', str(clean)],
                   check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean.read_text())

template = json.loads(args.template.read_text())
assert template['schema'] == 2 and template['scenarios'][0]['id'] == 'helper_restart'
before, prepared, fault, after, erased, restored = (
    read('native-' + stage + '.json') for stage in
    ('before', 'after_preparation', 'after_fault', 'after', 'post_erasure', 'restored'))
preparation = read('m10-preparation.json')
pre = read('m10-pre-migration.json')
cleanup = read('m10-oneoff-cleanup.json')
source_image = read('source-image.json')
migration = read('m10-possible-migration.json')
projected = read('source-projection.json')
boot = read('restore-post-restart-boot.json')
source_support, source_wss = read('support-loop-refused_source.json'), read('refused-source-wss.json')
upgrade = read('helper-upgrade.json')
assert upgrade['helper_version'] == projected['helper_version'] == '0.11.1'
assert before['machine_id'] == prepared['machine_id'] == fault['machine_id'] == after['machine_id']
assert before['boot_id'] == prepared['boot_id'] == fault['boot_id'] == after['boot_id']
assert restored['machine_id'] != before['machine_id']
assert boot['machine_id'] == restored['machine_id'] and boot['boot_id'] != restored['boot_id']
assert boot['all_nine_verified'] is True and boot['s3_readiness_verified'] is True
assert all(value['app_snapshot']['all_nine_verified'] is True for value in
           (before, prepared, fault, after, erased, restored))
assert all(value['local_origin_route'] is True and value['host_default_tls_verified'] is True
           for value in (before, prepared, fault, after, erased, restored))
for name, invariant in report['synthetic']['invariants'].items():
    for stage in (prepared, fault):
        observed = stage['app_snapshot']['invariants'][name]
        assert observed['verified'] is True and observed['count'] == invariant['count']
        assert observed['run_hmac'] == invariant['before'] == invariant['after']
assert len(report['synthetic']['invariants']) == 9
assert source_support['stage'] == source_wss['stage'] == 'refused_source'
assert source_support['passed'] is True and source_support['expected_version'] == 'v1.7.1'
assert all(source_wss[key] is True for key in
           ('configured_wss', 'private_subscription_authenticated',
            'published_nonce_received', 'peer_verification'))

ids = [entry['operation_id'] for entry in (preparation, pre, migration)]
assert len(set(ids)) == 3 and all(str(uuid.UUID(value)) == value for value in ids)
assert ids[-1] == projected['operation']['operation_id']
for entry, expected, mutated in ((preparation, 'prepare_started', False),
                                 (pre, 'data_protected', False),
                                 (migration, 'migration_intent', True)):
    assert entry['schema'] == 1 and entry['checkpoint_before'] == expected
    assert entry['phase_after'] == ('reconciliation_required' if expected == 'prepare_started'
                                    else 'recovery_required')
    assert entry['generation_before'] != entry['generation_after']
    assert all(str(uuid.UUID(entry[key])) == entry[key] for key in
               ('generation_before', 'generation_after', 'request_id'))
    assert entry['revision_before'] < entry['revision_after'] <= entry['revision_terminal']
    assert entry['mutation_started_at_interruption'] is mutated
    assert entry['operation_id'] != entry['generation_before']
assert preparation['plan_id'] is None and preparation['phase_terminal'] == 'blocked'
assert preparation['error_terminal'] == 'interrupted_prepare'
assert preparation['source_data_verified'] is True and preparation['explicit_reconcile'] is True
assert pre['phase_terminal'] == 'failed_safe' and pre['checkpoint_terminal'] == 'previous_serving_verified'
assert pre['custody_verified'] is True and pre['protection_hold_owned'] is True
assert pre['archive_preserved'] is True and pre['explicit_recover_apply'] is True
assert pre['source_data_verified'] is True and pre['source_support_verified'] is True
assert pre['oneoff']['name'] == 'wayfindr-updater-apply-assess-' + pre['operation_id']
assert pre['oneoff']['running'] is False and pre['oneoff']['exit_code'] == 0
assert pre['oneoff']['restart_count'] == 0 and pre['oneoff_identity_preserved'] is True
assert set(cleanup) == {'schema', 'operation_id', 'oneoff_id', 'oneoff_image_id',
                        'backup_oneoff_name', 'backup_oneoff_id',
                        'backup_oneoff_image_id', 'backup_oneoff_running',
                        'backup_oneoff_exit_code', 'backup_oneoff_restart_count',
                        'archive_sha256',
                        'early_receipt_sha256', 'source_role_ids',
                        'exact_exited_oneoff_removed', 'five_source_roles_preserved',
                        'exact_exited_backup_oneoff_removed', 'archive_custody_preserved',
                        'no_unrecognized_source_role_oneoffs', 'operation_unchanged',
                        'early_receipts_unchanged'}
assert cleanup['schema'] == 1 and cleanup['operation_id'] == pre['operation_id']
assert cleanup['oneoff_id'] == pre['oneoff']['id']
assert cleanup['oneoff_image_id'] == pre['oneoff']['image_id']
assert cleanup['backup_oneoff_name'] == 'wayfindr-updater-backup-' + pre['operation_id']
assert cleanup['backup_oneoff_id'] != cleanup['oneoff_id']
assert re.fullmatch(r'[0-9a-f]{64}', cleanup['backup_oneoff_id'])
assert cleanup['backup_oneoff_image_id'] == source_image['local_image_id']
assert cleanup['backup_oneoff_running'] is False
assert type(cleanup['backup_oneoff_exit_code']) is int and cleanup['backup_oneoff_exit_code'] == 0
assert type(cleanup['backup_oneoff_restart_count']) is int and cleanup['backup_oneoff_restart_count'] == 0
assert cleanup['archive_sha256'] == pre['archive_sha256']
assert cleanup['early_receipt_sha256'] == sha_many('m10-pre-migration.json')
assert cleanup['source_role_ids'] == projected['source_role_ids']
assert all(cleanup[key] is True for key in (
    'exact_exited_oneoff_removed', 'five_source_roles_preserved',
    'exact_exited_backup_oneoff_removed', 'archive_custody_preserved',
    'no_unrecognized_source_role_oneoffs', 'operation_unchanged',
    'early_receipts_unchanged'))
assert migration['phase_terminal'] == 'succeeded' and migration['checkpoint_terminal'] == 'serving_verified'
assert migration['custody_verified'] is True and migration['protection_hold_owned'] is True
assert migration['apply_hold_owned'] is True and migration['migration_verified_at_interruption'] is False
assert migration['archive_preserved'] is True and migration['explicit_recover_apply'] is True
assert migration['oneoff']['name'] == 'wayfindr-updater-migration-' + migration['operation_id']
assert migration['oneoff']['running'] is False and migration['oneoff']['exit_code'] == 0
assert (migration['oneoff']['restart_count'] == 0 and migration['oneoff_identity_preserved'] is True
        and migration['no_second_migration_oneoff'] is True)
assert re.fullmatch(r'sha256:[0-9a-f]{64}', migration['oneoff']['image_id'])
assert re.fullmatch(r'[0-9a-f]{64}', migration['gate_original_docker_sha256'])
assert re.fullmatch(r'[0-9a-f]{64}', migration['complete_migration_receipt_sha256'])
assert all(migration[key] is True for key in
           ('gate_observed_exact_oneoff', 'gate_original_binary_restored',
            'relation_lock_granted_before_oneoff', 'migration_oneoff_waited_on_relation'))
assert migration['migration_intent_events'] == 1
assert (isinstance(migration['migration_intent_event_revision'], int)
        and migration['migration_intent_event_revision'] <= migration['revision_before'])
assert migration['archive_sha256'] == projected['operation']['protection']['archive_sha256']
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256'] == migration['archive_sha256']
assert report['restore']['serving']['artifact_id'] == 'artifact-1'
assert report['artifacts'][0]['tag'] == 'v1.7.1' and report['artifacts'][1]['tag'] == 'v1.7.2'
assert report['environments'][0]['image_store'] == report['environments'][1]['image_store'] == args.store

operation = projected['operation']
assert operation['operation_id'] == migration['operation_id']
assert operation['request_id'] == migration['request_id']
assert operation['plan_id'] == migration['plan_id']
assert operation['revision'] == migration['revision_terminal']
assert operation['executor_generation'] == migration['generation_after']
assert operation['phase'] == 'succeeded' and operation['checkpoint'] == 'serving_verified'
assert operation['mutation_started'] is True and operation['apply']['migration_verified'] is True
assert projected['active_operation'] is None
scenario = report['scenarios'][0]
scenario['journey_before'] = {
    'operation_id': migration['operation_id'], 'request_id': migration['request_id'],
    'plan_id': migration['plan_id'], 'revision': migration['revision_before']}
scenario['executor_generation_before'] = migration['generation_before']
scenario['executor_generation_after'] = migration['generation_after']
scenario['observer_receipt_sha256'] = sha_many(
    'm10-preparation.json', 'm10-pre-migration.json', 'm10-oneoff-cleanup.json',
    'm10-possible-migration.json',
    'native-before.json', 'native-after_preparation.json', 'native-after_fault.json', 'native-after.json',
    'source-projection.json', 'support-loop-refused_source.json',
    'refused-source-wss.json', 'helper-upgrade.json')
scenario['mutation_count'] = 1
scenario['conflicting_mutation_count'] = 0
scenario['request_attempt_count'] = 1
scenario['checks'] = {key: True for key in scenario['checks']}
report['environments'][0]['observer_receipt_sha256'] = sha_many(
    'native-before.json', 'native-after_preparation.json', 'native-after_fault.json', 'native-after.json',
    'm10-preparation.json', 'm10-pre-migration.json', 'm10-oneoff-cleanup.json',
    'm10-possible-migration.json')
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL, 'wayfindr-m10-amd64-' + args.store + '-' + ids[-1]))
assert report['started_at'] <= scenario['started_at'] <= scenario['finished_at'] <= report['finished_at']
assert report['started_at'] <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= report['finished_at']
assert report['environments'][1]['reboot_requested_at'] == boot['reboot_requested_at']
assert report['environments'][1]['reboot_observed_at'] == boot['reboot_observed_at']

detail = {'schema': 1, 'scope': 'm10_helper_restart_amd64_' + args.store,
          'qualification': False, 'source_release': 'v1.7.1', 'target_release': 'v1.7.2',
          'helper_version': '0.11.1', 'operation_ids': ids,
          'preparation': preparation, 'pre_migration': pre,
          'early_oneoff_cleanup': cleanup, 'possible_migration': migration,
          'independent_restore': {'source_archive_sha256': report['restore']['archive_sha256'],
                                  'fresh_distinct_vm': True, 'cold_boot_changed_boot_id': True,
                                  'source_roles_verified': 5, 'nine_invariants_verified': True,
                                  'original_tls_and_private_wss_verified': True},
          'limitations': ['published_target_has_no_pending_ddl',
                          'browser_broadcast_authorization_unverified',
                          'independent_human_acceptance_pending', 'matrix_incomplete']}
detail_path = root / 'm10-detail.json'
assert not detail_path.exists() and not args.output.exists()
detail_path.write_text(json.dumps(detail, sort_keys=True, indent=2) + '\n')
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
