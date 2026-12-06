"""Host-PHP restore keeps legitimate empty storage files within its path fence."""

import io
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest


RESTORE = runpy.run_path(str(Path(__file__).parent / 'host-php/restore-data.py'))['restore']


def archive(path: Path, files: dict[str, bytes]) -> None:
    with tarfile.open(path, 'w:gz') as output:
        for name, body in files.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(body)
            output.addfile(entry, io.BytesIO(body))


class HostRestoreDataTest(unittest.TestCase):
    def test_s3_metadata_and_payload_survive_exactly(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, dest = root / 's3.tar.gz', root / 'restored'
            dest.mkdir()
            archive(source, {'metadata/empty': b'', 'objects/payload': b'attachment bytes'})

            self.assertEqual(RESTORE('s3', source, dest), 2)
            self.assertEqual((dest / 'metadata/empty').read_bytes(), b'')
            self.assertEqual((dest / 'objects/payload').read_bytes(), b'attachment bytes')

    def test_caddy_metadata_and_certificate_survive_exactly(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, dest = root / 'caddy.tar.gz', root / 'restored'
            dest.mkdir()
            archive(source, {'.local/share/caddy/empty': b'',
                             '.local/share/caddy/pki/root.crt': b'certificate bytes'})

            self.assertEqual(RESTORE('caddy', source, dest), 2)
            self.assertEqual((dest / '.local/share/caddy/empty').read_bytes(), b'')
            self.assertEqual((dest / '.local/share/caddy/pki/root.crt').read_bytes(), b'certificate bytes')

    def test_zero_only_payload_and_escape_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, dest = root / 'empty.tar.gz', root / 'restored'
            dest.mkdir()
            archive(source, {'metadata/empty': b''})
            with self.assertRaisesRegex(ValueError, 'payload_empty'):
                RESTORE('s3', source, dest)

            source = root / 'escape.tar.gz'
            archive(source, {'../outside': b'unsafe'})
            with self.assertRaisesRegex(ValueError, 'payload_path_invalid'):
                RESTORE('s3', source, dest)
            self.assertFalse((root / 'outside').exists())


if __name__ == '__main__':
    unittest.main()
