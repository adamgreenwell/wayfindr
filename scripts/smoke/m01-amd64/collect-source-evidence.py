#!/usr/bin/env python3
"""Project updater receipts into a bounded, publication-safe local record."""
import hashlib
import json
from pathlib import Path
import re
import sys
from uuid import UUID

proof = Path('/var/tmp/wayfindr-m01-proof')
assert len(sys.argv) == 2
operation_id = str(UUID(sys.argv[1]))
assert operation_id == sys.argv[1]
state = Path('/var/lib/wayfindr-updater')
apply = state / 'apply' / operation_id
protection = state / 'protection' / operation_id
read = lambda path: json.loads(path.read_text())
span = Path('/root/m01-amd64/span').read_text().strip()
assert span in {'patch', 'minor', 'skipped', 'failures', 'disk', 'backup', 'network',
                'restart', 'long', 'duplicate', 'conflict', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'}
pair_name = ('patch' if span in {'failures', 'disk', 'backup', 'network', 'duplicate', 'conflict'}
             else 'identity' if span in {'restart', 'long', 'reboot', 'migration', 'm14', 'stale', 'origin', 'realtime'} else 'minor' if span == 'm15' else span)
pair = read(Path('/root/m01-amd64/release-pairs.json'))[pair_name]
status = read(proof / 'target-helper-status-private.json')
op = status['operation']
source = read(protection / 'state.json')
target = read(apply / 'runtime.json')
target_image = read(proof / 'target-image.json')
runtime = read(proof / 'runtime.json')
smoke = read(proof / 'support-loop-updated_source.json')
roles = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
hex64 = re.compile(r'[0-9a-f]{64}\Z')
assert op['operation_id'] == operation_id and op['phase'] == 'succeeded'
assert op['checkpoint'] == 'serving_verified' and status['active_operation'] is None
assert op['apply']['services_verified'] and op['apply']['origin_verified']
assert source['operation_id'] == operation_id and target['operation_id'] == operation_id
assert all(hex64.fullmatch(source['containers'][r]) and
           hex64.fullmatch(target['containers'][r]) and
           source['containers'][r] != target['containers'][r] for r in roles)
assert smoke['passed'] is True and smoke['expected_version'] == pair['target_tag']
manifest = apply / 'artifacts/release-manifest.json'
history = apply / 'artifacts/release-history.json'
assert read(manifest)['version'] == pair['target_tag'].removeprefix('v')
actions = read(manifest)['actions']
assert isinstance(actions, list) and len(actions) == 0
digest = lambda data: hashlib.sha256(data).hexdigest()
artifact = {
    'manifest_sha256': digest(manifest.read_bytes()),
    'history_sha256': digest(history.read_bytes()),
    'actions_sha256': digest(json.dumps(actions, sort_keys=True,
                                       separators=(',', ':')).encode()),
    'resolved_at': op['updated_at'],
}
op_keys = ('operation_id','request_id','plan_id','phase','checkpoint',
           'mutation_started','source','target','error','revision',
           'release_tag','executor_generation','created_at','updated_at')
apply_keys = ('phase','index_digest','platform_manifest_digest','config_digest',
              'manifest_sha256','history_sha256','migration_receipt_sha256',
              'runtime_receipt_sha256','migration_started','migration_verified',
              'services_verified','origin_verified','configuration_committed',
              'hold_owned','error')
protection_keys = ('phase','archive_sha256','manifest_sha256','archive_bytes',
                   'custody_verified','hold_owned','local_attachment_disks',
                   'external_attachment_disks','offsite_uploaded','offsite_verification')
projected_op = {key: op[key] for key in op_keys}
projected_op['apply'] = {key: op['apply'][key] for key in apply_keys}
projected_op['protection'] = {key: op['protection'][key] for key in protection_keys}
out = {
    'schema': 1, 'operation': projected_op, 'helper_version': status['helper_version'],
    'generation': status['generation'], 'active_operation': None,
    'source_role_ids': source['containers'], 'target_role_ids': target['containers'],
    'target_image': target_image,
    'runtime': {key: runtime[key] for key in
                ('architecture','store','no_host_mounts','docker_engine')},
    'target_artifact': artifact, 'support_loop': smoke,
    'support_loop_completed_at': __import__('datetime').datetime.fromtimestamp(
        (proof / 'support-loop-updated_source.json').stat().st_mtime,
        __import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
}
path = proof / 'source-projection.json'
assert not path.exists()
path.write_text(json.dumps(out, sort_keys=True, indent=2) + '\n')
print(json.dumps({'source_target_role_ids_distinct': True,
                  'target_artifact_chain_observed': True,
                  'operation_terminal': True, 'support_loop_passed': True}))
