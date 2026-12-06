#!/usr/bin/env python3
"""Bind an authenticated AMD64 M07 refusal to clean success and fresh restore."""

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
parser.add_argument('--kind', choices=('duplicate', 'conflict'), required=True)
args = parser.parse_args()
root = args.evidence_dir
read = lambda name: json.loads((root / name).read_text())
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
repo = Path(__file__).resolve().parents[3]
pair = json.loads((repo / 'scripts/smoke/m01-amd64/release-pairs.json').read_text())['patch']
template = json.loads(args.template.read_text())
scenario_id = 'duplicate_requests' if args.kind == 'duplicate' else 'conflicting_operations'
assert template['schema'] == 2 and template['claim'] == 'qualification'
assert [item['id'] for item in template['scenarios']] == [scenario_id]
assert [artifact['tag'] for artifact in template['artifacts']] == [pair['source_tag'], pair['target_tag']]

# The M01 projector independently binds published AMD64 images, the exact
# retained archive, all nine invariants, five fresh target roles, a different
# restore VM and cold boot. Its stable-patch scenario is replaced below.
with tempfile.TemporaryDirectory(prefix='m07-clean-context-') as temp:
    clean_path = Path(temp) / 'clean-context.json'
    m01_template = repo / ('docs/self-hosting/evidence/managed-update/'
        '2026-12-04-m01-stable-patch-arm64-' + args.store + '-schema2.json')
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
        '--evidence-dir', str(root), '--template', str(m01_template),
        '--output', str(clean_path), '--store', args.store, '--span', 'patch'],
        check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean_path.read_text())

before = read('native-before.json')
refused = read('native-after_fault.json')
after = read('native-after.json')
restored = read('native-restored.json')
boot = read('restore-post-restart-boot.json')
source_roles = read('source-roles-before.json')['roles']
refused_roles = read('source-roles-after_fault.json')['roles']
projected = read('source-projection.json')
history = read('operation-history.json')
support = read('support-loop-refused_source.json')
wss = read('refused-source-wss.json')
base = report['scenarios'][0]
operation = base['operation']
assert history['schema'] == 1 and history['kind'] == scenario_id
assert history['operation_id'] == operation['operation_id']
assert history['plan_id'] == operation['plan_id']
assert history['phase'] == operation['phase'] == 'succeeded'
assert history['checkpoint'] == operation['checkpoint'] == 'serving_verified'
assert history['mutation_started'] is True and history['archive_count'] == 1
assert history['generation'] == projected['generation']
assert history['event_counts'].get('operation_accepted') == 1
for event in ('operator_started', 'backup_verified', 'migration_intent',
              'migrations_verified', 'succeeded'):
    assert history['event_counts'].get(event) == 1, event
assert projected['active_operation'] is None
assert len(source_roles) == len(set(source_roles.values())) == 5
assert source_roles == refused_roles == projected['source_role_ids']
assert before['machine_id'] == refused['machine_id'] == after['machine_id']
assert before['boot_id'] == refused['boot_id'] == after['boot_id']
assert before['machine_id'] != restored['machine_id'] == boot['machine_id']
assert restored['boot_id'] != boot['boot_id']
assert boot['all_nine_verified'] and boot['s3_readiness_verified']
assert boot['reboot_requested_at'] <= boot['reboot_observed_at']
for field in ('host_leaf_der_sha256', 'host_root_pem_sha256',
              'host_proxy_caddyfile_sha256'):
    assert before[field] == refused[field] == after[field]
assert all(record['local_origin_route'] and record['host_default_tls_verified']
           and record['host_https_status'] == 200 and record['app_snapshot']['all_nine_verified']
           for record in (before, refused, after, restored))
for name, value in before['app_snapshot']['invariants'].items():
    observed = refused['app_snapshot']['invariants'][name]
    assert observed['verified'] is True and observed['count'] == value['count']
    assert observed['run_hmac'] == value['run_hmac'] == report['synthetic']['invariants'][name]['before']
assert len(before['app_snapshot']['invariants']) == 9
assert support['stage'] == wss['stage'] == 'refused_source'
assert support['passed'] is True and support['expected_version'] == pair['source_tag']
assert all(wss[key] is True for key in ('configured_wss',
    'private_subscription_authenticated', 'published_nonce_received', 'peer_verification'))

