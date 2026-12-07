"""M14 may classify one failed Plan without exporting private details."""

import ast
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[3]
MODULE = ROOT / 'scripts/smoke/m13-amd64/plan_failure.py'
SPEC = importlib.util.spec_from_file_location('shared_plan_failure', MODULE)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
OPERATOR = ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py'
TARGET = 'v1.7.2'
PAIR = json.loads(OPERATOR.with_name('release-pairs.json').read_text())['identity']
IMAGES = {'classic': PAIR['source_amd64_config'], 'containerd': PAIR['source_index']}
INSTALLATION = '12345678-1234-1234-1234-123456789abc'
OPERATION = {
    **probe.FAILED_STATE, 'operator': {'start': None}, 'release_tag': TARGET,
    'operation_id': '12345678-1234-1234-1234-123456789abd',
    'request_id': '12345678-1234-1234-1234-123456789abe',
    'executor_generation': '12345678-1234-1234-1234-123456789abf',
    'revision': 3,
}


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

    def test_only_top_level_m14_failure_selects_store_image_identity(self):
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
        root = '/var/tmp/wayfindr-m01-proof/operator'
        for mode, work in (('classic', root), ('containerd', root),
                           ('classic', root + '/other'), ('containerd', root + '/other')):
            with self.subTest(mode=mode, work=work):
                store.value = mode
                diagnose.reset_mock()
                printed = Mock()
                call = Mock()
                scope = {
                    'operation': OPERATION, 'span': 'm14', 'work': Path(work),
                    'Path': path, 'pair': PAIR,
                    'emit_plan_state': Mock(), 'diagnose_m14_plan_failure': diagnose,
                    'print': printed, 'call': call,
                }
                with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
                    exec(compile(ast.Module(body=branch, type_ignores=[]), str(OPERATOR), 'exec'), scope)
                call.assert_not_called()
                if work == root:
                    diagnose.assert_called_once_with(
                        OPERATION, TARGET, IMAGES[mode], expected_store=mode)
                    printed.assert_called_once_with(
                        'M01_PLAN_PROBE 1/1/failed/metadata_rate_limited', flush=True)
                else:
                    diagnose.assert_not_called()
                    printed.assert_not_called()

    def test_both_m14_stores_stage_and_project_the_shared_fence(self):
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        harness = runner.split('\ncopy_harness() {\n', 1)[1].split('\n}\n', 1)[0]
        shell = """
set -euo pipefail
span=m14 store=$1 m13=false
scp_options=()
scp() { printf '%s\\n' "$*"; }
guest_ssh() { printf '%s\\n' "$*"; }
"""
        for mode in IMAGES:
            with self.subTest(mode=mode):
                stage = subprocess.run(['bash', '-c', shell + harness, 'copy_harness', mode],
                                       check=True, capture_output=True, text=True)
                self.assertIn('scripts/smoke/m13-amd64/plan_failure.py '
                              'evidence@127.0.0.1:m01-amd64/plan_failure.py', stage.stdout)
                self.assertIn('sudo cp -a /home/evidence/m01-amd64/. /root/m01-amd64/', stage.stdout)
        source_runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('if [[ "$name" == operator_plan && ${release_span:-} == m14 ]]; then', source_runner)
        self.assertIn('python3 /root/m01-amd64/plan_failure.py filter-m14 "$log"', source_runner)

    def test_custody_requires_exact_store_image_before_and_after_probe(self):
        status = json.dumps({
            'active_operation': None, 'helper_version': '0.11.1',
            'installation_id': INSTALLATION, 'operation': OPERATION,
            'generation': OPERATION['executor_generation'], 'revision': OPERATION['revision'],
        }).encode()
        ids = {role: f'{number:064x}' for number, role in enumerate(probe.APP_ROLES, 1)}
        role_list = '\n'.join(ids.values()).encode()
        raw = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'

        def inspect(image):
            return json.dumps([
                {'Id': cid, 'Image': image, 'RestartCount': 0,
                 'State': {'Running': True, 'StartedAt': '2026-12-07T15:17:34Z'},
                 'Config': {'Labels': {'com.docker.compose.service': role,
                                      'com.docker.compose.project': 'wayfindr-self-hosting',
                                      'com.docker.compose.oneoff': 'False'}}}
                for role, cid in ids.items()
            ]).encode()

        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            enrollment = install / '.updater-enrolled'
            enrollment.write_text(INSTALLATION)
            store = install / 'store'
            for mode, image in IMAGES.items():
                other = next(value for value in IMAGES.values() if value != image)
                store.write_text(mode)
                matching = (status, role_list, inspect(image))
                mismatched = (status, role_list, inspect(other))
                for before, after, result, calls in (
                    (matching, matching, '1/1/failed/metadata_rate_limited', 1),
                    (mismatched, matching, 'skipped/unknown/unknown/custody_unverified', 0),
                    (matching, mismatched, 'unverified/unknown/unknown/custody_changed', 1),
                ):
                    with self.subTest(mode=mode, result=result), \
                            patch.object(probe, 'STORE', store), patch.object(probe, 'INSTALL', install), \
                            patch.object(probe, 'CONFIG_FILES', (enrollment,)), \
                            patch('os.geteuid', return_value=0), \
                            patch.object(probe, 'read_output', side_effect=before + after), \
                            patch.object(probe, 'command', return_value=(1, raw)) as command:
                        self.assertEqual(
                            probe.diagnose(OPERATION, TARGET, image, expected_store=mode), result)
                        self.assertEqual(command.call_count, calls)
                        if calls:
                            command.assert_called_once_with(
                                (*probe.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                                 'wayfindr:update-plan', '--ref=v1.7.2', '--json'), 90)
                with patch.object(probe, 'STORE', store), patch('os.geteuid', return_value=0), \
                        patch.object(probe, 'command') as command:
                    preparing = {**OPERATION, 'phase': 'preparing'}
                    self.assertIsNone(probe.diagnose(preparing, TARGET, image, expected_store=mode))
                    other_mode = next(item for item in IMAGES if item != mode)
                    self.assertIsNone(probe.diagnose(OPERATION, TARGET, image, expected_store=other_mode))
                    command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
