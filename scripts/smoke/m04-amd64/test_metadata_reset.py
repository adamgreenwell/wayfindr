"""Fail-closed tests for the M04 public metadata reset probe."""

import contextlib
import importlib.util
import io
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).with_name('metadata-reset.py')
spec = importlib.util.spec_from_file_location('m04_metadata_reset', SOURCE)
MODULE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MODULE)
NOW = 1_796_600_000


def response(status, *headers):
    return ('HTTP/2 ' + str(status) + '\r\n' +
            ('\r\n'.join(headers) + '\r\n' if headers else '') +
            '\r\n').encode('ascii')


def core_response(status, remaining, reset=NOW + 300, *headers):
    return response(status, 'X-RateLimit-Resource: core', 'X-RateLimit-Limit: 60',
                    f'X-RateLimit-Remaining: {remaining}',
                    f'X-RateLimit-Reset: {reset}', *headers)


class MetadataResetTests(unittest.TestCase):
    def test_exact_core_reset_is_bounded_and_proxy_preface_is_ignored(self):
        raw = response(200) + core_response(403, 0)
        self.assertEqual(MODULE.wait_seconds(raw, NOW), (305, 'core_reset'))

    def test_secondary_retry_after_is_bounded(self):
        self.assertEqual(MODULE.wait_seconds(response(429, 'Retry-After: 42'), NOW),
                         (43, 'retry_after'))
        self.assertEqual(MODULE.wait_seconds(
            b'HTTP/1.1 403 Forbidden\r\nX-RateLimit-Resource: core\r\n'
            b'X-RateLimit-Limit: 60\r\nX-RateLimit-Remaining: 0\r\n'
            + f'X-RateLimit-Reset: {NOW + 300}\r\n\r\n'.encode(), NOW),
            (305, 'core_reset'))

    def test_curl_http2_status_accepts_separator_with_empty_reason(self):
        raw = core_response(403, 0).replace(b'HTTP/2 403\r\n', b'HTTP/2 403 \r\n', 1)
        self.assertEqual(MODULE.wait_seconds(raw, NOW), (305, 'core_reset'))
        malformed = raw.replace(b'HTTP/2 403 \r\n', b'HTTP/2 403 \t\r\n', 1)
        with self.assertRaises(MODULE.Unverified):
            MODULE.wait_seconds(malformed, NOW)

    def test_public_budget_can_reset_or_have_enough_headroom(self):
        self.assertEqual(MODULE.wait_seconds(
            core_response(200, 0), NOW),
            (305, 'core_reset'))
        self.assertEqual(MODULE.wait_seconds(
            core_response(200, 2), NOW),
            (305, 'core_reset'))
        self.assertEqual(MODULE.wait_seconds(
            core_response(200, 3), NOW),
            (0, 'budget_available'))

    def test_ready_budget_requires_unique_core_identity_and_plausible_reset(self):
        invalid = [
            response(200, 'X-RateLimit-Limit: 60', 'X-RateLimit-Remaining: 3',
                     f'X-RateLimit-Reset: {NOW + 300}'),
            response(200, 'X-RateLimit-Resource: search', 'X-RateLimit-Limit: 60',
                     'X-RateLimit-Remaining: 3', f'X-RateLimit-Reset: {NOW + 300}'),
            response(200, 'X-RateLimit-Resource: core', 'X-RateLimit-Remaining: 3',
                     f'X-RateLimit-Reset: {NOW + 300}'),
            response(200, 'X-RateLimit-Resource: core', 'X-RateLimit-Limit: 5000',
                     'X-RateLimit-Remaining: 3', f'X-RateLimit-Reset: {NOW + 300}'),
            response(200, 'X-RateLimit-Resource: core', 'X-RateLimit-Limit: 60',
                     'X-RateLimit-Remaining: 3'),
            core_response(200, 61),
            core_response(200, 3, NOW - 1),
            core_response(200, 3, NOW + 4_000),
            core_response(200, 3, NOW + 300, 'X-RateLimit-Resource: core'),
            core_response(200, 3, NOW + 300, 'X-RateLimit-Limit: 60'),
            core_response(200, 3, NOW + 300, f'X-RateLimit-Reset: {NOW + 300}'),
        ]
        for raw in invalid:
            with self.subTest(raw=raw), self.assertRaises(MODULE.Unverified):
                MODULE.wait_seconds(raw, NOW)

    def test_unknown_budget_never_authorizes_a_retry(self):
        samples = [
            response(200),
            core_response(200, 3, NOW + 300, 'Retry-After: 42'),
            core_response(403, 1),
            response(403, 'X-RateLimit-Resource: core', 'X-RateLimit-Limit: 60',
                     'X-RateLimit-Remaining: 0'),
            core_response(403, 0, NOW + 300, 'X-RateLimit-Remaining: 0'),
            core_response(403, 0, NOW + 4_000),
            response(429, 'Retry-After: 900'),
            response(429, 'Retry-After: twenty'),
            response(403, 'X-RateLimit-Resource: core', 'X-RateLimit-Limit: 60',
                     'X-RateLimit-Remaining: 0', 'X-RateLimit-Reset: invalid'),
            core_response(403, 0) + b'unexpected output',
        ]
        for raw in samples:
            with self.subTest(raw=raw), self.assertRaises(MODULE.Unverified):
                MODULE.wait_seconds(raw, NOW)

    def test_main_uses_same_web_container_and_emits_only_fixed_markers(self):
        raw = core_response(403, 0)
        result = subprocess.CompletedProcess([], 0, stdout=raw, stderr=b'private')
        errors = io.StringIO()
        with patch.object(MODULE.subprocess, 'run', return_value=result) as execute, \
                patch.object(MODULE.time, 'time', return_value=NOW), \
                patch.object(MODULE.time, 'sleep') as sleep, \
                contextlib.redirect_stderr(errors):
            self.assertEqual(MODULE.main(), 0)
        command = execute.call_args.args[0]
        self.assertEqual(command[:6], ['docker', 'exec', '-w', '/app/apps/server',
                                        MODULE.WEB, 'curl'])
        self.assertEqual(command[-1], MODULE.URL)
        self.assertNotIn('Authorization', ' '.join(command))
        sleep.assert_called_once_with(305)
        self.assertEqual(errors.getvalue().splitlines(),
                         ['M04_METADATA_WAIT core_reset',
                          'M04_METADATA_WAIT retry_permitted'])

    def test_host_php_probe_uses_same_guest_user_without_docker(self):
        result = subprocess.CompletedProcess([], 0,
            stdout=core_response(200, 3), stderr=b'private')
        errors = io.StringIO()
        with patch.object(MODULE.subprocess, 'run', return_value=result) as execute, \
                patch.object(MODULE.time, 'time', return_value=NOW), \
                patch.object(MODULE.time, 'sleep') as sleep, \
                contextlib.redirect_stderr(errors):
            self.assertEqual(MODULE.main('host-php'), 0)
        command = execute.call_args.args[0]
        self.assertEqual(command[:5], ['runuser', '-u', 'www-data', '--', 'curl'])
        self.assertEqual(command[-1], MODULE.URL)
        self.assertNotIn('docker', command)
        self.assertNotIn('Authorization', ' '.join(command))
        sleep.assert_not_called()
        self.assertEqual(errors.getvalue().splitlines(),
                         ['M04_METADATA_WAIT budget_available',
                          'M04_METADATA_WAIT retry_permitted'])

    def test_main_fails_closed_without_sleep_or_raw_headers(self):
        result = subprocess.CompletedProcess([], 0, stdout=response(200),
                                             stderr=b'private')
        errors = io.StringIO()
        with patch.object(MODULE.subprocess, 'run', return_value=result), \
                patch.object(MODULE.time, 'sleep') as sleep, \
                contextlib.redirect_stderr(errors):
            self.assertEqual(MODULE.main(), 1)
        sleep.assert_not_called()
        self.assertEqual(errors.getvalue(), 'M04_METADATA_WAIT reset_unverified\n')

    def test_main_retries_without_sleep_only_for_verified_available_budget(self):
        result = subprocess.CompletedProcess([], 0,
            stdout=core_response(200, 3), stderr=b'private')
        errors = io.StringIO()
        with patch.object(MODULE.subprocess, 'run', return_value=result), \
                patch.object(MODULE.time, 'time', return_value=NOW), \
                patch.object(MODULE.time, 'sleep') as sleep, \
                contextlib.redirect_stderr(errors):
            self.assertEqual(MODULE.main(), 0)
        sleep.assert_not_called()
        self.assertEqual(errors.getvalue().splitlines(),
                         ['M04_METADATA_WAIT budget_available',
                          'M04_METADATA_WAIT retry_permitted'])

    def test_failure_wrapper_forwards_only_bounded_wait_markers(self):
        source = SOURCE.with_name('run-source-docker.sh').read_text()
        function = source.split('run_step() {', 1)[1].split('\nrun_step runtime', 1)[0]
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            (proof / 'logs').mkdir()
            private = ('printf "%s\\n" "M04_REFUSAL_STAGE cli_refusal" '
                       '"M04_REFUSAL_DETAIL metadata_rate_limited" '
                       '"M04_METADATA_WAIT core_reset" '
                       '"M04_METADATA_WAIT private_token" '
                       '"M04_METADATA_WAIT retry_permitted" >&2; exit 1')
            script = ('set -euo pipefail\nproof=' + shlex.quote(str(proof)) +
                      '\nowner=external-docker\nrun_step() {' + function +
                      '\nrun_step both_refusals bash -c ' + shlex.quote(private) + '\n')
            result = subprocess.run(['bash', '-c', script], capture_output=True,
                                    text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn('M04 refusal stage: cli_refusal.', result.stderr)
        self.assertIn('M04 refusal detail: metadata_rate_limited.', result.stderr)
        self.assertIn('M04 metadata wait: core_reset.', result.stderr)
        self.assertIn('M04 metadata wait: retry_permitted.', result.stderr)
        self.assertNotIn('private_token', result.stderr)


if __name__ == '__main__':
    unittest.main()
