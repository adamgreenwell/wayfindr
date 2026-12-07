"""M15 Plan diagnostics preserve operation custody on both helper versions."""

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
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
OLD_OPERATION = {
    **OPERATION, 'executor_version': '0.11.0', 'revision': 3,
    'request_id': '12345678-1234-1234-1234-123456789abd',
    'executor_generation': '12345678-1234-1234-1234-123456789abe',
}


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

    def test_old_plan_requires_old_helper_generation_and_unchanged_source(self):
        installation = '12345678-1234-1234-1234-123456789abf'
        status = {
            'active_operation': None, 'helper_version': '0.11.0',
            'installation_id': installation, 'generation': OLD_OPERATION['executor_generation'],
            'revision': 3, 'operation': OLD_OPERATION,
        }
        ids = {role: f'{number:064x}' for number, role in enumerate(guard.APP_ROLES, 1)}
        roles = '\n'.join(ids.values()).encode()
        inspected = json.dumps([
            {'Id': cid, 'Image': probe.SOURCE_INDEX, 'RestartCount': 0,
             'State': {'Running': True, 'StartedAt': 'fixed'},
             'Config': {'Labels': {'com.docker.compose.service': role,
                                  'com.docker.compose.project': 'wayfindr-self-hosting',
                                  'com.docker.compose.oneoff': 'False'}}}
            for role, cid in ids.items()
        ]).encode()
        raw = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'

        def observations(record):
            return (json.dumps(record).encode(), roles, inspected)

        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            enrollment = install / '.updater-enrolled'
            enrollment.write_text(installation)
            config = install / '.env'
            store = install / 'store'
            store.write_text('containerd')
            good = observations(status)
            blocked = 'skipped/unknown/unknown/custody_unverified'

            def observe_cli(*_args):
                if label == 'configuration changed':
                    config.write_text('changed')
                return 1, raw

            for label, readings, result, count in (
                ('same', good + good, '1/1/failed/metadata_rate_limited', 1),
                ('helper', observations({**status, 'helper_version': '0.11.1'}), blocked, 0),
                ('executor', observations({**status, 'operation': {
                    **OLD_OPERATION, 'executor_version': '0.11.1'}}), blocked, 0),
                ('generation', observations({**status, 'generation': installation}), blocked, 0),
                ('active', observations({**status, 'active_operation': installation}), blocked, 0),
                ('roles changed', good + (good[0], good[1], inspected.replace(b'fixed', b'changed')),
                 'unverified/unknown/unknown/custody_changed', 1),
                ('configuration changed', good + good, 'unverified/unknown/unknown/custody_changed', 1),
            ):
                config.write_text('initial')
                with self.subTest(label=label), patch.object(guard, 'STORE', store), \
                        patch.object(guard, 'INSTALL', install), \
                        patch.object(guard, 'CONFIG_FILES', (enrollment, config)), \
                        patch('os.geteuid', return_value=0), \
                        patch.object(guard, 'read_output', side_effect=readings), \
                        patch.object(probe, 'old_custody') as newer_receipt, \
                        patch.object(guard, 'command', side_effect=observe_cli) as command:
                    self.assertEqual(probe.diagnose_old(OLD_OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                                     result)
                    self.assertEqual(command.call_count, count)
                    if count:
                        command.assert_called_once_with(
                            (*guard.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                             'wayfindr:update-plan', '--ref=v1.7.0', '--json'), 90)
                    newer_receipt.assert_not_called()

    def test_old_plan_rejects_other_old_states_and_identities_without_cli(self):
        with patch('os.geteuid', return_value=0), patch.object(guard, 'command') as command:
            for operation, target, image in (
                ({**OLD_OPERATION, 'phase': 'preparing'}, probe.TARGET, probe.SOURCE_INDEX),
                ({**OLD_OPERATION, 'operator': {'start': {}}}, probe.TARGET, probe.SOURCE_INDEX),
                ({**OLD_OPERATION, 'executor_version': '0.11.1'}, probe.TARGET, probe.SOURCE_INDEX),
                (OLD_OPERATION, 'v1.7.2', probe.SOURCE_INDEX),
                (OLD_OPERATION, probe.TARGET, 'sha256:' + 'a' * 64),
            ):
                self.assertIsNone(probe.diagnose_old(operation, target, image))
            command.assert_not_called()

    def test_public_filter_and_cli_hide_private_output(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'operator.log'
            log.write_text('M01_PLAN_PROBE 1/1/failed/metadata_unavailable\n'
                           'M01_PLAN_PROBE 1/1/failed/' + PRIVATE + '\n'
                           'M01_OLD_PLAN_PROBE 1/1/failed/metadata_rate_limited\n'
                           'M01_OLD_PLAN_PROBE 1/1/failed/' + PRIVATE + '\n')
            self.assertEqual(probe.filter_log(log),
                             'M15_PLAN_PROBE 1/1/failed/metadata_unavailable')
            # The guest stages the shared module alongside the M15 filter.
            staged = Path(directory) / 'plan_failure_custody.py'
            staged.write_bytes(SHARED.read_bytes())
            script = Path(directory) / 'plan_failure.py'
            script.write_bytes(MODULE.read_bytes())
            for action, output in (
                ('filter', 'M15_PLAN_PROBE 1/1/failed/metadata_unavailable'),
                ('filter-old', 'M15_OLD_PLAN_PROBE 1/1/failed/metadata_rate_limited'),
            ):
                result = subprocess.run([sys.executable, str(script), action, str(log)],
                                        check=True, capture_output=True, text=True)
                self.assertEqual(result.stdout, output + '\n')
                self.assertEqual(result.stderr, '')

    def test_old_and_newer_plan_failures_select_their_own_diagnostics(self):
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

        root = '/var/tmp/wayfindr-m01-proof/operator'
        for mode, work, enabled, expected in (
            ('containerd', root, True, 'newer'),
            ('containerd', root, False, 'newer'),
            ('classic', root, False, None),
            ('containerd', root + '-old', True, 'old'),
            ('containerd', root + '-old', False, None),
            ('classic', root + '-old', True, None),
        ):
            with self.subTest(mode=mode, work=work, enabled=enabled):
                store.value = mode
                diagnostics = {name: Mock(return_value='1/1/failed/metadata_unavailable')
                               for name in ('newer', 'old')}
                printed = Mock()
                call = Mock()
                scope = {
                    'operation': OPERATION, 'span': 'm15', 'work': Path(work),
                    'Path': path, 'pair': {'target_tag': probe.TARGET,
                                           'source_index': probe.SOURCE_INDEX},
                    'os': SimpleNamespace(environ={'WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC': '1'}
                                          if enabled else {}),
                    'emit_plan_state': Mock(),
                    'diagnose_m15_plan_failure': diagnostics['newer'],
                    'diagnose_m15_old_plan_failure': diagnostics['old'],
                    'print': printed, 'call': call,
                }
                with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
                    exec(compile(ast.Module(body=branch, type_ignores=[]), str(OPERATOR), 'exec'), scope)
                call.assert_not_called()
                for name, diagnostic in diagnostics.items():
                    if name == expected:
                        diagnostic.assert_called_once_with(OPERATION, probe.TARGET, probe.SOURCE_INDEX)
                    else:
                        diagnostic.assert_not_called()
                if expected:
                    marker = 'M01_OLD_PLAN_PROBE' if expected == 'old' else 'M01_PLAN_PROBE'
                    printed.assert_called_once_with(
                        marker + ' 1/1/failed/metadata_unavailable', flush=True)
                else:
                    printed.assert_not_called()

        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        source_runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        arm_runner = (ROOT / 'scripts/smoke/m15-arm64/run-two-vms.sh').read_text()
        self.assertIn('plan_failure.py evidence@127.0.0.1:m15-amd64/plan_failure_custody.py', runner)
        self.assertIn('python3 /root/m15-amd64/plan_failure.py filter "$log"', source_runner)
        self.assertIn('python3 /root/m15-amd64/plan_failure.py filter-old "$log"', source_runner)
        self.assertIn("if [[ $span == m15 && $store == containerd ]]; then\n"
                      "  guest_ssh 'sudo env WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC=1", runner)
        self.assertNotIn('WAYFINDR_M15_OLD_PLAN_DIAGNOSTIC', arm_runner)


if __name__ == '__main__':
    unittest.main()
