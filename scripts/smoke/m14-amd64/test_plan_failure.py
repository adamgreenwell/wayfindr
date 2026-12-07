"""M14 classic may classify one failed Plan without exporting private details."""

import ast
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[3]
MODULE = ROOT / 'scripts/smoke/m13-amd64/plan_failure.py'
SPEC = importlib.util.spec_from_file_location('shared_plan_failure', MODULE)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
OPERATOR = ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py'
TARGET = 'v1.7.2'
IMAGE = 'sha256:' + 'd' * 64
OPERATION = {**probe.FAILED_STATE, 'operator': {'start': None}}


class M14PlanFailureTests(unittest.TestCase):
    def test_public_projection_accepts_only_fixed_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'operator.log'
            log.write_text('M01_PLAN_PROBE 1/1/failed/metadata_rate_limited\n'
                           'M01_PLAN_PROBE 1/1/failed/private-cookie\n')
            self.assertEqual(probe.filter_log(log, 'M14_PLAN_PROBE'),
                             'M14_PLAN_PROBE 1/1/failed/metadata_rate_limited')
            self.assertEqual(probe.filter_log(log),
                             'M13_PLAN_PROBE 1/1/failed/metadata_rate_limited')
            result = subprocess.run([sys.executable, str(MODULE), 'filter-m14', str(log)],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout,
                             'M14_PLAN_PROBE 1/1/failed/metadata_rate_limited\n')
            self.assertEqual(result.stderr, '')
            with self.assertRaises(ValueError):
                probe.filter_log(log, 'private-cookie')

    def test_only_top_level_classic_m14_failure_runs_diagnostic(self):
        source = ast.parse(OPERATOR.read_text())
        branch = next(node.orelse for node in ast.walk(source) if isinstance(node, ast.If)
                      and any(isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                              and any(isinstance(arg, ast.Constant) and arg.value == 'M01_PLAN_STEP review'
                                      for arg in stmt.value.args)
                              for stmt in node.orelse))

        class Store:
            value = 'classic'

            def read_text(self):
                return self.value

        store = Store()
        def path(value):
            return store if value == '/root/m01-amd64/store' else Path(value)
        diagnose = Mock(return_value='1/1/failed/metadata_rate_limited')
        for mode, work in (('classic', '/var/tmp/wayfindr-m01-proof/operator'),
                           ('containerd', '/var/tmp/wayfindr-m01-proof/operator'),
                           ('classic', '/var/tmp/wayfindr-m01-proof/operator/other')):
            with self.subTest(mode=mode, work=work):
                store.value = mode
                diagnose.reset_mock()
                printed = Mock()
                call = Mock()
                scope = {
                    'operation': OPERATION, 'span': 'm14', 'work': Path(work),
                    'Path': path, 'pair': {'target_tag': TARGET, 'source_amd64_config': IMAGE},
                    'emit_plan_state': Mock(), 'diagnose_m14_plan_failure': diagnose,
                    'print': printed, 'call': call,
                }
                with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
                    exec(compile(ast.Module(body=branch, type_ignores=[]), str(OPERATOR), 'exec'), scope)
                call.assert_not_called()
                if mode == 'classic' and work.endswith('/operator'):
                    diagnose.assert_called_once_with(OPERATION, TARGET, IMAGE)
                    printed.assert_called_once_with(
                        'M01_PLAN_PROBE 1/1/failed/metadata_rate_limited', flush=True)
                else:
                    diagnose.assert_not_called()
                    printed.assert_not_called()

        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        source_runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('if [[ $span == m14 && $store == classic ]]; then', runner)
        self.assertIn('scripts/smoke/m13-amd64/plan_failure.py evidence@127.0.0.1:m01-amd64/plan_failure.py', runner)
        self.assertIn('python3 /root/m01-amd64/plan_failure.py filter-m14 "$log"', source_runner)


if __name__ == '__main__':
    unittest.main()
