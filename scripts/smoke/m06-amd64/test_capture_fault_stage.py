"""The capture probe exposes a fixed stage while keeping details private."""

from pathlib import Path
import subprocess
import sys
import unittest


class CaptureStageTests(unittest.TestCase):
    def test_invalid_arguments_emit_fixed_input_stage(self):
        result = subprocess.run([sys.executable,
                                 str(Path(__file__).with_name('capture-fault.py'))],
                                text=True, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('M06_CAPTURE_STAGE inputs\n', result.stderr)


if __name__ == '__main__':
    unittest.main()
