"""The M15 target must supply its own bounded private WSS observation."""

import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / 'scripts/smoke/m01-amd64/build-schema2-patch.py'
tree = ast.parse(BUILDER.read_text())
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name in {'verified_target_wss', 'bind_m15_target_wss'}]
namespace = {'json': json, 'Path': Path}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(BUILDER), 'exec'), namespace)
bind = namespace['bind_m15_target_wss']


class TargetWssTest(unittest.TestCase):
    receipt = {
        'stage': 'updated_source', 'configured_wss': True,
        'private_subscription_authenticated': True,
        'published_nonce_received': True, 'peer_verification': True,
        'user_session_broadcast_authorization_covered': False,
    }

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / 'native-after.json').write_text('{"target":"native"}\n')
        (self.root / 'source-projection.json').write_text('{"target":"projected"}\n')
        self.write_receipt(self.receipt)

    def write_receipt(self, value):
        (self.root / 'updated-source-wss.json').write_text(json.dumps(value, sort_keys=True) + '\n')

    def bind(self):
        scenario = {'serving': {'realtime_verified': True}}
        def sha_many(*names):
            return hashlib.sha256(b''.join((self.root / name).read_bytes()
                                           for name in names)).hexdigest()
        bind(self.root, scenario, ('native-after.json', 'source-projection.json'), sha_many)
        return scenario

    def test_valid_receipt_changes_both_hashes_with_its_exact_bytes(self):
        first = self.bind()
        self.assertTrue(first['serving']['realtime_verified'])
        path = self.root / 'updated-source-wss.json'
        path.write_text(path.read_text().replace('"stage":', '"stage" :'))
        second = self.bind()
        self.assertNotEqual(first['observer_receipt_sha256'], second['observer_receipt_sha256'])
        self.assertNotEqual(first['serving']['observer_receipt_sha256'],
                            second['serving']['observer_receipt_sha256'])

    def test_missing_or_nonpositive_target_receipt_fails(self):
        (self.root / 'updated-source-wss.json').unlink()
        with self.assertRaises(FileNotFoundError):
            self.bind()
        for change in ({'stage': 'independent_restore'}, {'configured_wss': False},
                       {'private_subscription_authenticated': False},
                       {'published_nonce_received': False}, {'peer_verification': False},
                       {'user_session_broadcast_authorization_covered': True},
                       {'session_token': 'must-not-leave-guest'}):
            with self.subTest(change=change):
                self.write_receipt(self.receipt | change)
                with self.assertRaises(AssertionError):
                    self.bind()

    def test_source_probe_runs_after_target_verification(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        start = source.index('run_step target_verify')
        end = source.index('run_step snapshot_after', start)
        window = source[start:end]
        self.assertIn('$release_span == m15', window)
        self.assertIn('run_step updated_wss bash "$harness/verify-restored-wss.sh" updated_source', window)
        self.assertLess(window.index('run_step target_verify'), window.index('run_step updated_wss'))
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        receipts = runner[runner.index('source_receipts=('):]
        section = receipts[receipts.index('elif [[ $span == m15 ]]; then'):]
        self.assertIn('updated-source-wss.json', section.split('\nelif [[', 1)[0])


if __name__ == '__main__':
    unittest.main()
