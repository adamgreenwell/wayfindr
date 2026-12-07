"""Keep ordinary-backup failure codes bounded and their exits unchanged."""

from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[3]
BACKUP = ROOT / 'scripts/smoke/m06-amd64/ordinary-backup.sh'
SOURCE = ROOT / 'scripts/smoke/m01-amd64/run-source.sh'
PROTECTIVE = ROOT / 'scripts/smoke/m06-amd64/verify-protective-offsite.sh'
STAGES = (
    'inputs', 'backup_command', 'completion_marker', 'remote_key',
    'archive_copy', 'archive_digest', 'offsite_probe', 'offsite_match',
    'archive_manifest',
)


class OrdinaryBackupStageTests(unittest.TestCase):
    def test_failure_emits_only_fixed_stage_and_preserves_exit(self):
        prelude = BACKUP.read_text().split('stage=${1:-}', 1)[0]
        result = subprocess.run(
            ['bash', '-c', prelude + "diagnostic_stage=archive_copy\nbash -c 'exit 17'\n"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 17)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, 'M06_ORDINARY_BACKUP_STAGE archive_copy\n')

    def test_stage_order_matches_public_allowlist(self):
        source = BACKUP.read_text()
        assigned = tuple(re.findall(r'(?m)^diagnostic_stage=([a-z_]+)$', source))
        self.assertEqual(assigned, STAGES)
        self.assertLess(source.index('diagnostic_stage=backup_command'),
                        source.index('php artisan wayfindr:backup'))
        self.assertLess(source.index('diagnostic_stage=offsite_match'),
                        source.index("jq -e '.offsite_exists==true"))
        self.assertLess(source.index('diagnostic_stage=archive_manifest'),
                        source.index('with tarfile.open(archive'))

        projection = SOURCE.read_text()
        self.assertIn('"$name" == m06_ordinary_backup_before || '
                      '"$name" == m06_ordinary_backup_after_fault', projection)
        match = re.search(r"grep -aE '(\^M06_ORDINARY_BACKUP_STAGE \([^']+\)\$)'", projection)
        self.assertIsNotNone(match)
        self.assertEqual(tuple(match.group(1).split('(', 1)[1].split(')', 1)[0].split('|')),
                         STAGES)

    def test_public_projection_rejects_private_detail(self):
        projection = SOURCE.read_text()
        pattern = re.search(r"grep -aE '(\^M06_ORDINARY_BACKUP_STAGE \([^']+\)\$)'",
                            projection).group(1)
        private = 'archive path /tmp/private and offsite key secret'
        lines = ('M06_ORDINARY_BACKUP_STAGE archive_copy\n'
                 f'M06_ORDINARY_BACKUP_STAGE archive_copy {private}\n'
                 f'{private}\n'
                 'M06_ORDINARY_BACKUP_STAGE unknown\n')
        result = subprocess.run(['grep', '-aE', pattern], input=lines,
                                text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'M06_ORDINARY_BACKUP_STAGE archive_copy\n')

    def test_copied_verifiers_are_readable_before_non_root_php_runs(self):
        verifiers = (
            (BACKUP, 'verify-offsite.php', 'verify-offsite-backup.php'),
            (PROTECTIVE, 'verify-protective-offsite.php', 'verify-protective-offsite.php'),
        )
        for script, container_file, guest_file in verifiers:
            with self.subTest(script=script.name):
                source = script.read_text()
                copied = source.index(f'docker cp /root/m06-amd64/{guest_file}')
                chmod = source.index(f' chmod 0644 /tmp/m06-{container_file}', copied)
                php = source.index('docker exec -w /app/apps/server ', chmod)
                read = source.index(f'/tmp/m06-{container_file}', php)
                self.assertIn('docker exec -u 0:0 ', source[copied:chmod])
                self.assertIn(' php ', source[php:read])


if __name__ == '__main__':
    unittest.main()
