#!/usr/bin/env python3
"""Compare observed source and independent-restore invariants in private custody."""
import json
from pathlib import Path

proof = Path('/var/tmp/wayfindr-m01-proof')
handoff = proof / 'handoff'
read = lambda path: json.loads(path.read_text())
before = read(handoff / 'native-before.json')
after = read(handoff / 'native-after.json')
erased = read(handoff / 'native-post_erasure.json')
restored = read(proof / 'native-restored.json')
assert before['machine_id'] != restored['machine_id']
assert before['boot_id'] != restored['boot_id']
assert before['app_snapshot']['run_id'] == restored['app_snapshot']['run_id']
assert restored['app_snapshot']['erasure_state'] == 'erased'
assert all(record['app_snapshot']['all_nine_verified'] for record in (before, after, erased, restored))
assert all(restored[field] == before[field] for field in
           ('host_leaf_der_sha256', 'host_root_pem_sha256', 'host_proxy_caddyfile_sha256'))
names = set(before['app_snapshot']['invariants'])
assert len(names) == 9
assert all(set(record['app_snapshot']['invariants']) == names
           for record in (after, erased, restored))
for name in names:
    values = [record['app_snapshot']['invariants'][name]['run_hmac']
              for record in (before, after, erased, restored)]
    if name == 'erasure_tombstones':
        assert values[0] == values[1] and values[2] == values[3] and values[0] != values[2], name
    else:
        assert len(set(values)) == 1, name
assert not (proof / 'compare-restored.json').exists()
result = {'schema': 1, 'source_and_restore_distinct': True,
          'source_host_tls_and_proxy_recovered': True,
          'all_nine_invariants_source_matched': True,
          'post_archive_erasure_replayed': True}
(proof / 'compare-restored.json').write_text(json.dumps(result, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))
