"""M13 fault probes expose only bounded stage and diagnosis codes."""

from contextlib import redirect_stderr
import importlib.util
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
PROBE = Path(__file__).with_name('fault.py')
SOURCE_RUNNER = ROOT / 'scripts/smoke/m01-amd64/run-source.sh'


def public_marker(private_log, marker='M13_HELD_STAGE'):
    runner = SOURCE_RUNNER.read_text()
    match = re.search(r"grep -E '([^']*" + marker + r"[^']*)'", runner)
    assert match is not None
    return subprocess.run(['grep', '-E', match.group(1)], input=private_log,
                          text=True, capture_output=True, check=False).stdout


class ArmStageTests(unittest.TestCase):
    def test_invalid_arm_inputs_export_only_the_fixed_stage(self):
        result = subprocess.run([sys.executable, str(PROBE), 'arm'],
                                text=True, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(public_marker(result.stderr + 'M13_ARM_STAGE private-detail\n',
                                       'M13_ARM_STAGE'), 'M13_ARM_STAGE inputs\n')

    def test_helper_preflight_refuses_evidence_owned_mounted_wrapper(self):
        spec = importlib.util.spec_from_file_location('m13_arm_fault', PROBE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        wrapper_sha = 'a' * 64
        with (patch.object(module, 'helper_pid', return_value='123'),
              patch.object(module, 'helper_docker_sha', return_value=wrapper_sha),
              patch.object(module, 'helper_command', return_value='1000:1000:700'),
              patch.object(module, 'helper_docker_version') as version):
            with self.assertRaises(AssertionError):
                module.verify_helper_queue_gate(wrapper_sha)
            version.assert_not_called()


class HeldStageTests(unittest.TestCase):
    def test_invalid_arguments_emit_only_fixed_input_stage(self):
        result = subprocess.run([sys.executable, str(PROBE), 'held'],
                                text=True, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(public_marker(result.stderr), 'M13_HELD_STAGE inputs\n')
        self.assertEqual(public_marker(result.stderr, 'M13_HELD_DIAG'), '')

    def test_private_exception_and_forged_marker_do_not_leave_guest(self):
        spec = importlib.util.spec_from_file_location('m13_fault_stage', PROBE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def fail_status(_operation):
            raise RuntimeError('private-operation-detail')

        module.status = fail_status
        with tempfile.TemporaryDirectory() as directory:
            module.PROOF = Path(directory)
            private = io.StringIO()
            with redirect_stderr(private):
                try:
                    module.held('00000000-0000-4000-8000-000000000000', 'stale')
                except RuntimeError as error:
                    module.failed_held(type(error), error, error.__traceback__)
        self.assertEqual(module.held_stage, 'status_poll')
        self.assertIn('private-operation-detail', private.getvalue())
        self.assertEqual(public_marker(private.getvalue() +
                                       'M13_HELD_STAGE private-operation-detail\n'),
                         'M13_HELD_STAGE status_poll\n')
        self.assertEqual(public_marker(private.getvalue() +
                                       'M13_HELD_DIAG reason=private-operation-detail '
                                       'class=RuntimeError gate=absent\n',
                                       'M13_HELD_DIAG'),
                         'M13_HELD_DIAG reason=status_call_error '
                         'class=RuntimeError gate=absent\n')

    def test_terminal_status_reports_fixed_phase_and_queue_gate_custody(self):
        spec = importlib.util.spec_from_file_location('m13_fault_terminal', PROBE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.status = lambda _operation: {'operation': {'phase': 'succeeded'}}
        module.import_queue_gate_receipts = Mock()
        with tempfile.TemporaryDirectory() as directory:
            module.PROOF = Path(directory)
            module.GATE = module.PROOF / 'gate'
            module.GATE.mkdir()
            (module.GATE / 'operation').write_text('00000000-0000-4000-8000-000000000000\n')
            (module.GATE / 'm13-queue-stop-intent.json').write_text('{}\n')
            (module.GATE / 'm13-queue-stopped.json').write_text('{}\n')
            private = io.StringIO()
            with redirect_stderr(private):
                try:
                    module.held('00000000-0000-4000-8000-000000000000', 'stale')
                except RuntimeError as error:
                    module.failed_held(type(error), error, error.__traceback__)
            self.assertEqual(public_marker(private.getvalue(), 'M13_HELD_DIAG'),
                             'M13_HELD_DIAG reason=terminal_succeeded '
                             'class=RuntimeError gate=stopped\n')
            module.import_queue_gate_receipts.assert_not_called()

    def test_invalid_status_shape_reports_exception_class_without_value(self):
        spec = importlib.util.spec_from_file_location('m13_fault_shape', PROBE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.status = lambda _operation: {'private-token': 'do not print'}
        with tempfile.TemporaryDirectory() as directory:
            module.PROOF = Path(directory)
            private = io.StringIO()
            with redirect_stderr(private):
                try:
                    module.held('00000000-0000-4000-8000-000000000000', 'stale')
                except KeyError as error:
                    module.failed_held(type(error), error, error.__traceback__)
        self.assertEqual(public_marker(private.getvalue(), 'M13_HELD_DIAG'),
                         'M13_HELD_DIAG reason=status_shape_error '
                         'class=KeyError gate=absent\n')
        self.assertNotIn('private-token', public_marker(private.getvalue(),
                                                      'M13_HELD_DIAG'))


if __name__ == '__main__':
    unittest.main()
