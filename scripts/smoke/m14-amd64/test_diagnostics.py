"""Exercise fixed M14 failure labels and the guest-to-job privacy filter."""

from contextlib import redirect_stderr
from email.message import Message
from io import StringIO
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from diagnostics import EXPECTED, csrf_setup_marker, marker  # noqa: E402


class DiagnosticTest(unittest.TestCase):
    def test_marker_keeps_only_fixed_case_check_and_status(self):
        self.assertEqual(marker('no_reauthentication', 'status', 429),
                         'M14_HTTP_DIAG case=no_reauthentication check=status '
                         'expected=428 actual=429')
        self.assertEqual(marker('forbidden_actor', 'reason', 'token-secret'),
                         'M14_HTTP_DIAG case=forbidden_actor check=reason '
                         'expected=422 actual=other')
        with self.assertRaises(ValueError):
            marker('secret-case', 'status', 429)
        with self.assertRaises(ValueError):
            marker('guest_status', 'secret-check', 401)

    def test_export_filter_accepts_one_marker_and_rejects_extra_content(self):
        source = (HERE.parent / 'm01-amd64/run-source.sh').read_text()
        line = next(line for line in source.splitlines()
                    if "grep -E '^M14_HTTP_DIAG " in line)
        pattern = line.split("grep -E '", 1)[1].split("'", 1)[0]
        safe = marker('wrong_password', 'status', 429)
        self.assertIsNotNone(re.fullmatch(pattern, safe))
        for case in EXPECTED:
            self.assertIsNotNone(re.fullmatch(pattern, marker(case, 'setup')),
                                 case)
        self.assertIsNone(re.fullmatch(pattern, safe + ' secret=raw-cookie'))
        self.assertIsNone(re.fullmatch(pattern, 'M14_HTTP_DIAG case=raw-secret'))
        self.assertIn('"$name" == m14_http_refusals', source)

        setup_line = next(line for line in source.splitlines()
                          if "grep -E '^M14_CSRF_SETUP " in line)
        setup_pattern = setup_line.split("grep -E '", 1)[1].split("'", 1)[0]
        safe_setup = csrf_setup_marker('cookie_save', PermissionError('raw-cookie'))
        self.assertIsNotNone(re.fullmatch(setup_pattern, safe_setup))
        self.assertIsNone(re.fullmatch(setup_pattern, safe_setup + ' cookie=raw-cookie'))
        self.assertEqual(csrf_setup_marker('raw-cookie', RuntimeError('secret')),
                         'M14_CSRF_SETUP phase=other exception=RuntimeError')
        self.assertEqual(csrf_setup_marker('read', Exception('secret')),
                         'M14_CSRF_SETUP phase=read exception=Other')

    def test_refusal_failure_keeps_original_assertion_and_emits_no_body(self):
        spec = importlib.util.spec_from_file_location('m14_probe_diagnostic', HERE / 'operator-probe.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_text', return_value=json.dumps({'identity': {}})):
            spec.loader.exec_module(module)
        client = object.__new__(module.Client)
        client.diagnostic_emitted = False
        client.call = lambda *_args, **_kwargs: (429, None, b'raw-cookie')
        output = StringIO()
        with redirect_stderr(output), self.assertRaises(AssertionError):
            client.refusal('no_reauthentication', '/operator/updates/plan', 428)
        self.assertEqual(output.getvalue().strip(),
                         'M14_HTTP_DIAG case=no_reauthentication check=status '
                         'expected=428 actual=429')
        self.assertTrue(client.diagnostic_emitted)
        self.assertNotIn('raw-cookie', output.getvalue())

        client.diagnostic_emitted = False
        client.call = lambda *_args, **_kwargs: (500, None, b'private-post-plan-body')
        output = StringIO()
        with redirect_stderr(output), self.assertRaises(AssertionError):
            client.refusal('stale_plan', '/operator/updates/plan', 409)
        self.assertEqual(output.getvalue().strip(),
                         'M14_HTTP_DIAG case=stale_plan check=status expected=409 actual=500')
        self.assertNotIn('private-post-plan-body', output.getvalue())

    def test_post_plan_setup_and_reauthentication_emit_bounded_markers(self):
        spec = importlib.util.spec_from_file_location('m14_probe_post_diagnostic', HERE / 'operator-probe.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_text', return_value=json.dumps({'identity': {}})):
            spec.loader.exec_module(module)
        client = object.__new__(module.Client)
        client.diagnostic_emitted = False
        with patch.object(Path, 'read_text', return_value='private-id'), \
                patch.object(module, 'private_status', return_value={'operation': {'phase': 'wrong'}}):
            output = StringIO()
            with redirect_stderr(output), self.assertRaises(AssertionError):
                module.post_plan(client)
        self.assertEqual(output.getvalue().strip(),
                         'M14_HTTP_DIAG case=post_state check=setup expected=none actual=none')
        self.assertNotIn('private-id', output.getvalue())

        client.diagnostic_emitted = False
        client.password = 'private-password'
        client.call = lambda *_args, **_kwargs: (429, None, b'private-body')
        output = StringIO()
        with redirect_stderr(output), self.assertRaises(AssertionError):
            client.reauthenticate('private-csrf', 'reauthenticate_before_refusals')
        self.assertEqual(output.getvalue().strip(),
                         'M14_HTTP_DIAG case=reauthenticate_before_refusals '
                         'check=status expected=200 actual=429')
        self.assertNotIn('private-', output.getvalue())

    def test_wrong_role_403_accepts_published_blank_message_and_requires_no_store(self):
        spec = importlib.util.spec_from_file_location('m14_probe_wrong_role', HERE / 'operator-probe.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_text', return_value=json.dumps({'identity': {}})):
            spec.loader.exec_module(module)
        client = object.__new__(module.Client)
        client.diagnostic_emitted = False
        client.password = 'private-password'
        client.cookies = ()
        headers = Message()
        headers['Content-Type'] = 'application/json'
        headers['Cache-Control'] = 'no-store'
        client.call = lambda *_args, **_kwargs: (403, headers, b'{"message":""}')
        start = '/operator/updates/example/start'
        name, receipt = client.refusal('wrong_role', start, 403)
        self.assertEqual(name, 'wrong_role')
        self.assertEqual(receipt['status'], 403)
        self.assertTrue(receipt['public_body_redacted'])
        with self.assertRaises(AssertionError):
            client.refusal('another_case', start, 403)

        client.call = lambda *_args, **_kwargs: (422, headers, b'{"message":""}')
        with redirect_stderr(StringIO()), self.assertRaises(AssertionError):
            client.refusal('wrong_role', start, 422)

        client.call = lambda *_args, **_kwargs: (403, headers, b'{"message":""}')
        headers.replace_header('Cache-Control', 'max-age=60')
        output = StringIO()
        with redirect_stderr(output), self.assertRaises(AssertionError):
            client.refusal('wrong_role', start, 403)
        self.assertEqual(output.getvalue().strip(),
                         'M14_HTTP_DIAG case=wrong_role check=cache expected=403 actual=403')

    def test_csrf_setup_emits_only_status_or_transport_class(self):
        spec = importlib.util.spec_from_file_location('m14_probe_csrf_diagnostic', HERE / 'operator-probe.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_text', return_value=json.dumps({'identity': {}})):
            spec.loader.exec_module(module)
        client = object.__new__(module.Client)
        client.diagnostic_emitted = False
        client.call = lambda *_args, **_kwargs: (302, None, b'private-cookie')
        status_output = StringIO()
        with redirect_stderr(status_output), self.assertRaises(AssertionError):
            client.csrf()
        self.assertEqual(status_output.getvalue().strip(),
                         'M14_HTTP_DIAG case=csrf check=status expected=200 actual=302')
        self.assertTrue(client.diagnostic_emitted)
        self.assertNotIn('private-cookie', status_output.getvalue())

        client.diagnostic_emitted = False
        client.call = lambda *_args, **_kwargs: (200, None, b'<html>private-cookie</html>')
        shape_output = StringIO()
        with redirect_stderr(shape_output), self.assertRaises(AssertionError):
            client.csrf()
        self.assertEqual(shape_output.getvalue().strip(),
                         'M14_HTTP_DIAG case=csrf check=status expected=200 actual=200')
        self.assertTrue(client.diagnostic_emitted)
        self.assertNotIn('private-cookie', shape_output.getvalue())

        client.diagnostic_emitted = False
        def unavailable(*_args, **_kwargs):
            raise URLError('private transport detail')
        client.call = unavailable
        transport_output = StringIO()
        with redirect_stderr(transport_output), self.assertRaises(URLError):
            client.csrf()
        self.assertEqual(transport_output.getvalue().strip(),
                         'M14_HTTP_DIAG case=csrf check=transport expected=200 actual=none')
        self.assertTrue(client.diagnostic_emitted)
        self.assertNotIn('private transport detail', transport_output.getvalue())

    def test_csrf_setup_classifies_body_limit_and_cookie_save_without_body(self):
        spec = importlib.util.spec_from_file_location('m14_probe_setup_diagnostic', HERE / 'operator-probe.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_text', return_value=json.dumps({'identity': {}})):
            spec.loader.exec_module(module)

        class Response:
            status = 200
            headers = {}

            def __init__(self, body, expected_read_limit):
                self.body = body
                self.expected_read_limit = expected_read_limit

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, limit):
                assert limit == self.expected_read_limit
                return self.body[:limit]

        class Opener:
            def __init__(self, body, expected_read_limit):
                self.body = body
                self.expected_read_limit = expected_read_limit

            def open(self, _request, *, timeout):
                assert timeout == 25
                return Response(self.body, self.expected_read_limit)

        class Cookies:
            def __init__(self, failure=None):
                self.failure = failure

            def save(self, **_kwargs):
                if self.failure:
                    raise self.failure

        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'cookies.txt').write_text('private-cookie')
            with patch.object(module, 'WORK', work):
                for body, cookie_failure, expected in (
                    (b'private-cookie' + b'x' * (512 * 1024), None,
                     'M14_CSRF_SETUP phase=body_limit exception=AssertionError'),
                    (b'<html>private-cookie</html>', PermissionError('private-cookie'),
                     'M14_CSRF_SETUP phase=cookie_save exception=PermissionError'),
                ):
                    with self.subTest(expected=expected):
                        client = object.__new__(module.Client)
                        client.base = 'https://example.test:8443'
                        client.opener = Opener(body, 512 * 1024 + 1)
                        client.cookies = Cookies(cookie_failure)
                        client.diagnostic_emitted = False
                        output = StringIO()
                        with redirect_stderr(output), self.assertRaises(
                                AssertionError if cookie_failure is None else PermissionError):
                            client.csrf()
                        self.assertEqual(output.getvalue().splitlines(), [
                            'M14_HTTP_DIAG case=csrf check=setup expected=200 actual=none',
                            expected])
                        self.assertNotIn('private-cookie', output.getvalue())
                        self.assertTrue(client.diagnostic_emitted)

                large_console = (b'<html><head><meta name="csrf-token" content="'
                                 + b'x' * 32 + b'"></head><body>'
                                 + b'y' * 200_000 + b'</body></html>')
                client = object.__new__(module.Client)
                client.base = 'https://example.test:8443'
                client.opener = Opener(large_console, 512 * 1024 + 1)
                client.cookies = Cookies()
                client.diagnostic_emitted = False
                self.assertEqual(client.csrf(), 'x' * 32)
                self.assertFalse(client.diagnostic_emitted)

                client.opener = Opener(b'z' * 65_537, 65_537)
                with self.assertRaises(AssertionError):
                    client.call('/operator/updates/status')
                self.assertEqual(client.call_phase, 'body_limit')


if __name__ == '__main__':
    unittest.main()
