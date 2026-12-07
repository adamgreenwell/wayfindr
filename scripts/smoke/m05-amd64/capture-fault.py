#!/usr/bin/env python3
"""Project one terminal M05 operation without exporting private helper state."""

import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

from pull_evidence import verify_retained_pull

capture_stage = 'inputs'


def bounded_exception(exc_type, exc, traceback):
    # The traceback stays in the private guest log. Only fixed codes may be
    # relayed by run-source.sh to the public workflow log.
    exception = exc_type.__name__
    if exception not in {
        'AssertionError', 'AttributeError', 'CalledProcessError',
        'FileNotFoundError', 'JSONDecodeError', 'KeyError', 'OSError',
        'PermissionError', 'TimeoutExpired', 'TypeError', 'ValueError',
    }:
        exception = 'Other'
    print(f'M05_CAPTURE_STAGE {capture_stage} exception={exception}',
          file=sys.stderr, flush=True)
    sys.__excepthook__(exc_type, exc, traceback)


sys.excepthook = bounded_exception

assert len(sys.argv) == 3 and sys.argv[1] in {'metadata', 'pull'}
kind, operation_id = sys.argv[1:]
assert str(uuid.UUID(operation_id)) == operation_id
proof = Path('/var/tmp/wayfindr-m01-proof')
read = lambda name: json.loads((proof / name).read_text())
pair = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())['patch']
capture_stage = 'source_snapshot'
before = read('native-before.json')
stage = 'after_metadata' if kind == 'metadata' else 'after_pull'
after = read('native-' + stage + '.json')
capture_stage = 'source_roles'
roles_before = read('source-roles-before.json')['roles']
roles_after = read('source-roles-' + stage + '.json')['roles']
assert roles_before == roles_after and len(roles_after) == 5
capture_stage = 'source_snapshot'
assert before['machine_id'] == after['machine_id']
assert before['app_snapshot']['all_nine_verified'] and after['app_snapshot']['all_nine_verified']
assert before['host_default_tls_verified'] and after['host_default_tls_verified']
assert before['host_https_status'] == after['host_https_status'] == 200
for name, value in before['app_snapshot']['invariants'].items():
    assert value['run_hmac'] == after['app_snapshot']['invariants'][name]['run_hmac'], name

terminal = {'blocked'} if kind == 'metadata' else {'failed_safe'}
capture_stage = 'operation_status'
for _ in range(180):
    status = json.loads(subprocess.check_output(
        ['/usr/local/bin/wayfindr-updater', 'status', '--operation', operation_id, '--json'],
        text=True, stderr=subprocess.DEVNULL))
    op = status['operation']
    if op['phase'] in terminal:
        break
    if op['phase'] in {'succeeded', 'recovery_required', 'cancelled', 'rejected'}:
        raise ValueError('unexpected_terminal_phase')
    time.sleep(5)
else:
    raise ValueError('fault_operation_unsettled')

capture_stage = 'operation_identity'
assert status['helper_version'] == '0.11.0'
assert op['operation_id'] == operation_id and op['release_tag'] == pair['target_tag']
if kind == 'metadata':
    assert op['executor_generation'] == status['generation']
assert op['mutation_started'] is False
keys = ('operation_id', 'request_id', 'plan_id', 'phase', 'checkpoint',
        'mutation_started', 'source', 'target', 'error', 'revision')
projected = {key: op[key] for key in keys}
projected['requested_tag'] = op['release_tag']
projected['apply'] = None
projected['protection'] = None
capture_stage = 'archive_absent'
assert not (Path('/var/lib/wayfindr-updater/protection') / operation_id / 'archive.tar.gz').exists()
if kind == 'metadata':
    capture_stage = 'metadata_denial'
    assert not (proof / 'operator-metadata/start-request-id.txt').exists()
    denial = read('metadata-denial.json')
    assert denial['direct_denial_exit'] == 7 and denial['transport_denial_observed'] is True
    assert op['phase'] == 'blocked' and op['checkpoint'] == 'prepare_started'
    assert op['error'] == 'prepare_failed' and op['plan_id'] is None
    assert op['operator']['start'] is None
    assert op['source'] is None and op['target'] is None
    assert 'apply' not in op and 'protection' not in op
    assert not (Path('/var/lib/wayfindr-updater/apply') / operation_id).exists()
    out = {'schema': 1, 'kind': 'metadata_failure', 'operation': projected,
           'helper_version': status['helper_version'], 'generation': status['generation'],
           'direct_denial_exit': 7, 'transport_denial_observed': True,
           'source_role_ids': roles_after, 'source_serving_verified': True}
    path = proof / 'metadata-refusal.json'
