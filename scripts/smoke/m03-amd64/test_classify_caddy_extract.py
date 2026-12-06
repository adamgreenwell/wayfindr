"""Keep resource and probe failures distinct from proven Caddy archive damage."""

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


class CaddyExtractClassifierTest(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
