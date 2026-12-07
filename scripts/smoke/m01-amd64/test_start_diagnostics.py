#!/usr/bin/env python3
"""Failed Starts expose fixed codes without leaking the guest's private log."""

from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).with_name('run-source.sh').read_text()
START = SOURCE.index('run_step() {')
WRAPPER = SOURCE[START:SOURCE.index('\nif [[ ${1:-} == resume ]]', START)]


class StartDiagnosticsTest(unittest.TestCase):
    def run_failed_step(self, stage, lines):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'logs').mkdir()
            probe = root / 'probe.sh'
            probe.write_text('#!/bin/sh\n' + ''.join(
                "printf '%s\\n' " + shlex.quote(line) + ' >&2\n' for line in lines
            ) + 'exit 1\n')
            probe.chmod(0o700)
            commands = (f'set -euo pipefail\numask 077\nproof={shlex.quote(directory)}\n'
                        f'{WRAPPER}\nrun_step {stage} {shlex.quote(str(probe))}\n')
            result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                    text=True, check=False)
            private_log = (root / 'logs' / (stage + '.log')).read_text()
            return result, private_log

    def test_route_throttle_exports_only_allowed_codes(self):
        for stage in ('operator_start', 'm06_fault_start'):
            with self.subTest(stage=stage):
                result, private_log = self.run_failed_step(stage, [
                    'M01_START_STEP reauthenticate',
                    'M01_START_HTTP reauthenticate/429/other',
                    'private operator password, request ID, and body',
                    'M01_START_HTTP submit/503/private_secret',
                    'M01_START_HTTP submit/418/metadata_rate_limited',
                ])
                self.assertEqual(result.returncode, 1)
                self.assertIn('M01_START_STEP reauthenticate', result.stderr)
                self.assertIn('M01_START_HTTP reauthenticate/429/other', result.stderr)
                self.assertNotIn('private operator', result.stderr)
                self.assertNotIn('private_secret', result.stderr)
                self.assertNotIn('/418/', result.stderr)
                self.assertIn('private operator', private_log)

    def test_public_metadata_refusal_identifies_review_or_submit(self):
        for route in ('review', 'submit'):
            with self.subTest(route=route):
                result, _ = self.run_failed_step('operator_start', [
                    f'M01_START_STEP {route}',
                    f'M01_START_HTTP {route}/503/metadata_rate_limited',
                    'private release response body',
                ])
                self.assertEqual(result.returncode, 1)
                self.assertIn(f'M01_START_HTTP {route}/503/metadata_rate_limited',
                              result.stderr)
                self.assertNotIn('private release response body', result.stderr)

    def test_ambiguous_submit_only_exports_stage(self):
        result, _ = self.run_failed_step('operator_start', [
            'M01_START_STEP submit',
            'private request ID and transport failure',
        ])
        self.assertEqual(result.returncode, 1)
        self.assertIn('M01_START_STEP submit', result.stderr)
        self.assertNotIn('private request ID', result.stderr)
        self.assertNotIn('M01_START_HTTP', result.stderr)


if __name__ == '__main__':
    unittest.main()
