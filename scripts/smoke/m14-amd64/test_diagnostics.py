"""Exercise fixed M14 failure labels and the guest-to-job privacy filter."""

from contextlib import redirect_stderr
from io import StringIO
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
from urllib.error import URLError


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from diagnostics import marker  # noqa: E402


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
        self.assertIsNone(re.fullmatch(pattern, safe + ' secret=raw-cookie'))
        self.assertIsNone(re.fullmatch(pattern, 'M14_HTTP_DIAG case=raw-secret'))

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


if __name__ == '__main__':
    unittest.main()
