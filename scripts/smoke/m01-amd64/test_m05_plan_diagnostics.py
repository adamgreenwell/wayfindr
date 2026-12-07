#!/usr/bin/env python3
"""M05 Plan failures expose only bounded diagnostics from the guest log."""

from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).with_name('run-source.sh').read_text()
START = SOURCE.index('run_step() {')
WRAPPER = SOURCE[START:SOURCE.index('\nif [[ ${1:-} == resume ]]', START)]


class M05PlanDiagnosticsTest(unittest.TestCase):
    def run_failed_step(self, stage, lines, diagnostic_lines=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'logs').mkdir()
            probe = root / 'probe.sh'
            probe.write_text('#!/bin/sh\n' + ''.join(
                "printf '%s\\n' " + shlex.quote(line) + ' >&2\n' for line in lines
            ) + 'exit 1\n')
            probe.chmod(0o700)
            wrapper = WRAPPER
            if diagnostic_lines is not None:
                diagnostic = root / 'diagnostic.py'
                diagnostic.write_text(''.join('print(' + repr(line) + ')\n'
                                              for line in diagnostic_lines))
                wrapper = wrapper.replace('/root/m05-amd64/diagnose-source-roles.py',
                                          str(diagnostic))
            commands = (f'set -euo pipefail\numask 077\nproof={shlex.quote(directory)}\n'
                        f'{wrapper}\nrun_step {stage} {shlex.quote(str(probe))}\n')
            result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                    text=True, check=False)
            private_log = (root / 'logs' / (stage + '.log')).read_text()
            return result, private_log

    def test_pull_plan_reports_whitelisted_http_refusal_without_private_log(self):
        result, private_log = self.run_failed_step('m05_pull_plan', [
            'M01_PLAN_STEP reauthenticate',
            'M01_PLAN_HTTP reauthenticate/429/other',
            'private operator password and request body',
            'M01_PLAN_HTTP reauthenticate/418/private_reason',
        ])
        self.assertEqual(result.returncode, 1)
        self.assertIn('M01_PLAN_STEP reauthenticate', result.stderr)
        self.assertIn('M01_PLAN_HTTP reauthenticate/429/other', result.stderr)
        self.assertIn('m05_pull_plan (plan_http_refused, exit 1)', result.stderr)
        self.assertNotIn('private operator password', result.stderr)
        self.assertNotIn('private_reason', result.stderr)
        self.assertIn('private operator password', private_log)

    def test_metadata_plan_reports_whitelisted_state(self):
        result, _ = self.run_failed_step('m05_metadata_plan', [
            'M01_PLAN_STEP settle',
            'M01_PLAN_STATE blocked/prepare_started/prepare_failed',
            'private response body',
        ])
        self.assertEqual(result.returncode, 1)
        self.assertIn('M01_PLAN_STATE blocked/prepare_started/prepare_failed', result.stderr)
        self.assertIn('M01_PLAN_STEP settle', result.stderr)
        self.assertIn('m05_metadata_plan (plan_unsettled, exit 1)', result.stderr)
        self.assertNotIn('private response body', result.stderr)

    def test_m15_old_plan_uses_existing_bounded_http_diagnostic(self):
        result, private_log = self.run_failed_step('m15_old_plan', [
            'M01_PLAN_STEP reauthenticate',
            'M01_PLAN_HTTP reauthenticate/429/metadata_rate_limited',
            'private operator password and response body',
            'M01_PLAN_HTTP reauthenticate/418/private_reason',
        ])
        self.assertEqual(result.returncode, 1)
        self.assertIn('M01_PLAN_STEP reauthenticate', result.stderr)
        self.assertIn('M01_PLAN_HTTP reauthenticate/429/metadata_rate_limited',
                      result.stderr)
        self.assertIn('m15_old_plan (plan_http_refused, exit 1)', result.stderr)
        self.assertNotIn('private operator password', result.stderr)
        self.assertNotIn('private_reason', result.stderr)
        self.assertIn('private operator password', private_log)

    def test_restart_role_failure_only_reports_fixed_diagnostic_enums(self):
        for stage in ('m05_roles_after_proxy', 'm05_roles_after_pull'):
            with self.subTest(stage=stage):
                result, private_log = self.run_failed_step(stage, [
                    'private role inspection detail',
                ], [
                    'M05_DOCKER_LIVE_RESTORE disabled',
                    'M05_ROLE_DIAG role=web reason=missing',
                    'M05_ROLE_DIAG role=web reason=private_secret',
                    'private Docker inspection detail',
                ])
                self.assertEqual(result.returncode, 1)
                self.assertIn('M05_DOCKER_LIVE_RESTORE disabled', result.stderr)
                self.assertIn('M05_ROLE_DIAG role=web reason=missing', result.stderr)
                self.assertIn(f'{stage} (source_roles_unverified, exit 1)', result.stderr)
                self.assertNotIn('private_secret', result.stderr)
                self.assertNotIn('private Docker inspection detail', result.stderr)
                self.assertNotIn('private role inspection detail', result.stderr)
                self.assertIn('private role inspection detail', private_log)

    def test_capture_pull_reports_only_fixed_stage_and_exception(self):
        result, private_log = self.run_failed_step('m05_capture_pull', [
            'M05_CAPTURE_STAGE protection exception=AssertionError',
            'M05_CAPTURE_STAGE private_secret exception=AssertionError',
            'M05_CAPTURE_STAGE apply exception=private_secret',
            'private operation status and request ID',
        ])
        self.assertEqual(result.returncode, 1)
        self.assertIn('M05_CAPTURE_STAGE protection exception=AssertionError',
                      result.stderr)
        self.assertIn('m05_capture_pull (unknown, exit 1)', result.stderr)
        self.assertNotIn('private_secret', result.stderr)
        self.assertNotIn('private operation status', result.stderr)
        self.assertIn('private operation status', private_log)


if __name__ == '__main__':
    unittest.main()
