"""The M15 newer Plan diagnostic preserves both operation journals."""

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[3]
SHARED = ROOT / 'scripts/smoke/m13-amd64/plan_failure.py'
SPEC = importlib.util.spec_from_file_location('plan_failure_custody', SHARED)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)
sys.modules['plan_failure_custody'] = guard
MODULE = Path(__file__).with_name('plan_failure.py')
SPEC = importlib.util.spec_from_file_location('m15_plan_failure', MODULE)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
OPERATOR = ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py'
OPERATION = {
    **guard.FAILED_STATE,
    'operation_id': '12345678-1234-1234-1234-123456789abc',
    'release_tag': probe.TARGET,
    'operator': {'start': None},
}
PRIVATE = 'private-cookie-or-response'


class M15PlanFailureTests(unittest.TestCase):
    def test_old_plan_record_is_bound_to_verified_post_upgrade_receipt(self):
        old = {
            'operation_id': '12345678-1234-1234-1234-123456789abd',
            'request_id': '12345678-1234-1234-1234-123456789abe',
            'plan_id': 'a' * 64, 'revision': 3, 'release_tag': probe.TARGET,
            'phase': 'blocked', 'checkpoint': 'plan_reported',
            'error': 'execution_not_available', 'mutation_started': False,
            'operator': {'start': None},
        }
        digest = hashlib.sha256((json.dumps(old, sort_keys=True, separators=(',', ':'))
                                 + '\n').encode()).hexdigest()
        receipt = {key: old[key] for key in ('operation_id', 'request_id', 'plan_id',
                                             'revision', 'phase', 'checkpoint', 'error',
                                             'mutation_started')}
        receipt.update({'record_sha256': digest, 'authenticated': True})
        history = {'schema': 1, 'has_more': False, 'active_operation': None,
                   'operations': [old, OPERATION]}
        with tempfile.TemporaryDirectory() as directory:
            old_file = Path(directory) / 'old.json'
            helper_file = Path(directory) / 'helper.json'
            old_file.write_text(json.dumps(receipt))
            helper_file.write_text('{"published_helper_binding_verified":true}')
            with patch.object(probe, 'OLD_RECEIPT', old_file), \
                    patch.object(probe, 'HELPER_RECEIPT', helper_file), \
                    patch.object(guard, 'read_output', return_value=json.dumps(history).encode()):
                self.assertEqual(probe.old_custody()[0], digest)
                history['operations'][0] = {**old, 'revision': 4}
                with patch.object(guard, 'read_output', return_value=json.dumps(history).encode()):
                    with self.assertRaisesRegex(ValueError, 'old_journal_unverified'):
                        probe.old_custody()

    def test_exact_unstarted_containerd_failure_allows_one_read_only_cli_observation(self):
        store = Mock()
        store.read_text.return_value = 'containerd\n'
        raw = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'
        with patch.object(guard, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(guard, 'custody', return_value='source-unchanged') as custody, \
                patch.object(probe, 'old_custody', return_value='old-unchanged') as old_custody, \
                patch.object(guard, 'command', return_value=(1, raw)) as command:
            self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                             '1/1/failed/metadata_rate_limited')
            command.assert_called_once_with(
                (*guard.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                 'wayfindr:update-plan', '--ref=v1.7.0', '--json'), 90)
            self.assertEqual(custody.call_count, 2)
            self.assertEqual(old_custody.call_count, 2)
            for operation, target, source in (
                ({**OPERATION, 'operator': {'start': {'request_id': PRIVATE}}},
                 probe.TARGET, probe.SOURCE_INDEX),
                ({**OPERATION, 'mutation_started': True}, probe.TARGET, probe.SOURCE_INDEX),
                (OPERATION, 'v1.7.2', probe.SOURCE_INDEX),
                (OPERATION, probe.TARGET, 'sha256:' + 'a' * 64),
            ):
                self.assertIsNone(probe.diagnose(operation, target, source))
            store.read_text.return_value = 'classic\n'
            self.assertIsNone(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX))
            command.assert_called_once()

    def test_failed_or_changed_custody_hides_private_cli_result(self):
        store = Mock()
        store.read_text.return_value = 'containerd'
        raw = b'{"schema":1,"status":"failed","reason":"metadata_unavailable"}'
        with patch.object(guard, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(guard, 'custody', side_effect=ValueError(PRIVATE)), \
                patch.object(guard, 'command') as command:
            self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                             'skipped/unknown/unknown/custody_unverified')
            command.assert_not_called()
        with patch.object(guard, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(guard, 'custody', return_value='same'), \
                patch.object(probe, 'old_custody', side_effect=['before', 'after']), \
                patch.object(guard, 'command', return_value=(1, raw)):
            self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                             'unverified/unknown/unknown/custody_changed')

    def test_public_filter_and_cli_hide_private_output(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'operator.log'
            log.write_text('M01_PLAN_PROBE 1/1/failed/metadata_unavailable\n'
                           'M01_PLAN_PROBE 1/1/failed/' + PRIVATE + '\n')
            self.assertEqual(probe.filter_log(log),
                             'M15_PLAN_PROBE 1/1/failed/metadata_unavailable')
            # The guest stages the shared module alongside the M15 filter.
            staged = Path(directory) / 'plan_failure_custody.py'
            staged.write_bytes(SHARED.read_bytes())
            script = Path(directory) / 'plan_failure.py'
            script.write_bytes(MODULE.read_bytes())
            result = subprocess.run([sys.executable, str(script), 'filter', str(log)],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout, 'M15_PLAN_PROBE 1/1/failed/metadata_unavailable\n')
            self.assertEqual(result.stderr, '')

    def test_only_top_level_newer_plan_reaches_diagnostic(self):
        source = ast.parse(OPERATOR.read_text())
        branch = next(node.orelse for node in ast.walk(source) if isinstance(node, ast.If)
                      and any(isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                              and any(isinstance(arg, ast.Constant) and arg.value == 'M01_PLAN_STEP review'
                                      for arg in stmt.value.args)
                              for stmt in node.orelse))

        class Store:
            value = 'containerd'

            def read_text(self):
                return self.value

        store = Store()

        def path(value):
            return store if value == '/root/m01-amd64/store' else Path(value)

        diagnose = Mock(return_value='1/1/failed/metadata_unavailable')
        for mode, work in (('containerd', '/var/tmp/wayfindr-m01-proof/operator'),
                           ('classic', '/var/tmp/wayfindr-m01-proof/operator'),
                           ('containerd', '/var/tmp/wayfindr-m01-proof/operator-old')):
            with self.subTest(mode=mode, work=work):
                store.value = mode
                diagnose.reset_mock()
                printed = Mock()
                call = Mock()
                scope = {
                    'operation': OPERATION, 'span': 'm15', 'work': Path(work),
                    'Path': path, 'pair': {'target_tag': probe.TARGET,
                                           'source_index': probe.SOURCE_INDEX},
                    'emit_plan_state': Mock(), 'diagnose_m15_plan_failure': diagnose,
                    'print': printed, 'call': call,
                }
                with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
                    exec(compile(ast.Module(body=branch, type_ignores=[]), str(OPERATOR), 'exec'), scope)
                call.assert_not_called()
                if mode == 'containerd' and work.endswith('/operator'):
                    diagnose.assert_called_once_with(OPERATION, probe.TARGET, probe.SOURCE_INDEX)
                    printed.assert_called_once_with(
                        'M01_PLAN_PROBE 1/1/failed/metadata_unavailable', flush=True)
                else:
                    diagnose.assert_not_called()
                    printed.assert_not_called()

        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        source_runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('plan_failure.py evidence@127.0.0.1:m15-amd64/plan_failure_custody.py', runner)
        self.assertIn('python3 /root/m15-amd64/plan_failure.py filter "$log"', source_runner)


if __name__ == '__main__':
    unittest.main()
