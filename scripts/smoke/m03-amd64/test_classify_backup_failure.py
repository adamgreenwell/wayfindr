"""Protect the public M03 backup diagnostics from guest-private log content."""
from __future__ import annotations

from contextlib import redirect_stdout
from importlib import util
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import sys


SCRIPT = Path(__file__).with_name('classify-backup-failure.py')
spec = util.spec_from_file_location('classify_backup_failure', SCRIPT)
assert spec and spec.loader
classifier = util.module_from_spec(spec)
spec.loader.exec_module(classifier)


class BackupFailureDiagnosticsTest(TestCase):
    def test_s3_and_transport_errors_have_fixed_causes(self) -> None:
        cases = {
            'Error executing PutObject: Status Code: 503': 'server_response',
            'HTTP/1.1 404 Not Found': 'client_response',
            'request resulted in a 500 Internal Server Error': 'server_response',
            'NoSuchBucket: The specified bucket does not exist': 'bucket_missing',
            'AccessDenied for hidden-key': 'authorization',
            'cURL error 6: Could not resolve host': 'name_resolution',
            'cURL error 7: Failed to connect': 'connection_refused',
            'cURL error 28: Operation timed out': 'transport_timeout',
            'the upload did not complete': 'incomplete_upload',
            'uploaded 500 of 1000 bytes': 'partial_upload',
            'could not open the local archive to upload': 'local_archive_open',
            'opaque error including hidden-key': 'unclassified',
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(classifier.classify(raw), expected)

    def test_public_output_never_includes_private_error_or_secret(self) -> None:
        private = ('Error executing PutObject on http://172.19.0.1:8334/'
                   ' with secret hidden-key; Status Code: 503')
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ordinary-backup-private.log'
            path.write_text('  Offsite upload to [backups] FAILED: '+private+'.\n')
            output = StringIO()
            with (patch.object(sys, 'argv', [str(SCRIPT), str(path)]),
                  patch.object(classifier, 'gateway_state', return_value='active'),
                  patch.object(classifier, 'endpoint_state', return_value='reachable'),
                  redirect_stdout(output)):
                self.assertEqual(classifier.main(), 0)
        self.assertEqual(output.getvalue(),
                         'cause=server_response gateway=active tcp=reachable\n')
        self.assertNotIn('hidden-key', output.getvalue())
        self.assertNotIn('172.19', output.getvalue())

    def test_missing_endpoint_is_unknown_without_leaking_env(self) -> None:
        with TemporaryDirectory() as tmp:
            self.assertEqual(classifier.endpoint_state(Path(tmp) / 'missing'), 'unknown')

    def test_tcp_probe_uses_only_the_private_configured_gateway(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / '.env'
            path.write_text('WAYFINDR_BACKUP_S3_ENDPOINT=http://172.19.0.1:8334\n'
                            'WAYFINDR_BACKUP_S3_SECRET=hidden-key\n')
            with patch.object(classifier.socket, 'create_connection') as connect:
                self.assertEqual(classifier.endpoint_state(path), 'reachable')
                connect.assert_called_once_with(('172.19.0.1', 8334), timeout=2)
            path.write_text('WAYFINDR_BACKUP_S3_ENDPOINT=https://elsewhere.invalid\n')
            with patch.object(classifier.socket, 'create_connection') as connect:
                self.assertEqual(classifier.endpoint_state(path), 'unknown')
                connect.assert_not_called()


if __name__ == '__main__':
    main()
