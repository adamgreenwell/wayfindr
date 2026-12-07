"""M06's original backup command and disposable disk preflight stay bounded."""

import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
M06 = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location('m06_backup_reason',
                                              M06 / 'classify-backup-command.py')
classifier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(classifier)


class BackupCommandPreflightTests(unittest.TestCase):
    def test_original_command_failure_categories_are_fixed(self):
        examples = {
            '  Offsite upload to [backups] FAILED: private credentials': 'offsite_upload',
            'Backup failed: managed_update_busy': 'managed_update_busy',
            'pg_dump failed: private database': 'database_dump',
            'Backup destination is not writable: /private/path': 'destination',
            'Archiving failed: private path': 'archive',
            'Could not read attachment binary': 'attachment',
            'Backup archive written: /private/path': 'post_archive',
            'Writing Wayfindr backup to /private/path': 'backup_body_unclassified',
            'Backup failed: private exception': 'backup_preflight',
            'unrecognized private error': 'command_failure',
        }
        self.assertEqual(set(examples.values()), classifier.REASONS)
        for private, expected in examples.items():
            with self.subTest(expected=expected):
                self.assertEqual(classifier.classify(private), expected)
        self.assertEqual(classifier.classify('Backup archive written: private\n'
                                             '  Offsite upload to [backups] FAILED: private'),
                         'offsite_upload')

    def test_cli_projects_only_the_fixed_reason_from_a_private_log(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private.log'
            log.write_text('secret=private\npg_dump failed: secret=private\n')
            result = subprocess.run((sys.executable, str(M06 / 'classify-backup-command.py'),
                                     str(log)), capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'M06_BACKUP_REASON database_dump\n')
        self.assertNotIn('secret', result.stdout + result.stderr)

    def test_public_reason_filter_matches_exact_classifier_enum(self):
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        pattern = re.search(r"\^M06_BACKUP_REASON \(([^)]+)\)\$", runner)
        self.assertIsNotNone(pattern)
        self.assertEqual(set(pattern.group(1).split('|')), classifier.REASONS)
        command = (M06 / 'ordinary-backup.sh').read_text()
        self.assertEqual(command.count('php artisan wayfindr:backup'), 1)
        self.assertIn('"--path=/tmp/m06-backup-$stage"', command)
        self.assertIn('exit "$code"', command)
        self.assertLess(command.index('diagnostic_stage=backup_command'),
                        command.index('docker exec -w /app/apps/server'))

    def test_dedicated_guest_stages_the_tested_stream_probe_before_setup(self):
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        self.assertIn('scripts/smoke/m03-amd64/probe-backup-s3-lib.php evidence@127.0.0.1:m06-amd64/probe-backup-s3-lib.php', runner)
        self.assertLess(runner.index('probe-backup-s3-lib.php evidence@127.0.0.1:m06-amd64'),
                        runner.index("sudo cp -a /home/evidence/m06-amd64/. /root/m06-amd64/"))
        setup = (M06 / 'configure-backup-s3.sh').read_text()
        self.assertLess(setup.index('doesBucketExistV2'),
                        setup.index('backup-disk-preflight.php'))
        self.assertIn('chmod 0644 /tmp/backup-disk-preflight.php /tmp/probe-backup-s3-lib.php', setup)
        self.assertIn('php /tmp/backup-disk-preflight.php "$gateway"', setup)
        self.assertIn("test \"$probe\" = 'M06_BACKUP_S3_PREFLIGHT config=match prefix=match write=true exists=present read=match cleanup=removed'", setup)
        wrapper = (M06 / 'backup-disk-preflight.php').read_text()
        for required in ("config('wayfindr.backup.disk') === 'backups'",
                         "config('filesystems.disks.backups.bucket') === 'wayfindr-m06-backup'",
                         "config('filesystems.disks.backups.root') === 'backups'",
                         "config('filesystems.disks.backups.endpoint') === ('http://'.$gateway.':8334')",
                         "config('filesystems.disks.backups.use_path_style_endpoint') === true",
                         "'wayfindr-backups/'.substr(hash('sha256', (string) config('app.key')), 0, 16)",
                         'm03ProbeBackupDisk', '$prefix, null,'):
            self.assertIn(required, wrapper)
        library = (ROOT / 'scripts/smoke/m03-amd64/probe-backup-s3-lib.php').read_text()
        for required in ('$disk->writeStream(', '$disk->exists(', '$disk->get(', '$disk->delete(',
                         '$bytes = random_bytes(4096)'):
            self.assertIn(required, library)


if __name__ == '__main__':
    unittest.main()
