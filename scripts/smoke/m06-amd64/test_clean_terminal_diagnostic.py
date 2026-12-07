"""M06 clean terminal diagnostics retain operation custody and privacy."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[3]
DIAGNOSTIC = Path(__file__).with_name('clean-terminal-diagnostic.py')
OPERATION = '11111111-1111-4111-8111-111111111111'


class CleanTerminalDiagnosticTest(unittest.TestCase):
    def diagnose(self, value, operation=OPERATION):
        result = subprocess.run(
            [sys.executable, str(DIAGNOSTIC), operation],
            input=json.dumps(value), text=True, capture_output=True, check=True)
        self.assertEqual(result.stderr, '')
        return result.stdout.strip()

    def test_failed_safe_exposes_only_published_codes(self):
        status = {
            'schema': 1, 'helper_version': '0.11.0',
            'installation_id': 'private-installation',
            'operation': {
                'operation_id': OPERATION, 'phase': 'failed_safe',
                'checkpoint': 'previous_serving_verified',
                'error': 'backup_failed', 'mutation_started': False,
                'private_receipt': 'private-source-path',
                'apply': {'phase': 'fallback', 'error': 'backup_failed'},
                'protection': {'phase': 'resuming', 'error': 'backup_failed',
                               'hold_owned': False},
            },
        }
        line = self.diagnose(status)
        self.assertEqual(
            line, 'M06_CLEAN_TERMINAL phase=failed_safe '
            'checkpoint=previous_serving_verified error=backup_failed '
            'apply=fallback apply_error=backup_failed protection=resuming '
            'protection_error=backup_failed mutation=false hold=false')
        for private in (OPERATION, 'private-installation', 'private-source-path'):
            self.assertNotIn(private, line)

    def test_unknown_values_and_private_errors_are_redacted(self):
        status = {'schema': 1, 'helper_version': '0.11.0', 'operation': {
            'operation_id': OPERATION, 'phase': 'secret-phase',
            'checkpoint': 'secret-checkpoint', 'error': 'secret-error',
            'mutation_started': 'secret-flag',
            'apply': {'phase': 'secret-apply', 'error': 'secret-apply-error'},
            'protection': {'phase': 'secret-protection',
                           'error': 'secret-protection-error',
                           'hold_owned': 'secret-hold'},
        }}
        self.assertEqual(
            self.diagnose(status),
            'M06_CLEAN_TERMINAL phase=other checkpoint=other error=other '
            'apply=other apply_error=other protection=other '
            'protection_error=other mutation=other hold=other')
        status['operation']['error'] = True
        self.assertIn(' error=other ', self.diagnose(status))

    def test_status_must_belong_to_expected_operation_and_helper(self):
        status = {'schema': 1, 'helper_version': '0.11.0',
                  'operation': {'operation_id': OPERATION, 'phase': 'failed_safe'}}
        self.assertEqual(self.diagnose(status, 'another-operation'),
                         'M06_CLEAN_TERMINAL unavailable')
        status['helper_version'] = '0.11.1'
        self.assertEqual(self.diagnose(status), 'M06_CLEAN_TERMINAL unavailable')
        status['helper_version'] = '0.11.0'
        status['schema'] = True
        self.assertEqual(self.diagnose(status), 'M06_CLEAN_TERMINAL unavailable')
        result = subprocess.run([sys.executable, str(DIAGNOSTIC), OPERATION],
                                input='{private-status', text=True,
                                capture_output=True, check=True)
        self.assertEqual(result.stdout, 'M06_CLEAN_TERMINAL unavailable\n')
        self.assertEqual(result.stderr, '')

    def test_failed_optional_probe_preserves_terminal_marker_and_exit(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        start = source.index('    if [[ "$phase" == failed_safe || '
                             '"$phase" == recovery_required || '
                             '"$phase" == cancelled ]]; then')
        branch = source[start:source.index('    sleep 5', start)]
        for span in ('disk', 'backup'):
            with self.subTest(span=span):
                shell = f'''set -euo pipefail
release_span={span}
operation={OPERATION}
status='{{}}'
phase=failed_safe
python3() {{ printf 'private diagnostic failure\\n' >&2; return 37; }}
{branch}
printf 'unreachable\\n'
'''
                result = subprocess.run(['bash', '-c', shell], text=True,
                                        capture_output=True, check=False)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr,
                                 'M01 source update ended at failed_safe.\n')
                self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
