"""The real M14 refusal sequence must fit a shared operator throttle bucket."""

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SPEC = importlib.util.spec_from_file_location('m14_paced_operator', HERE / 'operator-probe.py')
with patch.object(Path, 'read_text', return_value=json.dumps({
        'identity': {'source_tag': 'v1.7.1', 'target_tag': 'v1.7.2'}})):
    probe = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(probe)


class SharedMinuteBucket:
    """Use the stricter 5/min reauth limit and 10/min Plan/Start limit."""

    def __init__(self):
        self.now = 0
        self.window_started = 0
        # Pre-Plan refusals and the actual Plan already used this key.
        self.used = 6
        self.calls = []

    def sleep(self, seconds):
        self.now += seconds

    def consume(self, label, limit):
        if self.now - self.window_started >= 60:
            self.window_started = self.now
            self.used = 0
        if self.used >= limit:
            raise AssertionError(f'{label} would receive HTTP 429')
        self.used += 1
        self.calls.append((label, self.now))


class FakeClient:
    diagnostic_emitted = False
    password = 'private-password'

    def __init__(self, bucket):
        self.bucket = bucket
        self.post_stage = None

    def csrf(self):
        return 'private-csrf'

    def reauthenticate(self, _csrf, label):
        self.bucket.consume(label, 5)

    def refusal(self, name, path, expected_status, **_kwargs):
        limit = 5 if path.endswith('/reauthenticate') else 10
        self.bucket.consume(name, limit)
        return name, {'status': expected_status}


class AuthWindowPacingTests(unittest.TestCase):
    def test_post_plan_refusals_fit_shared_minute_bucket_and_preserve_receipt(self):
        operation_id = '123e4567-e89b-42d3-a456-426614174000'
        plan_id = 'a' * 64
        operation = {
            'operation_id': operation_id,
            'request_id': '123e4567-e89b-42d3-a456-426614174001',
            'release_tag': 'v1.7.2',
            'phase': 'blocked', 'checkpoint': 'plan_reported',
            'revision': 4, 'error': 'execution_not_available',
            'mutation_started': False, 'operator': {'start': None},
            'source': {}, 'target': {}, 'plan_id': plan_id,
        }
        bucket = SharedMinuteBucket()
        client = FakeClient(bucket)
        saved = []
        policies = []
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'operation-id.txt').write_text(operation_id)
            (work / 'plan-id.txt').write_text(plan_id)
            with patch.object(probe, 'WORK', work), \
                    patch.object(probe, 'private_status', return_value={'operation': operation}), \
                    patch.object(probe, 'policy', side_effect=policies.append), \
                    patch.object(probe, 'save', side_effect=lambda name, value: saved.append((name, value))), \
                    patch.object(probe.time, 'sleep', side_effect=bucket.sleep), \
                    patch.object(probe.time, 'monotonic', side_effect=lambda: bucket.now):
                probe.post_plan(client)

        self.assertEqual(policies, ['role_off', 'role_on', 'mfa_on', 'mfa_off'])
        self.assertEqual([name for name, _ in saved], ['m14-operator-refusals.json'])
        receipt = saved[0][1]
        self.assertEqual(len(receipt['cases']), 13)
        self.assertTrue(receipt['operation_unchanged'])
        self.assertEqual(receipt['natural_expiry_seconds'], 301)
        calls = dict(bucket.calls)
        self.assertGreaterEqual(calls['reauthenticate_before_refusals'], 60)
        self.assertGreaterEqual(calls['wrong_password'] - calls['reauthenticate_before_refusals'], 60)
        self.assertGreaterEqual(calls['reauthenticate_before_expiry'] - calls['wrong_password'], 60)
        self.assertGreaterEqual(calls['naturally_expired_reauthentication']
                                - calls['reauthenticate_before_expiry'], 301)


if __name__ == '__main__':
    unittest.main()
