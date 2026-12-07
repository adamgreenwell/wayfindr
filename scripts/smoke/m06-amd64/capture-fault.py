#!/usr/bin/env python3
"""Project a terminal M06 fault without exporting private helper state."""

import json
from pathlib import Path
import subprocess
import sys
import uuid

stage = 'inputs'


def failed_capture(error_type, error, traceback):
    # run-source exports only this fixed marker; traceback stays guest-local.
    print(f'M06_CAPTURE_STAGE {stage}', file=sys.stderr)
    sys.__excepthook__(error_type, error, traceback)


sys.excepthook = failed_capture
assert len(sys.argv) == 3 and sys.argv[1] in {'disk', 'backup'}
kind, operation_id = sys.argv[1:]
assert str(uuid.UUID(operation_id)) == operation_id
stage = 'proof_inputs'
proof = Path('/var/tmp/wayfindr-m01-proof')
read = lambda name: json.loads((proof / name).read_text())
pair = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())['patch']
before, after = read('native-before.json'), read('native-after_fault.json')
stage = 'source_roles'
roles_before = read('source-roles-before.json')['roles']
roles_after = read('source-roles-after_fault.json')['roles']
assert roles_before == roles_after and len(roles_before) == 5
stage = 'source_snapshot'
assert before['machine_id'] == after['machine_id'] and before['boot_id'] == after['boot_id']
assert before['app_snapshot']['all_nine_verified'] and after['app_snapshot']['all_nine_verified']
assert before['host_default_tls_verified'] and after['host_default_tls_verified']
assert before['host_https_status'] == after['host_https_status'] == 200
for name, value in before['app_snapshot']['invariants'].items():
    assert value['run_hmac'] == after['app_snapshot']['invariants'][name]['run_hmac'], name
stage = 'support_wss'
support, wss = read('support-loop-refused_source.json'), read('refused-source-wss.json')
assert support['stage'] == wss['stage'] == 'refused_source'
assert support['passed'] is True and support['expected_version'] == pair['source_tag']
assert all(wss[key] is True for key in
           ('configured_wss', 'private_subscription_authenticated',
            'published_nonce_received', 'peer_verification'))
stage = 'fault_injection'
injection = read('fault-injection.json')
assert injection['schema'] == 1 and injection['kind'] == kind + '_failure'
if kind == 'disk':
    assert injection['scope'] == 'helper_protection_tmpfs'
    assert injection['quota_bytes'] == 16 * 1024 * 1024
    assert 0 < injection['custody_free_bytes_before_start'] < 64 * 1024 * 1024
    assert injection['root_disk_headroom_verified'] is True
    assert subprocess.run(['mountpoint', '-q', '/var/lib/wayfindr-updater/protection'],
                          check=False).returncode != 0
else:
    assert injection == {'schema': 1, 'kind': 'backup_failure',
                         'scope': 'separate_backup_s3_gateway',
                         'backup_gateway_inactive': True, 'attachment_gateway_active': True,
                         'direct_backup_transport_denied': True,
                         'ordinary_offsite_backup_before': True}
    stage = 'ordinary_backups'
    for backup_stage in ('before', 'after_fault'):
        ordinary = read('ordinary-backup-' + backup_stage + '.json')
        assert ordinary['stage'] == backup_stage and ordinary['source_tag'] == pair['source_tag']
        assert ordinary['archive_bytes'] > 1000 and ordinary['offsite_exact_bytes_verified'] is True
    assert subprocess.run(['systemctl', 'is-active', '--quiet', 'wayfindr-m06-backup-s3.service'],
                          check=False).returncode == 0
    assert subprocess.run(['systemctl', 'is-active', '--quiet', 'wayfindr-m01-s3.service'],
                          check=False).returncode == 0

stage = 'operation_status'
status = json.loads(subprocess.check_output(
    ['/usr/local/bin/wayfindr-updater', 'status', '--operation', operation_id, '--json'],
    text=True, stderr=subprocess.DEVNULL))
op = status['operation']
error = 'custody_failed' if kind == 'disk' else 'backup_failed'
stage = 'operation_identity'
assert status['helper_version'] == '0.11.0'
assert op['operation_id'] == operation_id and op['release_tag'] == pair['target_tag']
assert op['executor_generation'] == status['generation']
assert op['phase'] == 'failed_safe' and op['checkpoint'] == 'previous_serving_verified'
assert op['error'] == error and op['mutation_started'] is False
assert op['source'] == {'version': pair['source_tag'][1:], 'commit': pair['source_commit']}
assert op['target'] == {'tag': pair['target_tag'], 'version': pair['target_tag'][1:],
                        'commit': pair['target_commit'], 'image_digest': pair['target_index']}
assert op['plan_id'] and op['operator']['start'] is not None
stage = 'protection'
protection = op['protection']
assert isinstance(protection, dict)
assert protection['phase'] == 'resuming'
assert protection['custody_verified'] is False and protection['services_recovered'] is True
assert protection['hold_owned'] is False
assert protection['archive_sha256'] is None and protection['manifest_sha256'] is None
assert protection['archive_bytes'] is None
assert not (Path('/var/lib/wayfindr-updater/protection') / operation_id / 'archive.tar.gz').exists()
stage = 'apply'
apply = op['apply']
assert apply['phase'] == 'fallback' and apply['error'] == error
assert apply['migration_started'] is False and apply['migration_verified'] is False
assert apply['services_verified'] is True and apply['origin_verified'] is True
assert apply['hold_owned'] is False and apply['configuration_committed'] is False
stage = 'start_receipt'
start_id = (proof / 'operator-fault/start-request-id.txt').read_text()
assert str(uuid.UUID(start_id)) == start_id
start_response = read('operator-fault/start-response.json')
assert start_response['snapshot']['operation']['operation_id'] == operation_id

keys = ('operation_id', 'request_id', 'plan_id', 'phase', 'checkpoint',
        'mutation_started', 'source', 'target', 'error', 'revision')
projected = {key: op[key] for key in keys}
projected['requested_tag'] = op['release_tag']
apply_keys = ('phase', 'index_digest', 'platform_manifest_digest', 'config_digest',
              'manifest_sha256', 'history_sha256', 'migration_receipt_sha256',
              'runtime_receipt_sha256', 'migration_started', 'migration_verified',
              'services_verified', 'origin_verified', 'hold_owned',
              'configuration_committed', 'error')
projected['apply'] = {key: apply[key] for key in apply_keys}
# Schema-2 omits failed helper custody from operation; the bounded receipt below
# retains the observed failure facts for independent review.
projected['protection'] = None
out = {'schema': 1, 'kind': kind + '_failure', 'operation': projected,
       'helper_version': status['helper_version'], 'generation': status['generation'],
       'injection': injection, 'source_role_ids': roles_after,
       'failed_protection': {key: protection[key] for key in
           ('phase', 'custody_verified', 'services_recovered', 'hold_owned',
            'archive_sha256', 'manifest_sha256', 'archive_bytes')},
       'source_serving_verified': True, 'protective_archive_created': False,
       'start_replayed': False}
stage = 'receipt_write'
path = proof / 'fault-refusal.json'
assert not path.exists()
path.write_text(json.dumps(out, sort_keys=True, indent=2) + '\n')
print(json.dumps({'kind': out['kind'], 'phase': op['phase'],
                  'checkpoint': op['checkpoint'], 'source_serving_verified': True}, sort_keys=True))
