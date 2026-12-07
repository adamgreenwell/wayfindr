"""M12 failures expose only fixed guest-local diagnostic categories."""

import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name('run-interrupted.py')
RUNNER = Path(__file__).resolve().parents[1] / 'm01-amd64' / 'run-source.sh'
spec = importlib.util.spec_from_file_location('m12_run_interrupted', SCRIPT)
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


class DiagnosticTests(unittest.TestCase):
    def test_known_failure_is_bounded(self):
        self.assertEqual(
            run.diagnostic('gate_arm', RuntimeError('helper_docker_gate_not_visible')),
            'M12_DIAG stage=gate_arm reason=helper_docker_gate_not_visible')

    def test_private_exception_and_command_are_never_emitted(self):
        private = 'secret-container-identity'
        for error in (RuntimeError(private), ValueError(private),
                      subprocess.TimeoutExpired(['docker', private], 1)):
            line = run.diagnostic('gate_arm', error)
            self.assertNotIn(private, line)
            self.assertRegex(line, r'^M12_DIAG stage=gate_arm reason=')
        self.assertEqual(run.diagnostic('private-stage', RuntimeError(private)),
                         'M12_DIAG stage=preflight reason=other')

    def test_runner_exports_only_matching_marker_and_preserves_failure(self):
        source = RUNNER.read_text()
        marker = next(line for line in source.splitlines()
                      if "grep -E '^M12_DIAG stage=" in line)
        pattern = marker.split("'", 2)[1]
        match = re.fullmatch(
            r'\^M12_DIAG stage=\(([^)]+)\) reason=\(([^)]+)\)\$', pattern)
        self.assertIsNotNone(match)
        self.assertEqual(set(match.group(1).split('|')), run.DIAGNOSTIC_STAGES)
        self.assertEqual(set(match.group(2).split('|')), run.DIAGNOSTIC_REASONS)

        start = source.index('run_step() {')
        end = source.index('\nif [[ ', start)
        wrapper = source[start:end]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'logs').mkdir()
            probe = root / 'probe.sh'
            probe.write_text(
                '#!/bin/sh\n'
                'printf "%s\\n" "private Docker output" >&2\n'
                'printf "%s\\n" "M12_DIAG stage=gate_arm reason=helper_docker_gate_not_visible" >&2\n'
                'printf "%s\\n" "M12_DIAG stage=private reason=secret" >&2\n'
                'exit 23\n')
            probe.chmod(0o755)
            command = ('set -euo pipefail\nproof=' + str(root) + '\n'
                       + wrapper + '\nrun_step m12_interrupted_migration '
                       + str(probe) + '\n')
            result = subprocess.run(['bash', '-c', command], capture_output=True,
                                    text=True, check=False)
            self.assertEqual(result.returncode, 23)
            self.assertIn('M12_DIAG stage=gate_arm reason=helper_docker_gate_not_visible',
                          result.stderr)
            self.assertNotIn('private Docker output', result.stderr)
            self.assertNotIn('reason=secret', result.stderr)
            self.assertIn('private Docker output',
                          (root / 'logs/m12_interrupted_migration.log').read_text())


if __name__ == '__main__':
    unittest.main()
