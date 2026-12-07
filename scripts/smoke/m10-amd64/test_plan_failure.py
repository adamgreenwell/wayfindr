"""The M10 Plan classifier never treats a later read as the original outcome."""

import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import diagnostics
import plan_failure as probe


IMAGE = 'sha256:' + 'd' * 64
TARGET = 'v1.7.2'
OPERATION = {**probe.FAILED_STATE, 'operation_id': '12345678-1234-1234-1234-123456789abc',
             'request_id': '12345678-1234-1234-1234-123456789abd',
             'executor_generation': '12345678-1234-1234-1234-123456789abe',
             'revision': 3, 'release_tag': TARGET, 'operator': {'start': None}}
PRIVATE_VALUE = 'private-cookie-or-response'


class PlanFailureTest(unittest.TestCase):
    def test_classifier_admits_only_exact_codes(self):
        valid = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'
        self.assertEqual(probe.classify(1, valid), '1/1/failed/metadata_rate_limited')
        cases = (
            (1, valid.replace(b'metadata_rate_limited', PRIVATE_VALUE.encode()), '1/1/failed/other'),
            (1, valid.replace(b'"schema":1', b'"schema":true'), '1/unknown/unknown/other'),
            (1, valid.replace(b'"schema":1', b'"schema":1,"schema":1'), '1/unknown/unknown/other'),
            (1, valid[:-1] + b',"private":"raw"}', '1/1/unknown/other'),
            (1, valid + b' private output', '1/unknown/unknown/other'),
            (127, valid, 'other/1/unknown/other'),
            (0, valid, '0/1/unknown/other'),
            (1, b' ' * (probe.MAX_OUTPUT + 1), '1/unknown/unknown/other'),
        )
        for code, raw, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(probe.classify(code, raw), expected)
                self.assertNotIn(PRIVATE_VALUE, probe.classify(code, raw))

    def test_separate_success_and_blocked_receipts_export_no_private_fields(self):
        receipt = {'schema': 1, 'status': 'update_available',
                   'plan_id': 'a' * 64, 'private': PRIVATE_VALUE}
        self.assertEqual(probe.classify(0, json.dumps(receipt)), '0/1/update_available/none')
        receipt['status'] = 'identity_unknown'
        self.assertEqual(probe.classify(78, json.dumps(receipt)), '78/1/identity_unknown/none')
        self.assertEqual(probe.classify(0, json.dumps(receipt)), '0/1/unknown/other')

    def test_only_exact_unstarted_classic_failure_makes_one_fixed_cli_call(self):
        store = Mock()
        store.read_text.return_value = 'classic\n'
        raw = b'{"schema":1,"status":"failed","reason":"metadata_unavailable"}'
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'custody', return_value='unchanged') as custody, \
                patch.object(probe, 'command', return_value=(1, raw)) as call:
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE), '1/1/failed/metadata_unavailable')
            call.assert_called_once_with(
                (*probe.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                 'wayfindr:update-plan', '--ref=v1.7.2', '--json'), 90)
            self.assertEqual(custody.call_count, 2)

            start_recorded = {**OPERATION, 'operator': {'start': {'request_id': PRIVATE_VALUE}}}
            missing_start = {**OPERATION, 'operator': {}}
            for state in (start_recorded, missing_start, {**OPERATION, 'checkpoint': 'plan_reported'},
                          {**OPERATION, 'mutation_started': True}, {**OPERATION, 'source': {}}):
                self.assertIsNone(probe.diagnose(state, TARGET, IMAGE))
            store.read_text.return_value = 'containerd\n'
            self.assertIsNone(probe.diagnose(OPERATION, TARGET, IMAGE))
            self.assertEqual(call.call_count, 1)

    def test_failed_precheck_skips_and_changed_custody_suppresses_cli_result(self):
        store = Mock()
        store.read_text.return_value = 'classic'
        observed = b'{"schema":1,"status":"failed","reason":"metadata_forbidden"}'
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'command', return_value=(1, observed)) as call, \
                patch.object(probe, 'custody', side_effect=ValueError(PRIVATE_VALUE)):
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE), 'skipped/unknown/unknown/custody_unverified')
            call.assert_not_called()
        with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                patch.object(probe, 'command', return_value=(1, observed)) as call, \
                patch.object(probe, 'custody', side_effect=['before', 'after']):
            self.assertEqual(probe.diagnose(OPERATION, TARGET, IMAGE), 'unverified/unknown/unknown/custody_changed')
            call.assert_called_once()

    def test_custody_refuses_other_operation_or_docker_oneoff(self):
        current = {'active_operation': None, 'helper_version': '0.11.1', 'revision': 10,
                   'installation_id': OPERATION['request_id'], 'generation': OPERATION['executor_generation'],
                   'operation': copy.deepcopy(OPERATION)}
        ids = [str(i) * 64 for i in range(len(probe.APP_ROLES))]
        roles = [
            {'Id': cid, 'Image': IMAGE, 'RestartCount': 0,
             'State': {'Running': True, 'StartedAt': 'start'},
             'Config': {'Labels': {'com.docker.compose.project': 'wayfindr-self-hosting',
                                   'com.docker.compose.service': role, 'com.docker.compose.oneoff': 'False'}}}
            for cid, role in zip(ids, probe.APP_ROLES)
        ]

        def outputs():
            return iter((json.dumps(current).encode(), '\n'.join(ids).encode(), json.dumps(roles).encode()))

        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            marker = install / '.updater-enrolled'
            marker.write_text(current['installation_id'])
            with patch.object(probe, 'INSTALL', install), patch.object(probe, 'CONFIG_FILES', (marker,)):
                with patch.object(probe, 'read_output', side_effect=outputs()):
                    self.assertEqual(set(probe.custody(OPERATION, IMAGE)[3]), set(probe.APP_ROLES))
                roles[0]['Config']['Labels']['com.docker.compose.oneoff'] = 'True'
                with patch.object(probe, 'read_output', side_effect=outputs()):
                    with self.assertRaisesRegex(ValueError, 'serving_roles_unverified'):
                        probe.custody(OPERATION, IMAGE)
                current['operation']['operation_id'] = OPERATION['request_id']
                with patch.object(probe, 'read_output', side_effect=outputs()):
                    with self.assertRaisesRegex(ValueError, 'operation_custody_unverified'):
                        probe.custody(OPERATION, IMAGE)

    def test_both_nested_filters_reject_any_unlisted_probe_value(self):
        for raw in ('1/1/failed/' + PRIVATE_VALUE, '1/2/failed/metadata_rate_limited',
                    '42/1/failed/metadata_rate_limited', '1/1/' + PRIVATE_VALUE + '/none'):
            self.assertEqual(diagnostics.nested_plan_markers('M01_PLAN_PROBE ' + raw, ''), [])
        known = 'M10_PLAN_PROBE 1/1/failed/metadata_rate_limited'
        self.assertEqual(diagnostics.nested_plan_markers(
            'M01_PLAN_PROBE 1/1/failed/metadata_rate_limited', PRIVATE_VALUE), [known])
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'operator.log'
            log.write_text(known + '\nM10_PLAN_PROBE 1/1/failed/' + PRIVATE_VALUE + '\n')
            self.assertEqual(diagnostics.filter_nested_plan(log), [known])

    def test_unsettled_plan_stops_before_review_marker_or_http_call(self):
        path = Path(__file__).resolve().parent.parent / 'm01-amd64/m01-patch-operator.py'
        source = ast.parse(path.read_text())
        branch = next(node.orelse for node in ast.walk(source) if isinstance(node, ast.If)
                      and any(isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                              and any(isinstance(arg, ast.Constant) and arg.value == 'M01_PLAN_STEP review'
                                      for arg in stmt.value.args)
                              for stmt in node.orelse))
        scope = {'operation': OPERATION, 'span': 'restart',
                 'work': Path('/var/tmp/wayfindr-m01-proof/operator/pre_migration'), 'Path': Path,
                 'pair': {'target_tag': TARGET, 'source_amd64_config': IMAGE},
                 'emit_plan_state': Mock(), 'diagnose_m10_plan_failure': Mock(return_value='0/1/update_available/none'),
                 'print': Mock(), 'call': Mock()}
        module = ast.Module(body=branch, type_ignores=[])
        with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
            exec(compile(module, str(path), 'exec'), scope)
        scope['call'].assert_not_called()
        scope['print'].assert_called_once_with('M01_PLAN_PROBE 0/1/update_available/none', flush=True)


if __name__ == '__main__':
    unittest.main()
