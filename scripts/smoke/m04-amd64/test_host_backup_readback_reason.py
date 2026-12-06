"""The host-PHP job may print only one fixed reason from its private log."""

from pathlib import Path
import subprocess
import tempfile
import unittest


EMITTER = Path(__file__).with_name('host-php') / 'emit-backup-readback-reason.sh'


class BackupReadbackReasonTests(unittest.TestCase):
    def emit(self, lines):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'private.log'
            if lines is not None:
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


if __name__ == '__main__':
    unittest.main()