else:
    capture_stage = 'start_receipt'
    start_id = (proof / 'operator-pull/start-request-id.txt').read_text()
    assert str(uuid.UUID(start_id)) == start_id
    start_response = read('operator-pull/start-response.json')
    assert start_response['snapshot']['operation']['operation_id'] == operation_id
    assert start_response['snapshot']['operation']['plan_id'] == op['plan_id']
    assert (op['operator']['start']['request_id'] == start_id and
            op['operator']['start']['plan_id'] == op['plan_id'])
    capture_stage = 'pull_denial'
    denial = read('pull-denial.json')
    assert denial['target_uncached'] is True and denial['direct_pull_denied'] is True
    capture_stage = 'pull_generation'
    executor_generation = verify_retained_pull(status, read('pull-after-start-uncached.json'))
    capture_stage = 'pull_operation'
    assert op['phase'] == 'failed_safe' and op['checkpoint'] == 'previous_serving_verified'
    assert op['error'] == 'artifact_verification_failed' and op['plan_id'] is not None
    assert op['source'] == {'version': pair['source_tag'][1:], 'commit': pair['source_commit']}
    assert op['target'] == {'tag': pair['target_tag'], 'version': pair['target_tag'][1:],
                            'commit': pair['target_commit'], 'image_digest': pair['target_index']}
    capture_stage = 'protection'
    protection = op['protection']
    assert isinstance(protection, dict)
    assert protection['phase'] == 'resuming'
    assert protection['custody_verified'] is False and protection['services_recovered'] is True
    assert protection['hold_owned'] is False
    assert all(protection[key] is None for key in
               ('archive_sha256', 'manifest_sha256', 'archive_bytes',
                'offsite_uploaded', 'offsite_verification'))
    capture_stage = 'apply'
    apply = op['apply']
    assert apply['phase'] == 'fallback' and apply['error'] == 'artifact_verification_failed'
    assert apply['migration_started'] is False and apply['migration_verified'] is False
    assert apply['services_verified'] is True and apply['origin_verified'] is True
    assert apply['hold_owned'] is False and apply['configuration_committed'] is False
    apply_keys = ('phase', 'index_digest', 'platform_manifest_digest', 'config_digest',
                  'manifest_sha256', 'history_sha256', 'migration_receipt_sha256',
                  'runtime_receipt_sha256', 'migration_started', 'migration_verified',
                  'services_verified', 'origin_verified', 'configuration_committed',
                  'hold_owned',
                  'error')
    projected['apply'] = {key: apply[key] for key in apply_keys}
    out = {'schema': 1, 'kind': 'pull_failure', 'operation': projected,
           'helper_version': status['helper_version'], 'generation': executor_generation,
           'generation_after_proxy_clear': status['generation'],
           'direct_pull_denied': True, 'target_uncached': True,
           'target_uncached_after_start': True,
           'start_replayed': False, 'protective_archive_created': False,
           'failed_protection': {key: protection[key] for key in
               ('phase', 'custody_verified', 'services_recovered', 'hold_owned',
                'archive_sha256', 'manifest_sha256', 'archive_bytes',
                'offsite_uploaded', 'offsite_verification')},
           'source_role_ids': roles_after, 'source_serving_verified': True}
    path = proof / 'pull-refusal.json'
capture_stage = 'receipt_write'
assert not path.exists()
path.write_text(json.dumps(out, sort_keys=True, indent=2) + '\n')
print(json.dumps({'kind': out['kind'], 'phase': op['phase'],
                  'checkpoint': op['checkpoint'], 'source_serving_verified': True}, sort_keys=True))
