"""Exercise the public clone with the private caller's restrictive umask."""

from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


HELPER = Path(__file__).with_name('clone-public-source.sh')


class PublicCheckoutPermissionsTest(unittest.TestCase):
    def test_public_source_is_traversable_without_changing_private_umask(self):
        with tempfile.TemporaryDirectory(prefix='m04-public-clone-') as temp:
            root = Path(temp)
            repository = root / 'repository'
            repository.mkdir()
            subprocess.run(['git', 'init', '-q', str(repository)], check=True)
            for name in (
                'apps/server/bootstrap/cache/.keep',
                'apps/server/storage/.keep',
                'docker/self-hosting/.keep',
            ):
                path = repository / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('public fixture\n')
            subprocess.run(['git', '-C', str(repository), 'add', '.'], check=True)
            subprocess.run([
                'git', '-C', str(repository), '-c', 'commit.gpgsign=false',
                '-c', 'user.name=M04 Fixture', '-c', 'user.email=m04@example.test',
                'commit', '-qm', 'Create a public build context.',
            ], check=True)
            subprocess.run(['git', '-C', str(repository), 'tag', 'v1.7.1'], check=True)

            checkout = root / 'checkout'
            private = root / 'private.env'
            subprocess.run([
                'bash', '-c',
                'umask 077; bash "$1" "$2" "$3" "$4"; : > "$5"',
                'm04-clone-test', str(HELPER), str(repository), 'v1.7.1',
                str(checkout), str(private),
            ], check=True)

            for name in (
                'apps/server', 'apps/server/bootstrap',
                'apps/server/bootstrap/cache', 'apps/server/storage',
                'docker/self-hosting',
            ):
                mode = stat.S_IMODE((checkout / name).stat().st_mode)
                self.assertEqual(mode, 0o755, name)
            self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o600)
            status = subprocess.run(
                ['git', '-C', str(checkout), 'status', '--porcelain',
                 '--untracked-files=all'],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(status.stdout, '')


if __name__ == '__main__':
    unittest.main()
