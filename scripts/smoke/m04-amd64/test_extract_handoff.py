#!/usr/bin/env python3
"""Regression checks for the private M04 Docker handoff extractor."""

import hashlib
import importlib.util
from pathlib import Path
import tarfile
import tempfile
import unittest


MODULE = Path(__file__).with_name('extract-handoff.py')
spec = importlib.util.spec_from_file_location('m04_extract_handoff', MODULE)
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)


class ExtractHandoffTests(unittest.TestCase):
    def test_tar_root_is_accepted_without_becoming_a_member(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            source.mkdir()
            for index in range(17):
                (source / f'file{index:02d}').write_bytes(b'bounded receipt')
            bundle = root / 'handoff.tar.gz'
            with tarfile.open(bundle, 'w:gz') as archive:
                archive.add(source, arcname='.')
            with tarfile.open(bundle, 'r:gz') as archive:
                self.assertIn('.', [member.name for member in archive.getmembers()])
            checksum = root / 'handoff.sha256'
            checksum.write_text(hashlib.sha256(bundle.read_bytes()).hexdigest() + '\n')
            output = root / 'output'
            output.mkdir()
            self.assertEqual(17, extractor.extract(bundle, checksum, output))
            self.assertEqual({f'file{index:02d}' for index in range(17)},
                             {path.name for path in output.iterdir()})

    def test_nonflat_member_is_refused_before_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            source.mkdir()
            for index in range(16):
                (source / f'file{index:02d}').write_bytes(b'bounded receipt')
            (source / 'nested').mkdir()
            (source / 'nested' / 'last').write_bytes(b'not flat')
            bundle = root / 'handoff.tar.gz'
            with tarfile.open(bundle, 'w:gz') as archive:
                archive.add(source, arcname='.')
            checksum = root / 'handoff.sha256'
            checksum.write_text(hashlib.sha256(bundle.read_bytes()).hexdigest() + '\n')
            output = root / 'output'
            output.mkdir()
            with self.assertRaisesRegex(ValueError, 'handoff_member_invalid'):
                extractor.extract(bundle, checksum, output)
            self.assertEqual([], list(output.iterdir()))


if __name__ == '__main__':
    unittest.main()
