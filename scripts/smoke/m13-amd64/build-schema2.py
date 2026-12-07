#!/usr/bin/env python3
"""Bind one held M13 boundary, same-operation recovery, and fresh restore."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

HEX = re.compile(r'[0-9a-f]{64}\Z')

parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--success-template', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--detail-output', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
parser.add_argument('--kind', choices=('stale', 'origin', 'realtime'), required=True)
args = parser.parse_args()
assert args.output != args.detail_output and not args.output.exists() and not args.detail_output.exists()
root = args.evidence_dir
repo = Path(__file__).resolve().parents[3]
read = lambda name: json.loads((root / name).read_text())
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
scenarios = {'stale': 'stale_services', 'origin': 'broken_origin',
             'realtime': 'broken_realtime'}
errors = {'stale': 'runtime_verification_failed',
          'origin': 'origin_verification_failed',
          'realtime': 'runtime_verification_failed'}
kind = args.kind
queue_receipts = (('m13-queue-stop-intent.json', 'm13-queue-stopped.json')
                  if kind == 'stale' else ())
scenario_id = scenarios[kind]
template = json.loads(args.template.read_text())
assert template['schema'] == 2 and template['claim'] == 'qualification'
assert [scenario['id'] for scenario in template['scenarios']] == [scenario_id]
with tempfile.TemporaryDirectory(prefix='m13-success-context-') as temp:
    clean = Path(temp) / 'success.json'
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
                    '--evidence-dir', str(root), '--template', str(args.success_template),
                    '--output', str(clean), '--store', args.store, '--span', kind],
                   check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean.read_text())

pair = json.loads((repo / 'scripts/smoke/m01-amd64/release-pairs.json').read_text())['identity']
assert [artifact['tag'] for artifact in report['artifacts']] == [pair['source_tag'], pair['target_tag']]
fault, held, repair, recovered = (read('m13-' + stage + '.json') for stage in
                                  ('fault', 'held', 'repair', 'recovered'))
fixture = read('m13-held-fixture.json')
roles_before = read('m13-source-roles.json')
projected = read('source-projection.json')
source, target = read('source-image.json'), read('target-image.json')
before, after, erased, restored = (read('native-' + stage + '.json') for stage in
                                   ('before', 'after', 'post_erasure', 'restored'))
updated_wss = read('updated-source-wss.json')
auth = read('m13-broadcast-auth.json')
restored_wss = read('restored-wss.json')
boot = read('restore-post-restart-boot.json')
op = held['operation']
final = projected['operation']
assert fault['schema'] == held['schema'] == repair['schema'] == recovered['schema'] == 1
assert all(value['scenario'] == scenario_id for value in (fault, held, repair, recovered))
assert all(value['operation_id'] == op['operation_id'] for value in (fault, repair, recovered))
assert str(uuid.UUID(op['operation_id'])) == op['operation_id']
assert op['request_id'] == final['request_id'] and op['plan_id'] == final['plan_id'] == fault['plan_id']
assert 1 <= fault['plan_revision'] < op['revision'] < final['revision']
assert op['phase'] == 'recovery_required' and op['checkpoint'] == 'apply_release_intent'
assert op['error'] == op['apply']['error'] == errors[kind]
assert op['mutation_started'] is True and op['requested_tag'] == pair['target_tag']
assert op['source'] == final['source'] and op['target'] == final['target']
assert op['apply']['phase'] == 'recovery_required'
assert op['apply']['migration_started'] is True and op['apply']['migration_verified'] is True
assert op['apply']['hold_owned'] is True and op['protection']['hold_owned'] is True
assert op['protection']['custody_verified'] is True
assert op['apply']['configuration_committed'] is False
assert op['apply']['services_verified'] is False and op['apply']['origin_verified'] is False
assert op['apply']['runtime_receipt_sha256'] is None
assert op['apply']['migration_receipt_sha256'] == final['apply']['migration_receipt_sha256']
assert op['protection']['archive_sha256'] == final['protection']['archive_sha256'] == report['backup']['archive_sha256']
assert op['protection']['manifest_sha256'] == final['protection']['manifest_sha256']
assert final['phase'] == 'succeeded' and final['checkpoint'] == 'serving_verified'
assert final['apply']['configuration_committed'] is True and projected['active_operation'] is None
assert projected['helper_version'] == '0.11.1' and held['helper_generation'] == projected['generation']
assert final['executor_generation'] == projected['generation']
assert all(recovered[key] is True for key in
           ('same_operation', 'same_target_role_ids', 'migration_receipt_unchanged',
            'archive_custody_unchanged', 'holds_released', 'all_nine_invariants_verified',
            'source_proxy_and_tls_restored', 'target_support_and_private_wss_verified',
            'user_session_broadcast_authorization_verified'))
assert recovered['phase'] == 'succeeded' and recovered['checkpoint'] == 'serving_verified'
assert recovered['revision'] == final['revision']
assert roles_before['schema'] == 1 and roles_before['roles'] == held['source_roles'] == projected['source_role_ids']
assert roles_before['source_image_id'] == source['local_image_id']
assert target == projected['target_image']
roles = held['target_roles']
assert set(roles) == set(roles_before['roles']) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
assert {role: value['container_id'] for role, value in roles.items()} == projected['target_role_ids']
assert all(roles[role]['container_id'] != held['source_roles'][role] for role in roles)
assert all(value['running'] is (kind != 'stale' or role != 'queue')
           for role, value in roles.items())
assert fault['source_roles_running'] is True and fault['source_up_status'] == 200
assert fault['source_wss_before_fault_verified'] is True
assert held['normal_up_status'] == 503
if kind == 'stale':
    assert fault['scope'] == 'target_queue_only'
    intent = read('m13-queue-stop-intent.json')
    stopped = read('m13-queue-stopped.json')
    assert intent['container_id'] == stopped['container_id'] == roles['queue']['container_id']
    assert intent['target_image_verified'] is True
    assert stopped['running'] is False and stopped['oom_killed'] is False
    assert stopped['exit_code'] == 0 and stopped['gate_synchronous'] is True
    assert repair['same_target_queue_restarted'] is True
    assert repair['gate_original_binary_restored'] is True
    assert HEX.fullmatch(repair['gate_original_docker_sha256'])
elif kind == 'origin':
    assert fault['scope'] == 'signed_held_up_only' and fault['source_signed_proof_forwarded'] is True
    assert held['signed_up_status'] == 200 and held['signed_proof_absent'] is True
    assert repair['original_caddy_configuration_restored'] is True
else:
    assert fault['scope'] == 'realtime_route_only'
    assert fault['realtime_route_status'] == held['realtime_route_status'] == 503
    assert repair['original_caddy_configuration_restored'] is True
assert fixture['stage'] == 'after_fault' and fixture['passed'] is True
assert set(fixture['checks']) == {'application_key', 'installation_identity',
                                  'encrypted_settings', 'conversations',
                                  'local_attachments', 'remote_attachments',
                                  'erasure_tombstones'}
assert all(fixture['checks'].values())
assert before['machine_id'] == after['machine_id'] == erased['machine_id']
assert before['boot_id'] == after['boot_id'] == erased['boot_id']
assert before['machine_id'] != restored['machine_id']
assert boot['boot_id'] != restored['boot_id'] and boot['machine_id'] == restored['machine_id']
assert all(stage['app_snapshot']['all_nine_verified'] for stage in (before, after, erased, restored))
assert before['host_proxy_caddyfile_sha256'] == after['host_proxy_caddyfile_sha256']
assert before['host_leaf_der_sha256'] == after['host_leaf_der_sha256']
assert all(before['app_snapshot']['invariants'][key]['run_hmac'] ==
           after['app_snapshot']['invariants'][key]['run_hmac']
           for key in before['app_snapshot']['invariants'])
for wss, stage in ((updated_wss, 'updated_source'), (restored_wss, 'independent_restore')):
    assert wss['stage'] == stage
    assert all(wss[key] is True for key in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))
assert auth['schema'] == 1 and auth['stage'] == 'updated_source'
assert auth['operation_id'] == op['operation_id']
assert auth['auth_status'] == 200 and auth['unauthenticated_status'] == 401
assert all(auth[key] is True for key in
           ('browser_session_authenticated', 'private_conversation_authorized',
            'auth_response_format_verified', 'unauthenticated_request_refused'))
assert held['held_at'] <= auth['verified_at'] <= recovered['recovered_at']
assert fault['armed_at'] <= held['held_at'] <= repair['repaired_at'] <= recovered['recovered_at']
assert before['app_snapshot']['observed_at_utc'] <= fault['armed_at']
assert held['held_at'] <= after['app_snapshot']['observed_at_utc'] <= recovered['recovered_at']
assert recovered['recovered_at'] <= report['finished_at']

scenario = template['scenarios'][0]
scenario['started_at'] = before['app_snapshot']['observed_at_utc']
scenario['finished_at'] = held['held_at']
scenario['operation'] = op
scenario['journey_before'] = {
    'operation_id': op['operation_id'], 'request_id': op['request_id'],
    'plan_id': op['plan_id'], 'revision': fault['plan_revision']}
scenario['executor_generation_before'] = scenario['executor_generation_after'] = projected['generation']
scenario['helper_before'] = scenario['helper_after'] = projected['helper_version']
scenario['request_attempt_count'] = 1
scenario['mutation_count'] = 1
scenario['conflicting_mutation_count'] = 0
scenario['checks'] = {key: True for key in scenario['checks']}
scenario['synthetic_before'] = {key: value['before'] for key, value in report['synthetic']['invariants'].items()}
scenario['synthetic_after'] = {key: value['after'] for key, value in report['synthetic']['invariants'].items()}
scenario['observer_receipt_sha256'] = sha_many(
    'm13-fault.json', 'm13-held-fixture.json', 'm13-held.json',
    'm13-repair.json', 'm13-recovered.json', 'updated-source-wss.json',
    'm13-broadcast-auth.json', *queue_receipts)
serving = scenario['serving']
serving.update(posture='maintenance', artifact_id=None, postgres_verified=True,
               redis_verified=True, configured_origin_verified=False,
               support_loop_verified=False, realtime_verified=False,
               maintenance_verified=True, writers_stopped_verified=True,
               observer_receipt_sha256=sha_many('m13-held-fixture.json', 'm13-held.json',
                                                *queue_receipts))
for role, service in serving['services'].items():
    running = roles[role]['running']
    service.update(before_id=held['source_roles'][role], after_id=roles[role]['container_id'],
                   image_digest=target['local_image_id'],
                   platform_manifest_digest=(target['platform_manifest_digest']
                                             if args.store == 'containerd' else None),
                   healthy=running and role != 'web', process_verified=running)
report['scenarios'] = [scenario]
report['run_id'] = str(uuid.uuid5(uuid.NAMESPACE_URL,
                                  'wayfindr-m13-amd64-' + kind + '-' + op['operation_id']))
report['environments'][0]['observer_receipt_sha256'] = sha_many(
    'native-before.json', 'm13-held.json', 'native-after.json',
    'm13-broadcast-auth.json', *queue_receipts)
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert report['restore']['artifact_id'] == 'artifact-1'
assert report['restore']['independent_vm'] is True and report['restore']['succeeded'] is True

args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
detail = {
    'schema': 1, 'claim': 'proposed_native_detail', 'scenario': scenario_id,
    'schema2_report_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
    'fault': {'scope': fault['scope'], 'source_up_status': 200,
              'held_up_status': 503, 'held_error': op['error'],
              'signed_source_proof_forwarded': fault['source_signed_proof_forwarded'],
              'cached_signed_up_without_proof': held['signed_proof_absent'],
              'broken_realtime_route_status': held['realtime_route_status']},
    'recovery': {'same_operation': True, 'held_revision': op['revision'],
                 'recovered_revision': final['revision'], 'holds_released': True,
                 'same_target_role_ids': True, 'migration_receipt_unchanged': True,
                 'archive_custody_unchanged': True, 'all_nine_invariants_verified': True,
                 'target_private_wss_verified': True,
                 'user_session_broadcast_authorization_verified': True},
    'independent_restore': {'distinct_machine': True, 'cold_boot_changed_boot_id': True,
                            'source_archive_sha256': report['backup']['archive_sha256'],
                            'all_nine_invariants_verified': True,
                            'private_wss_verified': True},
    'limits': ['one AMD64/' + args.store + ' case', 'matrix incomplete',
               'independent evidence review pending'],
}
args.detail_output.write_text(json.dumps(detail, sort_keys=True, indent=2) + '\n')
print(args.output)
