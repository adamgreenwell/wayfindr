"""Keep resource and probe failures distinct from proven Caddy archive damage."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


CLASSIFIER = Path(__file__).with_name('classify-caddy-extract.sh')


def classify(extract=None, probe=None, probe_status='0'):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        archive = root / 'archive.tar.gz'
        archive.write_bytes(b'private archive placeholder')
        destination = root / 'destination'
        destination.mkdir()
        extract_log = root / 'extract.log'
        probe_log = root / 'probe.log'
        if extract is not None:
            extract_log.write_text(extract)
        if probe is not None:
            probe_log.write_text(probe)
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; m03_caddy_extract_reason "$2" "$3" "$4" "$5" "$6"',
             'bash', str(CLASSIFIER), str(archive), str(destination),
             str(extract_log), probe_status, str(probe_log)],
            capture_output=True, text=True, check=True)
        return result.stdout.strip()


def archive_state(path, expected, env=None):
    result = subprocess.run(
        ['bash', '-c', 'source "$1"; m03_caddy_archive_state "$2" "$3"',
         'bash', str(CLASSIFIER), str(path), expected],
        capture_output=True, text=True, check=True, env=env)
    assert result.stderr == ''
    return result.stdout.strip()


def manifest_sha(path):
    return subprocess.run(
        ['bash', '-c', 'set -euo pipefail; source "$1"; '
         'if expected=$(m03_caddy_manifest_sha "$2"); then '
         'printf "accepted:%s\\n" "$expected"; else printf "rejected\\n"; exit 1; fi',
         'bash', str(CLASSIFIER), str(path)],
        capture_output=True, text=True)


def handoff_operation(operation, log):
    return subprocess.run(
        ['bash', '-c', 'set -euo pipefail; source "$1"; '
         'if m03_caddy_require_operation "$2" >"$3" 2>&1; then '
         'printf "accepted\\n"; else m03_caddy_emit_handoff_reason "$3"; exit 1; fi',
         'bash', str(CLASSIFIER), operation, str(log)],
        capture_output=True, text=True)


class CaddyExtractClassifierTest(unittest.TestCase):
    def test_handoff_accepts_complete_uuid_and_bounds_invalid_reason(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private-handoff.log'
            valid = '12345678-1234-1234-1234-123456789abc'
            result = handoff_operation(valid, log)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, 'accepted\n', ''))
            for malformed in (valid.replace('-1234-', '-', 1),
                              valid.upper(), valid + '-extra',
                              '12345678-1234-1234-1234-123456789abg',
                              valid + '\nprivate secret'):
                with self.subTest(malformed=malformed):
                    result = handoff_operation(malformed, log)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (1, '', 'M03_HANDOFF_REASON operation_invalid\n'))
                    self.assertEqual(log.read_text(),
                                     'M03_HANDOFF_REASON operation_invalid\n')

    def test_extract_disk_full_precedes_failed_list_probe(self):
        self.assertEqual(classify('tar: No space left on device',
                                  'gzip: invalid compressed data', '2'), 'no_space')

    def test_missing_private_probe_log_is_not_archive_corruption(self):
        self.assertEqual(classify(None, None, '2'), 'archive_probe_unavailable')

    def test_probe_disk_full_is_not_archive_corruption(self):
        self.assertEqual(classify(None, 'tar: No space left on device', '2'), 'no_space')

    def test_other_resource_failures_precede_probe(self):
        for extract, expected in (('tar: Read-only file system', 'read_only'),
                                  ('tar: Permission denied', 'permission_denied')):
            with self.subTest(expected=expected):
                self.assertEqual(classify(extract, 'gzip: invalid compressed data', '2'),
                                 expected)

    def test_only_explicit_corruption_proves_corrupt_archive(self):
        self.assertEqual(classify('tar: extraction failed',
                                  'gzip: stdin: unexpected end of file', '2'),
                         'archive_corrupt')
        self.assertEqual(classify('tar: extraction failed',
                                  'tar: I/O error', '2'), 'archive_probe_unavailable')

    def test_missing_extract_output_stays_unknown(self):
        self.assertEqual(classify(None, '', '0'), 'extract_output_unavailable')

    def test_archive_can_disappear_after_a_verified_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'private-caddy-archive.tar.gz'
            original = b'private Caddy archive fixture'
            expected = hashlib.sha256(original).hexdigest()
            path.write_bytes(original)
            self.assertEqual(archive_state(path, expected), 'hash_match')
            path.unlink()
            self.assertEqual(archive_state(path, expected), 'missing')
            path.write_bytes(b'different archive')
            self.assertEqual(archive_state(path, expected), 'hash_mismatch')

    def test_manifest_hash_must_survive_an_if_condition(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'handoff-files.json'
            expected = hashlib.sha256(b'private Caddy archive fixture').hexdigest()
            for files, accepted in (({'source-caddy-private-before.tar.gz': expected}, True),
                                    ({}, False),
                                    ({'source-caddy-private-before.tar.gz': 'invalid'}, False)):
                with self.subTest(files=files):
                    path.write_text(json.dumps({'schema': 1, 'files': files}))
                    result = manifest_sha(path)
                    self.assertEqual(result.returncode == 0, accepted)
                    self.assertEqual(result.stdout,
                                     f'accepted:{expected}\n' if accepted else 'rejected\n')
                    self.assertEqual(result.stderr, '')

    def test_only_allowlisted_handoff_reason_leaves_private_log(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private-handoff.log'
            secret = hashlib.sha256(b'private archive').hexdigest()
            log.write_text('jq: /private/handoff-files.json: parse error\n'
                           'M03_HANDOFF_REASON bundle_extract_failed\n'
                           f'M03_HANDOFF_REASON caddy_hash_unavailable {secret}\n'
                           'M03_HANDOFF_REASON caddy_hash_unavailable\n'
                           f'{secret} /private/source-caddy-private-before.tar.gz\n')
            result = subprocess.run(
                ['bash', '-c', 'source "$1"; m03_caddy_emit_handoff_reason "$2"',
                 'bash', str(CLASSIFIER), str(log)],
                capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr,
                             'M03_HANDOFF_REASON caddy_hash_unavailable\n')
            self.assertNotIn(secret, result.stderr)
            self.assertNotIn('/private/', result.stderr)

            for reason in ('bundle_extract_failed', 'operation_invalid',
                           'handoff_validation_failed', 'caddy_hash_unavailable'):
                with self.subTest(reason=reason):
                    log.write_text(f'M03_HANDOFF_REASON {reason}\n'
                                   f'private stderr /private/ {secret}\n')
                    result = subprocess.run(
                        ['bash', '-c', 'source "$1"; m03_caddy_emit_handoff_reason "$2"',
                         'bash', str(CLASSIFIER), str(log)],
                        capture_output=True, text=True, check=True)
                    self.assertEqual(result.stderr, f'M03_HANDOFF_REASON {reason}\n')

            log.unlink()
            missing = subprocess.run(
                ['bash', '-c', 'source "$1"; m03_caddy_emit_handoff_reason "$2"',
                 'bash', str(CLASSIFIER), str(log)],
                capture_output=True, text=True, check=True)
            self.assertEqual((missing.stdout, missing.stderr), ('', ''))

    def test_archive_type_readability_and_hash_errors_remain_fixed_classes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'private-caddy-archive.tar.gz'
            path.mkdir()
            expected = hashlib.sha256(b'archive').hexdigest()
            self.assertEqual(archive_state(path, expected), 'not_regular')
            path.rmdir()
            target = root / 'private-target'
            target.write_bytes(b'archive')
            path.symlink_to(target)
            self.assertEqual(archive_state(path, expected), 'not_regular')
            path.unlink()
            path.write_bytes(b'archive')
            self.assertEqual(archive_state(path, 'invalid'), 'expected_hash_invalid')
            path.unlink()
            self.assertEqual(archive_state(path, 'invalid'), 'missing')
            path.mkdir()
            self.assertEqual(archive_state(path, 'invalid'), 'not_regular')
            path.rmdir()
            path.write_bytes(b'archive')
            if os.geteuid() != 0:
                path.chmod(0)
                try:
                    self.assertEqual(archive_state(path, expected), 'unreadable')
                finally:
                    path.chmod(0o600)
            fake = root / 'sha256sum'
            fake.write_text('#!/bin/sh\necho private-error >&2\nexit 1\n')
            fake.chmod(0o700)
            environment = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'])
            self.assertEqual(archive_state(path, expected, environment), 'hash_unavailable')

    def test_only_allowlisted_lifecycle_markers_leave_private_log(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private-caddy.log'
            log.write_text('M03_CADDY_ARCHIVE after_stop hash_match\n'
                           'M03_CADDY_ARCHIVE after_failed_extract missing\n'
                           'M03_CADDY_ARCHIVE after_remove missing /private/path\n'
                           'tar: /private/path: Cannot open\n')
            result = subprocess.run(
                ['bash', '-c', 'source "$1"; m03_caddy_emit_archive_marks "$2"',
                 'bash', str(CLASSIFIER), str(log)],
                capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr,
                             'M03_CADDY_ARCHIVE after_stop hash_match\n'
                             'M03_CADDY_ARCHIVE after_failed_extract missing\n')

            log.unlink()
            missing = subprocess.run(
                ['bash', '-c', 'source "$1"; m03_caddy_emit_archive_marks "$2"',
                 'bash', str(CLASSIFIER), str(log)],
                capture_output=True, text=True, check=True)
            self.assertEqual((missing.stdout, missing.stderr), ('', ''))


if __name__ == '__main__':
    unittest.main()
