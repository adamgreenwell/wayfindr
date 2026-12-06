#!/usr/bin/env python3
"""Bind an observed disconnected Start to AMD64 patch and restore evidence."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from uuid import UUID, NAMESPACE_URL, uuid5


parser = argparse.ArgumentParser()
parser.add_argument('--evidence-dir', type=Path, required=True)
parser.add_argument('--template', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--store', choices=('classic', 'containerd'), required=True)
args = parser.parse_args()
root = args.evidence_dir
repo = Path(__file__).resolve().parents[3]
read = lambda name: json.loads((root / name).read_text())
sha_many = lambda *names: hashlib.sha256(b''.join((root / name).read_bytes() for name in names)).hexdigest()
template = json.loads(args.template.read_text())
assert template['schema'] == 2 and template['claim'] == 'qualification'
assert [case['id'] for case in template['scenarios']] == ['browser_network_loss']
pair = json.loads((repo / 'scripts/smoke/m01-amd64/release-pairs.json').read_text())['patch']
assert [artifact['tag'] for artifact in template['artifacts']] == [pair['source_tag'], pair['target_tag']]
assert [artifact['index_digest'] for artifact in template['artifacts']] == [pair['source_index'], pair['target_index']]

# The M01 builder already binds published image identities, the five changed
# service roles, nine run-keyed invariants, protective archive, distinct restore
# VM, and cold boot. Reuse that check rather than copying its evidence model.
with tempfile.TemporaryDirectory(prefix='m09-clean-context-') as temporary:
    clean = Path(temporary) / 'clean.json'
    m01_template = repo / ('docs/self-hosting/evidence/managed-update/'
                           '2026-12-04-m01-stable-patch-arm64-' + args.store + '-schema2.json')
    subprocess.run(['python3', str(repo / 'scripts/smoke/m01-amd64/build-schema2-patch.py'),
                    '--evidence-dir', str(root), '--template', str(m01_template),
                    '--output', str(clean), '--store', args.store, '--span', 'patch'],
                   check=True, stdout=subprocess.DEVNULL)
    report = json.loads(clean.read_text())

lost = read('browser-disconnect.json')
opened = read('browser-reconnect.json')
projected = read('source-projection.json')
operation = projected['operation']
target_wss = read('updated-source-wss.json')
cold_support = read('support-loop-independent_restore_cold_boot.json')
cold_wss = read('cold-boot-wss.json')
boot = read('restore-post-restart-boot.json')
assert lost['schema'] == opened['schema'] == 1
assert lost['case'] == opened['case'] == 'browser_network_loss'
assert str(UUID(lost['operation_id'])) == lost['operation_id'] == opened['operation_id'] == operation['operation_id']
assert str(UUID(lost['start_request_id'])) == lost['start_request_id'] == opened['start_request_id']
assert lost['plan_id'] == opened['plan_id'] == operation['plan_id']
assert lost['request_bytes_written'] is True
assert lost['connection_closed_before_read'] is True and lost['http_response_read'] is False
assert lost['tcp_reset_after_acceptance'] is True
assert lost['start_attempt_count'] == 1
assert lost['host_acceptance_phase'] in {'downloading', 'protecting', 'applying', 'restarting', 'verifying'}
assert lost['post_disconnect_phase'] in {'downloading', 'protecting', 'applying', 'restarting', 'verifying', 'succeeded'}
assert 0 < lost['last_confirmed_revision'] < lost['host_acceptance_revision'] < lost['post_disconnect_revision'] <= operation['revision']
assert lost['host_generation'] == opened['host_generation'] == projected['generation'] == operation['executor_generation']
assert opened['fresh_login'] is True and opened['read_only_reconnect'] is True
assert opened['update_mutation_requests_on_reconnect'] == 0
assert all(opened[key] == 200 for key in ('console_http', 'status_http', 'events_http', 'history_http'))
assert opened['history_operations'] == 1 and opened['events_seen'] >= 4
assert opened['last_confirmed_revision'] == operation['revision']
assert opened['terminal_phase'] == 'succeeded' and opened['terminal_checkpoint'] == 'serving_verified'
assert opened['journal_counts'] == {'operator_started': 1, 'backup_verified': 1, 'migration_intent': 1}
assert operation['phase'] == 'succeeded' and operation['checkpoint'] == 'serving_verified'
assert operation['apply']['migration_started'] is True and operation['protection']['custody_verified'] is True
for receipt, stage in ((target_wss, 'updated_source'),
                       (cold_wss, 'independent_restore_cold_boot')):
    assert receipt['stage'] == stage
    assert all(receipt[key] is True for key in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))
assert cold_support['stage'] == 'independent_restore_cold_boot'
assert cold_support['passed'] is True and cold_support['expected_version'] == pair['source_tag']
assert boot['all_nine_verified'] is True and boot['s3_readiness_verified'] is True
assert report['started_at'] <= boot['reboot_requested_at'] <= boot['reboot_observed_at'] <= report['finished_at']
assert report['backup']['archive_sha256'] == report['restore']['archive_sha256']
assert report['restore']['serving']['artifact_id'] == 'artifact-1'
assert report['environments'][0]['image_store'] == report['environments'][1]['image_store'] == args.store

scenario = report['scenarios'][0]
assert set(scenario) == set(template['scenarios'][0])
scenario['id'] = 'browser_network_loss'
scenario['finished_at'] = datetime.fromtimestamp(
    (root / 'browser-reconnect.json').stat().st_mtime, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
assert scenario['started_at'] <= scenario['finished_at'] <= report['finished_at']
scenario['request_attempt_count'] = 1
scenario['mutation_count'] = 1
scenario['conflicting_mutation_count'] = 0
scenario['checks']['injection_observed'] = True
scenario['observer_receipt_sha256'] = sha_many('native-after.json', 'source-projection.json',
                                               'browser-disconnect.json', 'browser-reconnect.json',
                                               'updated-source-wss.json')
report['environments'][0]['observer_receipt_sha256'] = sha_many('native-before.json',
                                                                'browser-disconnect.json')
report['environments'][1]['observer_receipt_sha256'] = sha_many(
    'native-restored.json', 'restore-post-restart-boot.json',
    'support-loop-independent_restore_cold_boot.json', 'cold-boot-wss.json')
report['environments'][1]['reboot_requested_at'] = boot['reboot_requested_at']
report['environments'][1]['reboot_observed_at'] = boot['reboot_observed_at']
report['restore']['observer_receipt_sha256'] = sha_many(
    'native-restored.json', 'support-loop-independent_restore.json', 'restored-roles.json',
    'restored-wss.json', 'restore-post-restart-boot.json',
    'support-loop-independent_restore_cold_boot.json', 'cold-boot-wss.json')
report['restore']['serving']['observer_receipt_sha256'] = report['restore']['observer_receipt_sha256']
report['run_id'] = str(uuid5(NAMESPACE_URL, 'wayfindr-m09-amd64-' + lost['operation_id']))
assert not args.output.exists()
args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(args.output)
