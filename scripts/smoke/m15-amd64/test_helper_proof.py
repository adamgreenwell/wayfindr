import copy
import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location('m15_helper_proof', Path(__file__).with_name('helper-proof.py'))
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


class PublishedHelperBindingTest(unittest.TestCase):
    def setUp(self):
        self.marker = {
            'schema': 2, 'purpose': 'disposable-update-qualification',
            'source': {'tag': proof.SOURCE_TAG, 'commit': proof.SOURCE_COMMIT},
            'target': {'tag': proof.TARGET_TAG, 'commit': proof.TARGET_COMMIT},
            'helper': {
                'source': {'tag': proof.SOURCE_TAG, 'commit': proof.SOURCE_COMMIT,
                           'helper_version': '0.11.0', 'protocol': 1},
                'selected': {'tag': proof.HELPER_TAG, 'commit': proof.HELPER_COMMIT,
                             'helper_version': '0.11.1', 'protocol': 1,
                             'bundle_sha256': proof.BUNDLE},
                'transaction_id': '1c131461-5429-486d-b109-462eff8a767a',
                'receipt_sha256': 'a' * 64,
            },
        }
        self.upgrade = {'schema': 1, 'from_helper_version': '0.11.0',
                        'helper_version': '0.11.1', 'protocol': 1,
                        'bundle_sha256': proof.BUNDLE,
                        'transaction_id': self.marker['helper']['transaction_id'],
                        'preserved': True, 'application_changed': False}
        self.completion = {'transaction_id': self.marker['helper']['transaction_id'],
                           'helper_version': '0.11.1',
                           'observed_at': '2026-12-06T20:10:03Z'}

    def test_distinct_published_distribution_is_retained(self):
        result = proof.project(self.marker, self.upgrade, self.completion)
        self.assertEqual(result['source_release_tag'], 'v1.6.0')
        self.assertEqual(result['helper_release_tag'], 'v1.7.2')
        self.assertEqual(result['upgrade_receipt_sha256'], 'a' * 64)

    def test_mismatched_transaction_cannot_bind_another_upgrade(self):
        altered = copy.deepcopy(self.upgrade)
        altered['transaction_id'] = 'e849be38-7d2d-40f2-a387-894eea6c5326'
        with self.assertRaises(AssertionError):
            proof.project(self.marker, altered, self.completion)

    def test_wrong_published_helper_or_changed_application_is_rejected(self):
        altered = copy.deepcopy(self.marker)
        altered['helper']['selected']['commit'] = proof.TARGET_COMMIT
        with self.assertRaises(AssertionError):
            proof.project(altered, self.upgrade, self.completion)
        altered = copy.deepcopy(self.upgrade)
        altered['application_changed'] = True
        with self.assertRaises(AssertionError):
            proof.project(self.marker, altered, self.completion)

    def test_completion_cannot_come_from_another_transaction(self):
        altered = copy.deepcopy(self.completion)
        altered['transaction_id'] = 'ba5c5488-18d5-4a32-92a8-8dbfa7ca02b4'
        with self.assertRaises(AssertionError):
            proof.project(self.marker, self.upgrade, altered)


if __name__ == '__main__':
    unittest.main()
