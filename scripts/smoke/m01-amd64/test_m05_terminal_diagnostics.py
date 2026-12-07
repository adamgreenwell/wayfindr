#!/usr/bin/env python3
"""M05 terminal diagnostics expose fixed state codes, never private status."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


DIAGNOSTIC = Path(__file__).parent.parent / 'm05-amd64' / 'terminal-diagnostic.py'
CAPTURE = Path(__file__).parent.parent / 'm05-amd64' / 'capture-fault.py'


class M05TerminalDiagnosticsTest(unittest.TestCase):
    def diagnose(self, status):
        result = subprocess.run([sys.executable, str(DIAGNOSTIC)],
                                input=json.dumps(status), text=True,
                                capture_output=True, check=True)
        return result.stdout.strip()

    def test_recovery_required_classifies_checkpoint_and_error(self):
        line = self.diagnose({'operation': {
            'operation_id': 'private-operation-id',
            'phase': 'recovery_required', 'checkpoint': 'target_download_intent',
            'error': 'artifact_verification_failed', 'mutation_started': False,
            'apply': {'phase': 'recovery_required'},
            'protection': {'phase': 'resuming', 'hold_owned': True},
        }})
        self.assertEqual(line, 'M05_PULL_TERMINAL phase=recovery_required '
                         'checkpoint=target_download_intent '
                         'error=artifact_verification_failed apply=recovery_required '
                         'protection=resuming mutation=false hold=true')
        self.assertNotIn('private-operation-id', line)

    def test_unexpected_values_are_redacted(self):
        line = self.diagnose({'operation': {
            'phase': 'secret-phase', 'checkpoint': 'private-checkpoint',
            'error': 'private-error', 'mutation_started': 'private-flag',
            'apply': {'phase': 'private-apply'},
            'protection': {'phase': 'private-protection',
                           'hold_owned': 'private-hold'},
        }})
        self.assertEqual(line, 'M05_PULL_TERMINAL phase=other checkpoint=other '
                         'error=other apply=other protection=other '
                         'mutation=other hold=other')
        self.assertNotIn('private', line)

    def test_capture_fault_reports_fixed_input_stage(self):
        result = subprocess.run([sys.executable, str(CAPTURE)], text=True,
                                capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('M05_CAPTURE_STAGE inputs exception=AssertionError',
                      result.stderr)


if __name__ == '__main__':
    unittest.main()
