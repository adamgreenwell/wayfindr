"""Exercise the restore guest's real private handoff extraction path."""

import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).parent
RESTORE = ROOT / 'run-restore.sh'
CLASSIFIER = ROOT / 'classify-caddy-extract.sh'
OPERATION = '12345678-1234-1234-1234-123456789abc'


def shell_function(name):
    match = re.search(rf'(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}$',
                      RESTORE.read_text())
    assert match is not None
    return match.group()


RUN_STEP = shell_function('run_step')
CHECK_BUNDLE = shell_function('check_bundle')
HARNESS = '\n'.join((
    'set -euo pipefail',
    'proof=$1',
    'bundle=$2',
    'expected_operation=$3',
    'source "$4"',
    'install -d -m 0700 "$proof" "$proof/logs" "$proof/handoff"',
    'python3() {',
    '  if [[ ${1-} == /root/m03-amd64/check-handoff.py ]]; then',
    '    [[ $# == 3 && $2 == "$proof/handoff" && $3 == "$expected_operation" ]]',
    '    return',
    '  fi',
    '  command python3 "$@"',
    '}',
    RUN_STEP,
    CHECK_BUNDLE,
    'run_step handoff_check check_bundle',
))


def fixture_files():
    module = ast.parse((ROOT / 'check-handoff.py').read_text())
    assignment = next(node for node in module.body
                      if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == 'expected_files'
                              for target in node.targets))
    names = ast.literal_eval(assignment.value) | {'handoff-files.json'}
    assert len(names) == 24
    caddy = b'private Caddy archive fixture'
    files = {name: b'fixture' for name in names}
    files['source-caddy-private-before.tar.gz'] = caddy
    files['identity-refusal-receipt.json'] = json.dumps(
        {'operation_id': OPERATION}).encode()
    files['handoff-files.json'] = json.dumps({
        'schema': 1,
        'files': {'source-caddy-private-before.tar.gz': hashlib.sha256(caddy).hexdigest()},
    }).encode()
    return files


def add_file(archive, name, content):
    member = tarfile.TarInfo(name)
    member.size = len(content)
    member.mode = 0o600
    archive.addfile(member, io.BytesIO(content))


def python_bundle(path, files, *, root='directory', duplicate_root=False,
                  extra_directory=False, renamed=None, symlink=None):
    renamed = renamed or {}
    with tarfile.open(path, 'w:gz') as archive:
        if root != 'missing':
            member = tarfile.TarInfo('./')
            member.type = tarfile.DIRTYPE if root == 'directory' else tarfile.REGTYPE
            member.mode = 0o700
            if root == 'file':
                member.size = 1
            archive.addfile(member, io.BytesIO(b'x') if root == 'file' else None)
        if duplicate_root:
            member = tarfile.TarInfo('./')
            member.type = tarfile.DIRTYPE
            archive.addfile(member)
        if extra_directory:
            member = tarfile.TarInfo('./nested/')
            member.type = tarfile.DIRTYPE
            archive.addfile(member)
        for name, content in sorted(files.items()):
            member_name = renamed.get(name, './' + name)
            if name == symlink:
                member = tarfile.TarInfo(member_name)
                member.type = tarfile.SYMTYPE
                member.linkname = '../../outside'
                archive.addfile(member)
            else:
                add_file(archive, member_name, content)


def check_bundle(bundle, proof, *, checksum=None):
    (Path(str(bundle) + '.sha256')).write_text(
        (checksum or hashlib.sha256(bundle.read_bytes()).hexdigest()) + '\n')
    return subprocess.run(['bash', '-c', HARNESS, 'bash', str(proof), str(bundle),
                           OPERATION, str(CLASSIFIER)],
                          capture_output=True, text=True)


class CheckBundleTest(unittest.TestCase):
    def test_system_and_python_tar_roots_reach_validated_handoff(self):
        files = fixture_files()
        for creator in ('system_tar', 'python_tar'):
            with self.subTest(creator=creator), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                bundle = root / 'handoff.tar.gz'
                if creator == 'system_tar':
                    source = root / 'source'
                    source.mkdir()
                    for name, content in files.items():
                        (source / name).write_bytes(content)
                    subprocess.run(['tar', '-C', str(source), '-czf', str(bundle), '--', '.'],
                                   check=True, capture_output=True,
                                   env={**os.environ, 'COPYFILE_DISABLE': '1'})
                else:
                    python_bundle(bundle, files)
                with tarfile.open(bundle, 'r:gz') as archive:
                    self.assertEqual(archive.getmembers()[0].name, '.')
                proof = root / 'proof'
                result = check_bundle(bundle, proof)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, 'M03 restore stage passed: handoff_check\n', ''),
                                 result)
                self.assertEqual((proof / 'operation-id.txt').read_text(), OPERATION + '\n')
                self.assertEqual({path.name for path in (proof / 'handoff').iterdir()},
                                 set(files))
                for name, content in files.items():
                    self.assertEqual((proof / 'handoff' / name).read_bytes(), content)

    def test_full_bundle_hash_and_exclusive_files_remain_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / 'handoff.tar.gz'
            python_bundle(bundle, fixture_files())
            proof = root / 'wrong-hash'
            result = check_bundle(bundle, proof, checksum='0' * 64)
            self.assertEqual(result.returncode, 1)
            self.assertIn('M03_HANDOFF_REASON bundle_extract_failed\n', result.stderr)
            self.assertEqual(list((proof / 'handoff').iterdir()), [])

            proof = root / 'existing-file'
            handoff = proof / 'handoff'
            handoff.mkdir(parents=True)
            (handoff / 'archive.tar.gz').write_bytes(b'keep original')
            result = check_bundle(bundle, proof)
            self.assertEqual(result.returncode, 1)
            self.assertIn('M03_HANDOFF_REASON bundle_extract_failed\n', result.stderr)
            self.assertEqual((handoff / 'archive.tar.gz').read_bytes(), b'keep original')
            self.assertEqual({path.name for path in handoff.iterdir()}, {'archive.tar.gz'})

    def test_unsafe_roots_and_members_fail_before_writing_files(self):
        original = fixture_files()
        cases = (
            ('missing_root', {}, {'root': 'missing'}),
            ('regular_root', {}, {'root': 'file'}),
            ('duplicate_root', {}, {'duplicate_root': True}),
            ('extra_directory', {}, {'extra_directory': True}),
            ('traversal', {}, {'renamed': {'source-image.json': './../outside'}}),
            ('parent_segment', {}, {'renamed': {'source-image.json': './..'}}),
            ('self_segment', {}, {'renamed': {'source-image.json': './.'}}),
            ('duplicate_file', {}, {'renamed': {'source-image.json': './target-image.json'}}),
            ('symlink', {}, {'symlink': 'source-image.json'}),
            ('extra_file', {'unexpected.json': b'extra'}, {}),
        )
        for name, added, options in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                bundle = root / 'handoff.tar.gz'
                python_bundle(bundle, original | added, **options)
                proof = root / 'proof'
                result = check_bundle(bundle, proof)
                self.assertEqual(result.returncode, 1, result)
                self.assertEqual(result.stdout, '')
                self.assertEqual(result.stderr,
                                 'M03_HANDOFF_REASON bundle_extract_failed\n'
                                 'M03 restore stage failed: handoff_check (exit 1).\n')
                self.assertEqual(list((proof / 'handoff').iterdir()), [])
                self.assertFalse((root / 'outside').exists())


if __name__ == '__main__':
    unittest.main()