if args.kind == 'duplicate':
    cancelled = read('cancelled-request.json')
    replay = read('plan-replay.json')
    assert cancelled['schema'] == replay['schema'] == 1
    assert cancelled['kind'] == replay['kind'] == scenario_id
    assert cancelled['operation_id'] != operation['operation_id']
    assert isinstance(cancelled['plan_id'], str) and len(cancelled['plan_id']) == 64
    assert replay['plan_id'] == operation['plan_id']
    assert cancelled['phase'] == 'cancelled' and cancelled['checkpoint'] == 'previous_serving_verified'
    assert cancelled['mutation_started'] is False and cancelled['archive_created'] is False
    assert cancelled['history_count'] == 1 and history['history_count'] == 2
    assert cancelled['prepare_http'] == cancelled['cancel_http'] == [202, 202]
    assert cancelled['start_http'] == replay['http'] == history['start_replay_http'] == 202
    assert replay['revision_unchanged'] is True
    assert replay['operation_id'] == history['operation_id']
    assert replay['request_id'] == operation['request_id']
    assert cancelled['event_counts'].get('operation_accepted') == 1
    assert cancelled['event_counts'].get('operator_started') == 1
    assert cancelled['event_counts'].get('cancel_requested') == 1
    assert cancelled['event_counts'].get('cancelled') == 1
    assert cancelled['event_counts'].get('backup_verified', 0) == 0
    assert cancelled['event_counts'].get('migration_intent', 0) == 0
    assert cancelled['generation'] == history['generation']
    assert len({cancelled['prepare_request_id'], cancelled['start_request_id'],
                cancelled['cancel_request_id'], replay['request_id']}) == 4
    attempt_count = (len(cancelled['prepare_http']) + 1
        + len(cancelled['cancel_http']) + 2 + 2)
    # The clean Plan and Start each have one initial admission; the Plan and
    # Start replays add one each. The cancelled operation has five requests.
    assert attempt_count == 9
    receipt_names = ('cancelled-request.json', 'plan-replay.json',
                     'operation-history.json', 'native-after_fault.json',
                     'source-roles-before.json', 'source-roles-after_fault.json',
                     'support-loop-refused_source.json', 'refused-source-wss.json',
                     'native-after.json', 'source-projection.json')
else:
    conflict = read('conflict-refusal.json')
    gate = read('pull-gate.json')
    assert set(gate) == {'schema', 'kind', 'operation_id', 'target_reference',
        'original_docker_sha256', 'pull_wait_observed', 'source_probes_before_release',
        'phase_before_release', 'checkpoint_before_release',
        'mutation_started_before_release', 'release_requested', 'docker_binary_restored'}
    assert gate['schema'] == 1 and gate['kind'] == 'pre_protection_pull_gate'
    assert gate['operation_id'] == operation['operation_id']
    assert gate['target_reference'] == 'ghcr.io/adamgreenwell/wayfindr@' + pair['target_index']
    assert isinstance(gate['original_docker_sha256'], str) and len(gate['original_docker_sha256']) == 64
    assert all(char in '0123456789abcdef' for char in gate['original_docker_sha256'])
    assert gate['pull_wait_observed'] is gate['source_probes_before_release'] is True
    assert gate['phase_before_release'] == 'downloading'
    assert gate['checkpoint_before_release'] == 'target_download_intent'
    assert gate['mutation_started_before_release'] is False
    assert gate['release_requested'] is gate['docker_binary_restored'] is True
    assert conflict['schema'] == 1 and conflict['kind'] == scenario_id
    assert conflict['http'] == 409 and conflict['reason'] == 'helper_refused:operation_busy'
    assert conflict['operation_id'] == operation['operation_id']
    assert conflict['plan_id'] == operation['plan_id']
    assert conflict['original_request_id'] == operation['request_id']
    assert conflict['conflicting_request_id'] != conflict['original_request_id']
    assert conflict['phase_at_start'] == conflict['phase_after_refusal'] == 'downloading'
    assert conflict['checkpoint_after_refusal'] == 'target_download_intent'
    assert conflict['mutation_started'] is False and conflict['active_operation_preserved'] is True
    assert conflict['history_count'] == history['history_count'] == 1
    assert conflict['generation'] == history['generation']
    assert history['start_replay_http'] is None
    attempt_count = 3  # First Plan, different Plan refused, one original Start.
    receipt_names = ('conflict-refusal.json', 'pull-gate.json', 'operation-history.json',
                     'native-after_fault.json', 'source-roles-before.json',
                     'source-roles-after_fault.json', 'support-loop-refused_source.json',
                     'refused-source-wss.json', 'native-after.json', 'source-projection.json')

started = before['app_snapshot']['observed_at_utc']
refused_at = refused['app_snapshot']['observed_at_utc']
clean_finished = projected['support_loop_completed_at']
finished = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert started < refused_at < clean_finished < finished
assert started <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= finished
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
    'wayfindr-m07-amd64-' + args.kind + '-' + operation['operation_id']))
report['started_at'], report['finished_at'] = started, finished
report['environments'][0]['observer_receipt_sha256'] = sha_many(
    'native-before.json', 'native-after_fault.json', 'native-after.json')
report['limitations'] = template['limitations']

scenario = copy.deepcopy(template['scenarios'][0])
assert set(scenario['operation']) == set(operation)
scenario['operation'] = operation
scenario['serving'] = base['serving']
scenario['synthetic_before'] = base['synthetic_before']
scenario['synthetic_after'] = base['synthetic_after']
scenario['helper_before'] = base['helper_before']
scenario['helper_after'] = base['helper_after']
scenario['executor_generation_before'] = base['executor_generation_before']
scenario['executor_generation_after'] = base['executor_generation_after']
scenario['started_at'], scenario['finished_at'] = started, clean_finished
scenario['observer_receipt_sha256'] = sha_many(*receipt_names)
scenario['request_attempt_count'] = attempt_count
scenario['mutation_count'] = 1
scenario['conflicting_mutation_count'] = 0
assert all(scenario['checks'].values())
report['scenarios'] = [scenario]
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert report['restore']['serving']['artifact_id'] == 'artifact-1'
assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
