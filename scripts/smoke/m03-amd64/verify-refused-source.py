#!/usr/bin/env python3
"""Bound the refused operation and unchanged published source roles."""

import json
from pathlib import Path
import subprocess
import sys
import uuid

assert len(sys.argv) == 2 and str(uuid.UUID(sys.argv[1])) == sys.argv[1]
operation_id = sys.argv[1]
proof = Path('/var/tmp/wayfindr-m01-proof')
read = lambda path: json.loads(path.read_text())
before = read(proof / 'source-roles-before.json')
after = read(proof / 'source-roles-after.json')
refusal = read(proof / 'operator/identity-refusal-receipt.json')
guidance = read(proof / 'identity-guidance.json')
fault = read(proof / 'release-state-conflict.json')
source = read(proof / 'source-image.json')
target = read(proof / 'target-image.json')
status = json.loads(subprocess.check_output(
    ['/usr/local/bin/wayfindr-updater', 'status', '--operation', operation_id, '--json'],
    text=True, stderr=subprocess.DEVNULL))
op = status['operation']
assert status['helper_version'] == '0.11.1'
assert op['operation_id'] == refusal['operation_id'] == operation_id
assert op['phase'] == refusal['phase'] == 'blocked'
assert op['checkpoint'] == refusal['checkpoint'] == 'plan_reported'
assert op['error'] == refusal['error'] == 'identity_unverified'
assert op['mutation_started'] is refusal['mutation_started'] is False
assert op['revision'] == refusal['revision']
assert op['release_tag'] == 'v1.7.2'
assert op['operator']['start'] is None
assert 'apply' not in op and 'protection' not in op
assert op['source'] == {'version': '1.7.1', 'commit': source['revision']}
assert op['target'] == {'tag': 'v1.7.2', 'version': '1.7.2',
                        'commit': target['revision'],
                        'image_digest': target['index_digest']}
assert refusal['review_and_start_refused'] == {
    'review': {'status': 409, 'reason': 'plan_not_ready'},
    'start': {'status': 409, 'reason': 'plan_not_ready'}}
assert guidance['plan_status'] == 'identity_conflict'
assert guidance['managed_eligible'] is False
assert guidance['manual_prerequisites_clear'] is False
assert {'source_state_identity_mismatch', 'release_identity_conflict'} <= set(guidance['blockers'])
assert guidance['source']['runtime_commit'] == source['revision']
assert guidance['source']['recorded_commit'] == fault['recorded_commit']
assert fault['running_commit'] == source['revision'] and fault['running_release'] == 'v1.7.1'
assert fault['semantic_fields_unchanged'] is True
assert source['revision'] == 'c47a3d6f342d4ba98c11b1e7353942320b45f0ec'
assert target['revision'] == '91d020ec85091bf3269a70feea65f0bd0b625897'
assert before['roles'] == after['roles'] and before['source_local_image_id'] == after['source_local_image_id']
assert before['source_local_image_id'] == source['local_image_id']
assert not (Path('/var/lib/wayfindr-updater/protection') / operation_id).exists()
assert not (Path('/var/lib/wayfindr-updater/apply') / operation_id).exists()
projected = {
    'schema': 1,
    'operation': {key: op[key] for key in ('operation_id', 'request_id', 'plan_id',
                   'phase', 'checkpoint', 'error', 'mutation_started', 'revision',
                   'release_tag', 'created_at', 'updated_at')},
    'helper_version': status['helper_version'],
    'generation': status['generation'],
    'source_role_ids': before['roles'],
    'source_image': source,
    'target_image': target,
    'recorded_conflict': fault,
    'operator_guidance': guidance,
    'operator_refusal': refusal,
    'managed_protection_created': False,
    'managed_apply_created': False,
}
path = proof / 'source-projection.json'
assert not path.exists()
path.write_text(json.dumps(projected, sort_keys=True, indent=2) + '\n')
print(json.dumps({'identity_refused': True, 'mutation_started': False,
                  'five_source_roles_unchanged': True, 'managed_protection_created': False}))
