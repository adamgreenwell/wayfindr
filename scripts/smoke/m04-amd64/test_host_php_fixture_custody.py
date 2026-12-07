"""Public host-PHP fixture scripts remain usable after the restore VM's cold boot."""

import importlib.util
import json
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).parent / 'host-php'
M01_SCRIPTS = ('m01-fixture.php', 'm01-verify.php', 'm01-snapshot.php',
               'm01-erase.php', 'm01-seed-restore-s3.php')
HOST_SCRIPTS = ('ensure-s3.php', 'verify-backup.php', 'verify-backup-lib.php')


class HostPhpFixtureCustodyTest(unittest.TestCase):
    def test_staged_public_scripts_survive_tmp_clear_and_feed_cold_boot_observer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, harness = root / 'source', root / 'private-harness'
            fixture, scratch = root / 'persistent' / 'fixture', root / 'tmp'
            source.mkdir()
            harness.mkdir(mode=0o700)
            scratch.mkdir()
            for name in M01_SCRIPTS:
                (source / name).write_text('<?php echo "/app/apps/server";\n')
            for name in HOST_SCRIPTS:
                (harness / name).write_text('<?php echo "public helper";\n')
            (harness / 'private-key.txt').write_text('never publish this\n')

            staged = subprocess.run(
                ['bash', '-c', 'source "$1"; HOST_HARNESS="$2"; '
                 'host_fixture_scripts "$3" "$4"; printf "%s" "$HOST_FIXTURE"',
                 'bash', str(HERE / 'common.sh'), str(harness), str(source), str(fixture)],
                check=True, capture_output=True, text=True)
            self.assertEqual(staged.stdout, '/usr/local/share/wayfindr-m04-fixture')
            self.assertNotIn('/tmp/', staged.stdout)
            self.assertEqual(fixture.stat().st_mode & 0o777, 0o755)
            self.assertEqual(set(path.name for path in fixture.iterdir()),
                             set(M01_SCRIPTS) | set(HOST_SCRIPTS))
            self.assertTrue(all(path.stat().st_mode & 0o777 == 0o644
                                for path in fixture.iterdir()))
            self.assertIn('/opt/wayfindr/apps/server',
                          (fixture / 'm01-verify.php').read_text())
            self.assertFalse((fixture / 'private-key.txt').exists())

            # A cold boot may clear /tmp. The staged public fixture is elsewhere.
            shutil.rmtree(scratch)
            self.assertTrue((fixture / 'm01-verify.php').is_file())
            spec = importlib.util.spec_from_file_location('m04_host_observe',
                                                          HERE / 'observe.py')
            observer = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(observer)
            self.assertEqual(observer.FIXTURE, Path(staged.stdout))

            def observe_call(*args):
                self.assertEqual(args[:5], ('runuser', '-u', 'www-data', '--', 'php8.4'))
                self.assertEqual(args[5:], (str(fixture / 'm01-verify.php'), 'restored'))
                self.assertTrue(Path(args[5]).stat().st_mode & stat.S_IROTH)
                return json.dumps({'stage': 'restored'}).encode()

            with patch.object(observer, 'FIXTURE', fixture), \
                 patch.object(observer, 'call', observe_call):
                self.assertEqual(observer.fixture('m01-verify.php', 'restored'),
                                 {'stage': 'restored'})


if __name__ == '__main__':
    unittest.main()
