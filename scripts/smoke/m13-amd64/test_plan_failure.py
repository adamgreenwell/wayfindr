"""The M13 Plan diagnostic cannot replay an operation or leak CLI output."""

import ast
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).with_name('plan_failure.py')
SPEC = importlib.util.spec_from_file_location('m13_plan_failure', MODULE)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
TARGET = 'v1.7.2'
IMAGE = 'sha256:' + 'd' * 64
OPERATION = {
    **probe.FAILED_STATE,
    'operation_id': '12345678-1234-1234-1234-123456789abc',
    'request_id': '12345678-1234-1234-1234-123456789abd',
    'executor_generation': '12345678-1234-1234-1234-123456789abe',
    'revision': 3,
    'release_tag': TARGET,
    'operator': {'start': None},
}
PRIVATE = 'private-cookie-or-response'


class M13PlanFailureTests(unittest.TestCase):
    def test_only_exact_cli_contract_yields_a_fixed_reason(self):
        valid = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'
        self.assertEqual(probe.classify(1, valid), '1/1/failed/metadata_rate_limited')
        for raw in (
            valid.replace(b'metadata_rate_limited', PRIVATE.encode()),
            valid.replace(b'"schema":1', b'"schema":true'),
            valid.replace(b'"schema":1', b'"schema":1,"schema":1'),
            valid[:-1] + b',"private":"raw"}',
            valid + b' trailing-private',
        ):
            with self.subTest(raw=raw[:35]):
                self.assertNotIn(PRIVATE, probe.classify(1, raw))
                self.assertNotEqual(probe.classify(1, raw),
                                    '1/1/failed/metadata_rate_limited')

    def test_only_unstarted_classic_failure_allows_one_read_only_cli_plan(self):
        store = Mock()
        store.read_text.return_value = 'classic\n'
        raw = b'{"schema":1,"status":"failed","reason":"metadata_unavailable"}'
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'custody', return_value='unchanged') as custody, \
                patch.object(probe, 'command', return_value=(1, raw)) as command:
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE),
                             '1/1/failed/metadata_unavailable')
            command.assert_called_once_with(
                (*probe.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                 'wayfindr:update-plan', '--ref=v1.7.2', '--json'), 90)
            self.assertEqual(custody.call_count, 2)
            for changed in (
                {**OPERATION, 'operator': {'start': {'request_id': PRIVATE}}},
                {**OPERATION, 'checkpoint': 'plan_reported'},
                {**OPERATION, 'mutation_started': True},
                {**OPERATION, 'source': {}},
            ):
                self.assertIsNone(probe.diagnose(changed, TARGET, IMAGE))
            store.read_text.return_value = 'containerd\n'
            self.assertIsNone(probe.diagnose(OPERATION, TARGET, IMAGE))
            self.assertEqual(command.call_count, 1)

    def test_failed_custody_skips_and_changed_custody_hides_cli_result(self):
        store = Mock()
        store.read_text.return_value = 'classic'
        observed = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'command', return_value=(1, observed)) as command, \
                patch.object(probe, 'custody', side_effect=ValueError(PRIVATE)):
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE),
                             'skipped/unknown/unknown/custody_unverified')
            command.assert_not_called()
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'command', return_value=(1, observed)) as command, \
                patch.object(probe, 'custody', side_effect=['before', 'after']):
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE),
                             'unverified/unknown/unknown/custody_changed')
            command.assert_called_once()

    def test_public_filter_rejects_private_and_invalid_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'operator.log'
            log.write_text(
                'M01_PLAN_PROBE 1/1/failed/metadata_unavailable\n'
                'M01_PLAN_PROBE 1/1/failed/' + PRIVATE + '\n'
                'M01_PLAN_PROBE 1/2/failed/metadata_rate_limited\n'
            )
            self.assertEqual(probe.filter_log(log),
                             'M13_PLAN_PROBE 1/1/failed/metadata_unavailable')
            self.assertNotIn(PRIVATE, probe.filter_log(log))

    def test_unsettled_top_level_m13_plan_stops_before_review(self):
        path = ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py'
        source = ast.parse(path.read_text())
        branch = next(node.orelse for node in ast.walk(source) if isinstance(node, ast.If)
                      and any(isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                              and any(isinstance(arg, ast.Constant) and arg.value == 'M01_PLAN_STEP review'
                                      for arg in stmt.value.args)
                              for stmt in node.orelse))
        scope = {
            'operation': OPERATION, 'span': 'stale',
            'work': Path('/var/tmp/wayfindr-m01-proof/operator'), 'Path': Path,
            'pair': {'target_tag': TARGET, 'source_amd64_config': IMAGE},
            'emit_plan_state': Mock(),
            'diagnose_m13_plan_failure': Mock(return_value='1/1/failed/metadata_unavailable'),
            'print': Mock(), 'call': Mock(),
        }
        with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
            exec(compile(ast.Module(body=branch, type_ignores=[]), str(path), 'exec'), scope)
        scope['call'].assert_not_called()
        scope['diagnose_m13_plan_failure'].assert_called_once_with(OPERATION, TARGET, IMAGE)
        scope['print'].assert_called_once_with(
            'M01_PLAN_PROBE 1/1/failed/metadata_unavailable', flush=True)
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('python3 /root/m13-amd64/plan_failure.py filter "$log"', runner)


if __name__ == '__main__':
    unittest.main()
