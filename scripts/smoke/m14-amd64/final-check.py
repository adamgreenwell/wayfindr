#!/usr/bin/env python3
"""Bind one allowed Start to the post-refusal terminal source."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys


assert len(sys.argv) == 2
operation_id = sys.argv[1]
proof = Path('/var/tmp/wayfindr-m01-proof')
status = json.loads(subprocess.check_output(
    ['/usr/local/bin/wayfindr-updater', 'status', '--operation', operation_id, '--json'],
    text=True, stderr=subprocess.DEVNULL))
operation = status['operation']
refusals = json.loads((proof / 'm14-operator-refusals.json').read_text())
socket = json.loads((proof / 'm14-socket-refusals.json').read_text())
assert operation['operation_id'] == refusals['operation_id'] == socket['operation_id'] == operation_id
assert operation['plan_id'] == refusals['plan_id'] == socket['plan_id']
assert status['active_operation'] is None and status['helper_version'] == '0.11.1'
assert operation['phase'] == 'succeeded' and operation['checkpoint'] == 'serving_verified'
assert operation['mutation_started'] is True and operation['error'] is None
assert operation['operator']['prepare']['actor'] == operation['operator']['start']['actor']
assert operation['operator']['cancel'] is None
counts = Counter(event['code'] for event in operation['events'])
required = ('operation_accepted', 'plan_reported', 'operator_started', 'apply_started',
            'backup_verified', 'migration_intent', 'migrations_verified', 'serving_verified')
assert all(counts[key] == 1 for key in required)
receipt = {'schema': 1, 'operation_id': operation_id, 'plan_id': operation['plan_id'],
           'helper_version': status['helper_version'], 'phase': operation['phase'],
           'checkpoint': operation['checkpoint'], 'revision': operation['revision'],
           'one_authenticated_start': True, 'same_operator_actor': True,
           'no_cancel': True, 'active_operation_cleared': True,
           'required_event_counts': {key: counts[key] for key in required}}
path = proof / 'm14-final.json'
assert not path.exists()
path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + '\n')
path.chmod(0o600)
print('M14 one-Start terminal anchor verified.')
