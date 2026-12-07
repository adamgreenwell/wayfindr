"""The M06 cleanup may remove only the proved, stopped backup one-off."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    'm06_cleanup', Path(__file__).with_name('cleanup-fault-oneoff.py'))
cleanup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)

OPERATION = '11111111-1111-4111-8111-111111111111'
IMAGE = 'sha256:' + '9' * 64
ROLES = {'web': 'a' * 64, 'queue': 'b' * 64, 'backup-queue': 'c' * 64,
         'scheduler': 'd' * 64, 'reverb': 'e' * 64}
BACKUP = 'f' * 64


def record(identifier, role, *, oneoff=False, exit_code=0):
    return {'id': identifier,
            'name': ('/wayfindr-updater-backup-' + OPERATION if oneoff
                     else '/wayfindr-self-hosting-' + role + '-1'),
            'image': IMAGE, 'running': not oneoff,
            'status': 'exited' if oneoff else 'running', 'exit_code': exit_code,
            'paused': False, 'restarting': False, 'dead': False,
            'oom_killed': False, 'error': '', 'project': 'wayfindr-self-hosting',
            'service': role, 'oneoff': 'True' if oneoff else 'False'}


class FakeDocker:
    def __init__(self, kind):
        self.ids = {role: [identifier] for role, identifier in ROLES.items()}
        self.ids['web'].append(BACKUP)
        self.records = {identifier: record(identifier, role)
                        for role, identifier in ROLES.items()}
        self.records[BACKUP] = record(BACKUP, 'web', oneoff=True,
                                      exit_code=0 if kind == 'disk' else 1)
        self.removed = []
        self.on_remove = lambda: None

    def __call__(self, *args):
        if 'compose' in args:
            return '\n'.join(self.ids[args[-1]])
        if 'inspect' in args:
            return json.dumps(self.records[args[-1]])
        if 'rm' in args:
            identifier = args[-1]
            self.removed.append(identifier)
            self.ids['web'].remove(identifier)
            self.on_remove()
            return identifier + '\n'
        raise AssertionError('Unexpected Docker command')


class CleanupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.proof = self.root / 'proof'
        self.proof.mkdir()
        self.protection = self.root / 'protection'
        self.protection.mkdir()
        (self.proof / 'operator-fault').mkdir()
        (self.proof / 'operator-fault/operation-id.txt').write_text(OPERATION + '\n')
        self.write('source-image.json', {'local_image_id': IMAGE})
        for stage in ('before', 'after_fault', 'after'):
            self.write(f'source-roles-{stage}.json',
                       {'stage': stage, 'source_local_image_id': IMAGE,
                        'roles': ROLES})
        (self.proof / 'source-caddy-private-before.tar.gz').write_bytes(b'archive custody')
        self.write('fault-injection.json', {'schema': 1, 'kind': 'disk_failure'})
        self.set_fault('disk')
        self.docker = FakeDocker('disk')

    def write(self, name, value):
        (self.proof / name).write_text(json.dumps(value) + '\n')

    def set_fault(self, kind):
        self.write('fault-refusal.json', {
            'kind': kind + '_failure',
            'operation': {'operation_id': OPERATION, 'phase': 'failed_safe',
                          'checkpoint': 'previous_serving_verified',
                          'error': 'custody_failed' if kind == 'disk' else 'backup_failed',
                          'mutation_started': False},
            'source_role_ids': ROLES, 'source_serving_verified': True})

    def add_ordinary_backup(self):
        for stage in ('before', 'after_fault'):
            data = (stage * 200).encode()
            (self.proof / f'ordinary-backup-{stage}.tar.gz').write_bytes(data)
            self.write(f'ordinary-backup-{stage}.json', {
                'schema': 1, 'kind': 'ordinary_source_backup', 'stage': stage,
                'archive_bytes': len(data),
                'archive_sha256': hashlib.sha256(data).hexdigest(),
                'offsite_exact_bytes_verified': True,
                'managed_protection_archive': False})

    def run_cleanup(self, kind='disk'):
        return cleanup.cleanup(kind, self.proof, self.docker, self.protection)

    def test_exact_disk_oneoff_removed_and_receipt_exposes_no_private_identity(self):
        receipt = self.run_cleanup()
        self.assertEqual(self.docker.removed, [BACKUP])
        self.assertEqual(receipt['fault_operation_id'], OPERATION)
        self.assertTrue(receipt['custody_files_unchanged'])
        stored = (self.proof / cleanup.RECEIPT).read_text()
        self.assertEqual(json.loads(stored), receipt)
        for private in (BACKUP, IMAGE, *ROLES.values()):
            self.assertNotIn(private, stored)

    def test_backup_fault_preserves_both_ordinary_archive_receipts(self):
        self.set_fault('backup')
        self.add_ordinary_backup()
        self.docker = FakeDocker('backup')
        receipts_before = [(self.proof / f'ordinary-backup-{stage}.json').read_bytes()
                           for stage in ('before', 'after_fault')]
        self.run_cleanup('backup')
        self.assertEqual(self.docker.removed, [BACKUP])
        self.assertEqual(receipts_before,
                         [(self.proof / f'ordinary-backup-{stage}.json').read_bytes()
                          for stage in ('before', 'after_fault')])

    def test_wrong_running_extra_or_wrong_exit_oneoff_is_never_removed(self):
        variants = ('wrong_name', 'running', 'extra', 'wrong_exit', 'wrong_image')
        for variant in variants:
            with self.subTest(variant=variant):
                self.docker = FakeDocker('disk')
                if variant == 'wrong_name':
                    self.docker.records[BACKUP]['name'] = '/unrelated'
                elif variant == 'running':
                    self.docker.records[BACKUP]['running'] = True
                    self.docker.records[BACKUP]['status'] = 'running'
                elif variant == 'extra':
                    extra = '0' * 64
                    self.docker.ids['queue'].append(extra)
                    self.docker.records[extra] = record(extra, 'queue', oneoff=True)
                elif variant == 'wrong_exit':
                    self.docker.records[BACKUP]['exit_code'] = 1
                else:
                    self.docker.records[BACKUP]['image'] = 'sha256:' + '8' * 64
                with self.assertRaises(ValueError):
                    self.run_cleanup()
                self.assertEqual(self.docker.removed, [])
                self.assertFalse((self.proof / cleanup.RECEIPT).exists())

    def test_changed_source_or_existing_protective_archive_blocks_removal(self):
        self.docker.records[ROLES['queue']]['running'] = False
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [])
        self.docker = FakeDocker('disk')
        archive = self.protection / OPERATION / 'archive.tar.gz'
        archive.parent.mkdir()
        archive.write_bytes(b'unexpected archive')
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [])

    def test_post_removal_custody_change_fails_without_success_receipt(self):
        def mutate_custody():
            (self.proof / 'fault-refusal.json').write_text('{}\n')
        self.docker.on_remove = mutate_custody
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [BACKUP])
        self.assertFalse((self.proof / cleanup.RECEIPT).exists())

    def test_existing_receipt_or_bad_fault_proof_blocks_removal(self):
        (self.proof / cleanup.RECEIPT).write_text('{}\n')
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [])
        (self.proof / cleanup.RECEIPT).unlink()
        self.set_fault('backup')
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [])

    def test_post_removal_role_change_fails_without_success_receipt(self):
        def mutate_role():
            self.docker.records[ROLES['queue']]['status'] = 'exited'
        self.docker.on_remove = mutate_role
        with self.assertRaises(ValueError):
            self.run_cleanup()
        self.assertEqual(self.docker.removed, [BACKUP])
        self.assertFalse((self.proof / cleanup.RECEIPT).exists())

if __name__ == '__main__':
    unittest.main()
