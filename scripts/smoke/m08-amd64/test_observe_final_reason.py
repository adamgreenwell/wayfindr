"""Check that final-observer failures expose only bounded stage labels."""

import ast
from contextlib import redirect_stderr
from io import StringIO
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('observe.py')
SOURCE_RUNNER = Path(__file__).resolve().parents[1] / 'm01-amd64' / 'run-source.sh'
spec = importlib.util.spec_from_file_location('m08_observe', SCRIPT)
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)


class FinalReasonTests(unittest.TestCase):
    def assert_reason(self, expected, action):
        output = StringIO()
        with redirect_stderr(output), self.assertRaises(Exception):
            action()
        self.assertEqual(output.getvalue(), f'M08_FINAL_REASON {expected}\n')

    def test_private_status_error_stays_behind_fixed_reason(self):
        with patch.object(observe, 'status', side_effect=RuntimeError('private fixture value')):
            self.assert_reason('status', lambda: observe.final('operation-id'))

    def test_terminal_state_failure_names_its_group(self):
        value = {'operation': {'phase': 'failed_safe', 'checkpoint': 'previous_serving_verified',
                               'mutation_started': False}, 'active_operation': None}
        with patch.object(observe, 'status', return_value=value):
            self.assert_reason('operation_state', lambda: observe.final('operation-id'))

    def test_late_backup_order_failure_names_its_group(self):
        operation = 'operation-id'
        value = {'operation': {
            'phase': 'succeeded', 'checkpoint': 'serving_verified', 'mutation_started': True,
            'apply': {'migration_verified': True, 'services_verified': True,
                      'origin_verified': True, 'configuration_committed': True},
            'protection': {'custody_verified': True, 'phase': 'retained'}},
            'active_operation': None}
        receipts = {
            'm08-writer-settled-commit.json': {'commit_observed_at': '2026-12-06T23:10:00Z'},
            'm08-settled-drained.json': {'writer': {'started_at': '2026-12-06T23:00:00Z'},
                                        'observed_at': '2026-12-06T23:01:00Z'}}
        backup = [{'State': {'Running': False, 'ExitCode': 0,
                             'FinishedAt': '2026-12-06T23:09:59Z'}}]
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / 'protection' / operation
            archive.mkdir(parents=True)
            for name in ('archive.tar.gz', 'receipt.json'):
                (archive / name).write_bytes(b'bounded test')
            with (patch.object(observe, 'STATE', Path(temporary)),
                  patch.object(observe, 'status', return_value=value),
                  patch.object(observe, 'gate_released'),
                  patch.object(observe, 'read', side_effect=receipts.__getitem__),
                  patch.object(observe, 'command', return_value=json.dumps(backup))):
                self.assert_reason('backup_order', lambda: observe.final(operation))

    def test_runner_whitelist_drops_private_log_lines(self):
        line = next(line for line in SOURCE_RUNNER.read_text().splitlines()
                    if "grep -E '^M08_FINAL_REASON " in line)
        pattern = line.split("'", 2)[1]
        match = re.fullmatch(r'\^M08_FINAL_REASON \(([^)]+)\)\$', pattern)
        self.assertIsNotNone(match)
        allowed = set(match.group(1).split('|'))
        function = next(node for node in ast.parse(SCRIPT.read_text()).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'final')
        emitted = {node.value.value for node in ast.walk(function)
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'stage'
                           for target in node.targets)
                   and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)}
        self.assertEqual(allowed, emitted)
        private = 'private fixture value'
        sample = ('M08_FINAL_REASON backup_order\n'
                  'M08_FINAL_REASON private fixture value\n'
                  'Traceback: ' + private + '\n')
        result = subprocess.run(['grep', '-E', pattern], input=sample,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, 'M08_FINAL_REASON backup_order\n')
        self.assertNotIn(private, result.stdout)


if __name__ == '__main__':
    unittest.main()
