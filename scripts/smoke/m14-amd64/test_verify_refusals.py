"""The M14 evidence gate cannot accept a missing or unredacted refusal."""

import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    'm14_verify_refusals', Path(__file__).with_name('verify_refusals.py'))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class RefusalGateTest(unittest.TestCase):
    def setUp(self):
        self.cases = {name: {
            'status': status, 'reason': reason, 'public_body_sha256': 'a' * 64,
            'public_body_redacted': True,
            **({'redirect_path': '/dashboard/profile'} if name == 'mfa_required' else {}),
        } for name, (status, reason) in gate.HTTP_POST.items()}

    def test_complete_bounded_refusal_set_passes(self):
        gate._check_http(self.cases, gate.HTTP_POST)

    def test_missing_refusal_is_rejected(self):
        self.cases.pop('naturally_expired_reauthentication')
        with self.assertRaises(AssertionError):
            gate._check_http(self.cases, gate.HTTP_POST)

    def test_unredacted_response_is_rejected(self):
        self.cases['cross_operation_request_id']['public_body_redacted'] = False
        with self.assertRaises(AssertionError):
            gate._check_http(self.cases, gate.HTTP_POST)

    def test_redirect_to_unreviewed_page_is_rejected(self):
        self.cases['mfa_required']['redirect_path'] = '/operator/updates'
        with self.assertRaises(AssertionError):
            gate._check_http(self.cases, gate.HTTP_POST)


if __name__ == '__main__':
    unittest.main()
