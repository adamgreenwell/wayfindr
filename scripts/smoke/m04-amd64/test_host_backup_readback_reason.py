"""The host-PHP job may print only one fixed reason from its private log."""

from pathlib import Path
import subprocess
import tempfile
import unittest


EMITTER = Path(__file__).with_name('host-php') / 'emit-backup-readback-reason.sh'
POSTBOOT_READBACK = Path(__file__).with_name('host-php') / 'postboot-backup-readback.sh'


class BackupReadbackReasonTests(unittest.TestCase):
    def emit(self, lines):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'private.log'
            if isinstance(lines, bytes):
                path.write_bytes(lines)
            elif lines is not None:
                path.write_text(lines)
            result = subprocess.run(['bash', str(EMITTER), str(path)],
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

    def test_multiple_allowed_lines_are_not_forwarded(self):
        self.assertEqual(self.emit('M04_BACKUP_READBACK_REASON object_missing\n'
                                   'M04_BACKUP_READBACK_REASON bytes_mismatch\n'),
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
                             'M04_BACKUP_READBACK_REASON unknown\n'
                             'M04 host cold boot failed: offsite_archive_readback (exit 1).\n')
            self.assertEqual(private_log.read_bytes(), b'')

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
