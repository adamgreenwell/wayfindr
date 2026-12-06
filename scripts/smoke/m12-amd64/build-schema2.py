#!/usr/bin/env python3
"""Bind observed M12 interruption and restore to one bounded schema-2 case."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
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
sha_many = lambda *names: hashlib.sha256(
    b''.join((root / name).read_bytes() for name in names)).hexdigest()
hex64 = re.compile(r'[0-9a-f]{64}\Z')

template = json.loads(args.template.read_text())
assert template['schema'] == 2 and len(template['scenarios']) == 1
assert template['scenarios'][0]['id'] == 'interrupted_migration'
with tempfile.TemporaryDirectory(prefix='m12-clean-context-') as temp:
    # The shared builder derives restored serving from the scenario template.
    # M12's scenario is deliberately in maintenance, while restore is healthy.
    healthy_template = copy.deepcopy(template)
    healthy_template['scenarios'][0]['serving'] = copy.deepcopy(template['restore']['serving'])
    base_template = Path(temp) / 'healthy-template.json'
    base_template.write_text(json.dumps(healthy_template))
    clean = Path(temp) / 'context.json'
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
                    '--evidence-dir', str(root), '--template', str(base_template),
                    '--store', args.store, '--span', 'migration', '--output', str(clean)],
                   check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean.read_text())

pair = json.loads((repo / 'scripts/smoke/m01-amd64/release-pairs.json').read_text())['identity']
receipt = read('m12-interrupted-migration.json')
projected = read('source-projection.json')
helper = read('helper-upgrade.json')
before, after, erased, restored = (
    read('native-' + stage + '.json') for stage in
    ('before', 'after', 'post_erasure', 'restored'))
boot = read('restore-post-restart-boot.json')
operation = projected['operation']
held = receipt['held_operation']
assert receipt['schema'] == 1 and receipt['kind'] == 'interrupted_migration'
assert receipt['source_release'] == pair['source_tag'] == 'v1.7.1'
assert receipt['target_release'] == pair['target_tag'] == 'v1.7.2'
assert helper['helper_version'] == projected['helper_version'] == '0.11.1'
assert receipt['operation_id'] == operation['operation_id'] == held['operation_id']
assert str(uuid.UUID(receipt['operation_id'])) == receipt['operation_id']
assert receipt['request_id'] == operation['request_id'] == held['request_id']
assert receipt['plan_id'] == operation['plan_id'] == held['plan_id']
assert receipt['generation_before'] != receipt['generation_after']
for key in ('generation_before', 'generation_after', 'request_id'):
    assert str(uuid.UUID(receipt[key])) == receipt[key]
assert receipt['revision_at_intent'] < receipt['revision_after_restart'] < receipt['revision_terminal']
assert receipt['revision_after_restart'] == held['revision']
assert receipt['revision_terminal'] == operation['revision']
assert receipt['intent_event_revision'] <= receipt['revision_at_intent']
assert receipt['migration_intent_events'] == 1
assert receipt['gate_observed_exact_oneoff'] is True
assert receipt['gate_original_binary_restored'] is True
assert hex64.fullmatch(receipt['gate_original_docker_sha256'])
assert receipt['relation_lock_granted_before_oneoff'] is True
assert receipt['migration_oneoff_waited_on_relation'] is True
assert receipt['phase_at_interruption'] == 'applying'
assert receipt['checkpoint_at_interruption'] == 'migration_intent'
assert receipt['phase_after_restart'] == 'recovery_required'
assert receipt['checkpoint_after_restart'] == 'migration_intent'
assert receipt['mutation_started_at_interruption'] is True
assert receipt['migration_verified_at_interruption'] is False
assert receipt['maintenance_and_protection_holds_retained'] is True
assert receipt['oneoff_name'] == 'wayfindr-updater-migration-' + receipt['operation_id']
assert hex64.fullmatch(receipt['oneoff_id'])
assert receipt['oneoff_exit_code'] == receipt['oneoff_restart_count'] == 0
assert receipt['oneoff_id_unchanged_after_recovery'] is True
assert hex64.fullmatch(receipt['complete_migration_receipt_sha256'])
assert receipt['pending_migrations'] == 0
assert receipt['automatic_resume_refused'] is True
assert receipt['explicit_recover_apply'] is True
assert receipt['phase_terminal'] == operation['phase'] == 'succeeded'
assert receipt['checkpoint_terminal'] == operation['checkpoint'] == 'serving_verified'
assert hex64.fullmatch(receipt['archive_sha256']) and receipt['archive_bytes'] > 1000
assert receipt['archive_sha256'] == operation['protection']['archive_sha256']
assert receipt['archive_sha256'] == report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert report['artifacts'][0]['tag'] == 'v1.7.1' and report['artifacts'][1]['tag'] == 'v1.7.2'
assert report['environments'][0]['image_store'] == report['environments'][1]['image_store'] == args.store
assert before['machine_id'] == after['machine_id'] == erased['machine_id']
assert restored['machine_id'] != before['machine_id']
assert boot['machine_id'] == restored['machine_id'] and boot['boot_id'] != restored['boot_id']
assert all(stage['app_snapshot']['all_nine_verified'] is True
           for stage in (before, after, erased, restored))
assert all(stage['local_origin_route'] is True and stage['host_default_tls_verified'] is True
           for stage in (before, after, erased, restored))

assert held['phase'] == 'recovery_required' and held['checkpoint'] == 'migration_intent'
assert held['error'] is not None and held['mutation_started'] is True
assert held['requested_tag'] == 'v1.7.2'
assert held['source'] == {'version': '1.7.1', 'commit': pair['source_commit']}
assert held['target'] == {'version': '1.7.2', 'commit': pair['target_commit'],
                          'image_digest': pair['target_index'], 'tag': 'v1.7.2'}
assert held['apply']['phase'] == 'recovery_required'
assert held['apply']['error'] == held['error']
assert held['apply']['migration_started'] is True
assert held['apply']['migration_verified'] is False
assert held['apply']['hold_owned'] is True
assert held['apply']['migration_receipt_sha256'] is None
assert held['protection']['custody_verified'] is True
assert held['protection']['hold_owned'] is True
assert held['protection']['archive_sha256'] == receipt['archive_sha256']
for key in ('index_digest', 'platform_manifest_digest', 'config_digest',
            'manifest_sha256', 'history_sha256'):
    assert held['apply'][key] == operation['apply'][key]

roles = receipt['source_role_ids']
assert set(roles) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
assert len(set(roles.values())) == 5 and all(hex64.fullmatch(value) for value in roles.values())
assert roles == projected['source_role_ids']
assert receipt['postgres_and_redis_verified_in_maintenance'] is True
assert receipt['five_source_roles_safely_stopped'] is True
assert receipt['held_origin_status_before'] in {502, 503}
assert receipt['held_origin_status_after'] in {502, 503}
assert receipt['held_origin_tls_verified'] is True
assert report['restore']['independent_vm'] is True and report['restore']['succeeded'] is True
assert report['restore']['serving']['artifact_id'] == 'artifact-1'
assert report['restore']['serving']['posture'] == 'previous'
assert report['restore']['serving']['configured_origin_verified'] is True
assert report['restore']['serving']['realtime_verified'] is True
assert report['restore']['serving']['maintenance_verified'] is False
assert report['restore']['serving']['writers_stopped_verified'] is False

scenario = report['scenarios'][0]
scenario['operation'] = copy.deepcopy(held)
scenario['executor_generation_before'] = receipt['generation_before']
scenario['executor_generation_after'] = receipt['generation_after']
scenario['journey_before'] = {
    'operation_id': receipt['operation_id'], 'request_id': receipt['request_id'],
    'plan_id': receipt['plan_id'], 'revision': receipt['revision_at_intent']}
scenario['mutation_count'] = 1
scenario['conflicting_mutation_count'] = 0
scenario['request_attempt_count'] = 1
scenario['checks'] = {key: True for key in scenario['checks']}
scenario['observer_receipt_sha256'] = sha_many('m12-interrupted-migration.json',
                                                'native-before.json', 'native-after.json',
                                                'source-projection.json')
maintenance = copy.deepcopy(template['scenarios'][0]['serving'])
assert maintenance['posture'] == 'maintenance'
assert set(maintenance['services']) == set(roles)
for role, value in maintenance['services'].items():
    value.update(before_id=roles[role], after_id=None, healthy=False,
                 image_digest=None, platform_manifest_digest=None,
                 process_verified=False)
maintenance.update(observer_receipt_sha256=scenario['observer_receipt_sha256'],
                   artifact_id=None, configured_origin_verified=False,
                   maintenance_verified=True, postgres_verified=True,
                   redis_verified=True, realtime_verified=False,
                   support_loop_verified=False, writers_stopped_verified=True)
scenario['serving'] = maintenance
report['environments'][0]['observer_receipt_sha256'] = sha_many(
    'native-before.json', 'm12-interrupted-migration.json', 'native-after.json')
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
                                  'wayfindr-m12-amd64-' + args.store + '-' + receipt['operation_id']))
report['limitations'] = ['matrix_incomplete']
assert report['started_at'] <= scenario['started_at'] <= scenario['finished_at'] <= report['finished_at']
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
detail = args.output.with_name(args.output.stem.replace('-schema2', '-detail') + '.json')
assert not detail.exists()
detail.write_text(json.dumps({
    'schema': 1, 'scope': 'm12_interrupted_migration_amd64_' + args.store,
    'qualification': False, 'interruption': receipt,
    'independent_restore': {
        'source_archive_sha256': report['restore']['archive_sha256'],
        'fresh_distinct_vm': True, 'cold_boot_changed_boot_id': True,
        'nine_invariants_verified': True, 'original_tls_and_private_wss_verified': True,
    },
    'limitations': [
        'The published target had zero pending DDL; the real migration command waited on a PostgreSQL relation lock, so this does not claim interrupted DDL.',
        'The Docker gate, database lock, and helper interruption existed only inside the disposable source VM.',
        'Independent non-author acceptance and browser session broadcast authorization remain open.',
        'Only this AMD64 store cell is proposed for review; the full matrix remains incomplete.',
    ],
}, sort_keys=True, indent=2) + '\n')
print(args.output)
