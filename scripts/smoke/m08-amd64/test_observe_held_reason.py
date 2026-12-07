"""Check held-observer failure stages and the public runner boundary."""

import ast
from contextlib import ExitStack, redirect_stderr
from io import StringIO
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('observe.py')
SOURCE_RUNNER = Path(__file__).resolve().parents[1] / 'm01-amd64' / 'run-source.sh'
OPERATION = 'operation-id'
spec = importlib.util.spec_from_file_location('m08_observe_held', SCRIPT)
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)


def held_status():
    return {
        'operation': {
            'phase': 'recovery_required', 'checkpoint': 'drained',
            'error': 'writer_unverified', 'mutation_started': False,
            'protection': {'hold_owned': True, 'archive_sha256': None,
                           'custody_verified': False},
            'apply': {'migration_started': False, 'migration_verified': False},
            'revision': 12,
        },
        'active_operation': OPERATION,
    }


class HeldReasonTests(unittest.TestCase):
    def run_observer(self, *, status=None, failure=None):
        output = StringIO()
        with ExitStack() as stack:
            mocks = {
                'wait_for': stack.enter_context(patch.object(
                    observe, 'wait_for', return_value=status or held_status())),
                'source_roles': stack.enter_context(patch.object(observe, 'source_roles')),
                'gate_marker': stack.enter_context(patch.object(observe, 'gate_marker')),
                'archive_absent': stack.enter_context(patch.object(observe, 'archive_absent')),
                'command': stack.enter_context(patch.object(
                    observe, 'command', return_value=json.dumps([
                        {'State': {'Running': False, 'ExitCode': 79}}]))),
                'writer_probe': stack.enter_context(patch.object(observe.subprocess, 'run')),
                'active_writer': stack.enter_context(patch.object(
                    observe, 'active_writer', return_value={'backend_pid': 42})),
                'http_fence': stack.enter_context(patch.object(
                    observe, 'http_fence', return_value={'health': 503, 'login': 503})),
                'save': stack.enter_context(patch.object(observe, 'save')),
            }
            if failure is not None:
                name, error = failure
                mocks[name].side_effect = error
                with redirect_stderr(output), self.assertRaises(Exception) as caught:
                    observe.held(OPERATION)
                self.assertIs(caught.exception, error)
            else:
                with redirect_stderr(output):
                    observe.held(OPERATION)
            return output.getvalue(), mocks['save'].call_args

    def test_status_failures_expose_only_fixed_outcomes(self):
        cases = (
            (RuntimeError('private fixture value'), 'status_poll'),
            (RuntimeError('unexpected_terminal_failed_safe'), 'unexpected_terminal'),
            (RuntimeError('checkpoint_not_observed'), 'checkpoint_timeout'),
        )
        for error, expected in cases:
            with self.subTest(expected=expected):
                output, receipt = self.run_observer(failure=('wait_for', error))
                self.assertEqual(output, f'M08_HELD_REASON {expected}\n')
                self.assertIsNone(receipt)

    def test_actual_wait_for_marks_early_terminal_result(self):
        terminal = held_status()
        terminal['operation']['phase'] = 'failed_safe'
        output = StringIO()
        with patch.object(observe, 'status', return_value=terminal):
            with redirect_stderr(output), self.assertRaisesRegex(
                    RuntimeError, 'unexpected_terminal_failed_safe'):
                observe.held(OPERATION)
        self.assertEqual(output.getvalue(), 'M08_HELD_REASON unexpected_terminal\n')

    def test_assertion_groups_name_the_failed_boundary(self):
        cases = (
            ('operation_state', lambda s: s['operation'].__setitem__('error', 'other')),
            ('protection', lambda s: s['operation']['protection'].__setitem__('hold_owned', False)),
            ('apply', lambda s: s['operation']['apply'].__setitem__('migration_started', True)),
            ('active_operation', lambda s: s.__setitem__('active_operation', None)),
        )
        for expected, change in cases:
            with self.subTest(expected=expected):
                status = held_status()
                change(status)
                output = StringIO()
                with patch.object(observe, 'wait_for', return_value=status):
                    with redirect_stderr(output), self.assertRaises(AssertionError):
                        observe.held(OPERATION)
                self.assertEqual(output.getvalue(), f'M08_HELD_REASON {expected}\n')

    def test_late_failures_keep_private_errors_in_the_guest_log(self):
        for name, expected in (
            ('source_roles', 'source_roles'), ('gate_marker', 'gate_marker'),
            ('archive_absent', 'archive_absent'), ('command', 'backup_state'),
            ('writer_probe', 'writer_probe'), ('active_writer', 'writer_active'),
            ('http_fence', 'http_fence'), ('save', 'receipt_write'),
        ):
            with self.subTest(expected=expected):
                error = RuntimeError('private fixture value')
                output, receipt = self.run_observer(failure=(name, error))
                self.assertEqual(output, f'M08_HELD_REASON {expected}\n')
                if name != 'save':
                    self.assertIsNone(receipt)

    def test_success_keeps_the_receipt_and_emits_no_failure_marker(self):
        output, receipt = self.run_observer()
        self.assertEqual(output, '')
        self.assertEqual(receipt.args[0], 'm08-timeout-held.json')
        self.assertEqual(receipt.args[1]['backup_exit_code'], 79)
        self.assertEqual(receipt.args[1]['writer']['backend_pid'], 42)

    def test_runner_exports_only_allowed_marker_and_original_exit(self):
        source = SOURCE_RUNNER.read_text()
        line = next(line for line in source.splitlines()
                    if "grep -E '^M08_HELD_REASON " in line)
        pattern = line.split("'", 2)[1]
        match = re.fullmatch(r'\^M08_HELD_REASON \(([^)]+)\)\$', pattern)
        self.assertIsNotNone(match)
        allowed = set(match.group(1).split('|'))
        function = next(node for node in ast.parse(SCRIPT.read_text()).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'held')
        emitted = {node.value.value for node in ast.walk(function)
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'stage'
                           for target in node.targets)
                   and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)}
        self.assertEqual(allowed, emitted)

        body = source.split('run_step() {', 1)[1].split(
            '\n}\n\nif [[ ${1:-} == resume ]]; then', 1)[0]
        private = 'private fixture value'
        command = "printf '%s\\n' 'M08_HELD_REASON backup_state' " + shlex.quote(
            'M08_HELD_REASON backup_state ' + private) + ' ' + shlex.quote(
            'M08_HELD_REASON ' + private) + ' ' + shlex.quote(
            'Traceback: ' + private) + '; exit 17'
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'logs').mkdir()
            script = ('set -euo pipefail\nproof="$PROOF_DIR"\nrun_step() {' + body
                      + '\n}\nrun_step m08_timeout_held bash -c ' + shlex.quote(command) + '\n')
            result = subprocess.run(['bash', '-c', script], capture_output=True, text=True,
                                    env={**os.environ, 'PROOF_DIR': directory})
            self.assertEqual(result.returncode, 17)
            self.assertEqual(result.stderr.count('M08_HELD_REASON backup_state\n'), 1)
            self.assertIn('M01 source stage failed: m08_timeout_held (unknown, exit 17).',
                          result.stderr)
            self.assertNotIn(private, result.stderr)
            self.assertIn(private, (Path(directory) / 'logs' / 'm08_timeout_held.log').read_text())


if __name__ == '__main__':
    unittest.main()
