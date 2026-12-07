"""A failed held probe exposes only a fixed stage from its private log."""

from contextlib import redirect_stderr
import importlib.util
import io
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[3]
PROBE = Path(__file__).with_name('fault.py')
SOURCE_RUNNER = ROOT / 'scripts/smoke/m01-amd64/run-source.sh'


def public_marker(private_log):
    runner = SOURCE_RUNNER.read_text()
    match = re.search(r"grep -E '([^']*M13_HELD_STAGE[^']*)'", runner)
    assert match is not None
    return subprocess.run(['grep', '-E', match.group(1)], input=private_log,
                          text=True, capture_output=True, check=False).stdout


class HeldStageTests(unittest.TestCase):
    def test_invalid_arguments_emit_only_fixed_input_stage(self):
        result = subprocess.run([sys.executable, str(PROBE), 'held'],
                                text=True, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(public_marker(result.stderr), 'M13_HELD_STAGE inputs\n')

    def test_private_exception_and_forged_marker_do_not_leave_guest(self):
        spec = importlib.util.spec_from_file_location('m13_fault_stage', PROBE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def fail_status(_operation):
            raise RuntimeError('private-operation-detail')

        module.status = fail_status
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


if __name__ == '__main__':
    unittest.main()
