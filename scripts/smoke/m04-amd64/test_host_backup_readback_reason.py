"""The host-PHP job may print only one fixed reason from its private log."""

from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
import unittest


EMITTER = Path(__file__).with_name('host-php') / 'emit-backup-readback-reason.sh'
POSTBOOT_READBACK = Path(__file__).with_name('host-php') / 'postboot-backup-readback.sh'


class BackupReadbackReasonTests(unittest.TestCase):
    def emit(self, lines, fallback=None):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'private.log'
            if isinstance(lines, bytes):
                path.write_bytes(lines)
            elif lines is not None:
                path.write_text(lines)
            args = ['bash', str(EMITTER), str(path)]
            if fallback is not None:
                args.append(fallback)
            result = subprocess.run(args,
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stderr, '')
            return result.stdout

    def test_one_fixed_reason_without_private_lines(self):
        private = 'private /archive/path access-key-value\n'
        output = self.emit(private + 'M04_BACKUP_READBACK_REASON object_missing\n')
        self.assertEqual(output, 'M04_BACKUP_READBACK_REASON object_missing\n')
        self.assertNotIn(private, output)

    def test_missing_or_unknown_reason_fails_closed(self):
        self.assertEqual(self.emit(None), 'M04_BACKUP_READBACK_REASON unknown\n')
        self.assertEqual(self.emit('private exception only\n'),
                         'M04_BACKUP_READBACK_REASON unknown\n')
        self.assertEqual(self.emit('M04_BACKUP_READBACK_REASON secret-value\n'),
                         'M04_BACKUP_READBACK_REASON unknown\n')
        self.assertEqual(self.emit('', 'private_key_value'),
                         'M04_BACKUP_READBACK_REASON unknown\n')
        self.assertEqual(self.emit('', 'key_unavailable'),
                         'M04_BACKUP_READBACK_REASON key_unavailable\n')
        self.assertEqual(self.emit('M04_BACKUP_READBACK_REASON object_missing\n',
                                   'verifier_output_invalid'),
                         'M04_BACKUP_READBACK_REASON verifier_output_invalid\n')

    def test_multiple_allowed_lines_are_not_forwarded(self):
        self.assertEqual(self.emit('M04_BACKUP_READBACK_REASON object_missing\n'
                                   'M04_BACKUP_READBACK_REASON bytes_mismatch\n',
                                   'verifier_failed_without_marker'),
                         'M04_BACKUP_READBACK_REASON unknown\n')

    def test_binary_log_never_forwards_a_private_path(self):
        output = self.emit(b'private /archive/path access-key-value\x00\n'
                           b'M04_BACKUP_READBACK_REASON object_missing\n')
        self.assertEqual(output, 'M04_BACKUP_READBACK_REASON unknown\n')
        self.assertNotIn('/archive/path', output)

    def test_wrapper_missing_key_clears_prior_marker_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            proof = Path(temporary)
            (proof / 'logs').mkdir()
            (proof / 'handoff').mkdir()
            private_log = proof / 'logs' / 'boot-backup-readback.log'
            private_log.write_text('M04_BACKUP_READBACK_REASON object_missing\n')

            wrapper = '''set -euo pipefail
HOST_PROOF=$1
HOST_HARNESS=$2
stage=runtime_health
source "$HOST_HARNESS/postboot-backup-readback.sh"
trap m04_host_postboot_on_exit EXIT
m04_postboot_backup_readback
'''
            result = subprocess.run(['bash', '-c', wrapper, 'bash', str(proof),
                                     str(POSTBOOT_READBACK.parent)],
                                    capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr,
                             'M04_BACKUP_READBACK_REASON key_unavailable\n'
                             'M04 host cold boot failed: offsite_archive_readback (exit 1).\n')
            self.assertEqual(private_log.read_bytes(), b'')

    def run_postboot(self, mode='success', source_override=None, key=True):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            proof = root / 'proof'
            (proof / 'logs').mkdir(parents=True)
            (proof / 'handoff').mkdir()
            (root / 'bin').mkdir()
            archive = b'synthetic archive bytes'
            digest = hashlib.sha256(archive).hexdigest()
            receipt = {
                'archive_sha256': digest, 'archive_bytes': len(archive),
                'local_remote_bytes_equal': True, 'ordinary_command_exit': 0,
                'archive_version': '1.7.1',
            }
            if source_override is not None:
                receipt.update(source_override)
            (proof / 'handoff/source-backup.json').write_text(json.dumps(receipt) + '\n')
            if key:
                (proof / 'handoff/backup-key.txt').write_text('private/object/key\n')
            (proof / 'handoff/archive.tar.gz').write_bytes(archive)
            app = root / 'app'
            app.mkdir()
            php = root / 'bin/php8.4'
            php.write_text('''#!/usr/bin/env python3
import json, os, sys
mode = os.environ['M04_TEST_MODE']
if (sys.argv[1] != os.environ['M04_TEST_VERIFIER']
        or not os.path.isfile(sys.argv[1])
        or not os.path.isfile(os.path.join(os.path.dirname(sys.argv[1]), 'verify-backup-lib.php'))
        or os.path.realpath(os.getcwd()) != os.path.realpath(os.environ['M04_TEST_APP'])):
    print('unexpected verifier location', file=sys.stderr)
    sys.exit(1)
if mode == 'unmarked_failure':
    print('private /archive/path secret-key-value', file=sys.stderr)
    sys.exit(1)
if mode == 'marked_failure':
    print('private /archive/path secret-key-value', file=sys.stderr)
    print('M04_BACKUP_READBACK_REASON object_missing', file=sys.stderr)
    sys.exit(1)
receipt = {'archive_sha256': os.environ['M04_TEST_HASH'],
           'archive_bytes': int(os.environ['M04_TEST_BYTES']),
           'local_remote_bytes_equal': True}
if mode == 'invalid_output':
    receipt['private_key'] = 'secret-key-value'
print(json.dumps(receipt))
if mode == 'multiple_output':
    print(json.dumps({'private_key': 'secret-key-value'}))
''')
            php.chmod(0o700)
            wrapper = '''set -euo pipefail
HOST_PROOF=$1
HOST_HARNESS=$2
HOST_APP=$3
stage=runtime_health
source "$HOST_HARNESS/postboot-backup-readback.sh"
trap m04_host_postboot_on_exit EXIT
m04_postboot_backup_readback
'''
            environment = os.environ.copy()
            environment.update({
                'PATH': str(root / 'bin') + os.pathsep + environment['PATH'],
                'M04_TEST_MODE': mode,
                'M04_TEST_VERIFIER': str(POSTBOOT_READBACK.parent / 'verify-backup.php'),
                'M04_TEST_APP': str(app),
                'M04_TEST_HASH': '0' * 64 if mode == 'hash_mismatch' else digest,
                'M04_TEST_BYTES': str(len(archive) + (1 if mode == 'size_mismatch' else 0)),
            })
            result = subprocess.run(
                ['bash', '-c', wrapper, 'bash', str(proof), str(POSTBOOT_READBACK.parent), str(app)],
                capture_output=True, text=True, check=False, env=environment,
            )
            self.assertNotIn('private/object/key', result.stderr)
            self.assertNotIn('secret-key-value', result.stderr)
            self.assertNotIn('/archive/path', result.stderr)
            return result

    def test_postboot_success_requires_matching_archive_hash_and_size(self):
        result = self.run_postboot()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')

    def test_postboot_failure_reasons_are_distinct_and_bounded(self):
        cases = (
            ({'key': False}, 'key_unavailable'),
            ({'mode': 'unmarked_failure'}, 'verifier_failed_without_marker'),
            ({'mode': 'marked_failure'}, 'object_missing'),
            ({'source_override': {'archive_sha256': 'invalid'}}, 'source_receipt_invalid'),
            ({'mode': 'invalid_output'}, 'verifier_output_invalid'),
            ({'mode': 'multiple_output'}, 'verifier_output_invalid'),
            ({'mode': 'hash_mismatch'}, 'final_bytes_mismatch'),
            ({'mode': 'size_mismatch'}, 'final_bytes_mismatch'),
        )
        for options, reason in cases:
            with self.subTest(reason=reason, options=options):
                result = self.run_postboot(**options)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')
                self.assertEqual(result.stderr,
                                 f'M04_BACKUP_READBACK_REASON {reason}\n'
                                 'M04 host cold boot failed: offsite_archive_readback (exit 1).\n')

    def test_wrapper_rejects_unexpected_emitter_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            harness = Path(temporary)
            (harness / 'emit-backup-readback-reason.sh').write_text(
                'printf "Binary file /private/archive/path matches\\n"\n')
            wrapper = '''set -euo pipefail
HOST_HARNESS=$1
HOST_PROOF=$2
stage=offsite_archive_readback
source "$3"
trap m04_host_postboot_on_exit EXIT
false
'''
            result = subprocess.run(['bash', '-c', wrapper, 'bash', str(harness),
                                     str(harness), str(POSTBOOT_READBACK)],
                                    capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr,
                             'M04_BACKUP_READBACK_REASON unknown\n'
                             'M04 host cold boot failed: offsite_archive_readback (exit 1).\n')


if __name__ == '__main__':
    unittest.main()
