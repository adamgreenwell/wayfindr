"""The M08 timeout cleanup is limited to one verified, stopped one-off."""

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    'm08_cleanup', Path(__file__).with_name('cleanup-retained-backup.py'))
cleanup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)

OPERATION = '11111111-1111-4111-8111-111111111111'
IMAGE = 'sha256:' + '9' * 64
ROLES = {'web': 'a' * 64, 'queue': 'b' * 64, 'backup-queue': 'c' * 64,
         'scheduler': 'd' * 64, 'reverb': 'e' * 64}
BACKUP = 'f' * 64
NAME = 'wayfindr-updater-backup-' + OPERATION


def record(identifier, role, oneoff, running):
    return {'id': identifier, 'name': '/' + (NAME if oneoff else
            'wayfindr-self-hosting-' + role + '-1'), 'image': IMAGE,
            'running': running, 'status': 'running' if running else 'exited',
            'exit_code': 79 if oneoff else 0, 'paused': False,
            'restarting': False, 'dead': False, 'oom_killed': False,
            'error': '', 'project': 'wayfindr-self-hosting', 'service': role,
            'oneoff': 'True' if oneoff else 'False'}


class TimeoutCleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.proof = Path(temp.name)
        (self.proof / 'source-image.json').write_text(
            json.dumps({'local_image_id': IMAGE}))
        (self.proof / 'm08-source-roles-before.json').write_text(json.dumps({
            'source_local_image_id': IMAGE, 'roles': ROLES}))
        (self.proof / 'm08-timeout-recovered.json').write_text(json.dumps({
            'operation_id': OPERATION, 'phase': 'failed_safe',
            'checkpoint': 'previous_serving_verified', 'error': 'writer_unverified',
            'same_five_source_roles_verified': True}))
        self.status = {'active_operation': None, 'operation': {
            'operation_id': OPERATION, 'phase': 'failed_safe',
            'checkpoint': 'previous_serving_verified', 'error': 'writer_unverified',
            'mutation_started': False}}
        self.records = {identifier: record(identifier, role, False, True)
                        for role, identifier in ROLES.items()}
        self.records[NAME] = record(BACKUP, 'web', True, False)
        self.removed = False
        self.calls = []
        self.extra_web = None

    def call(self, *args):
        self.calls.append(args)
        if args[0] == '/usr/local/bin/wayfindr-updater':
            return json.dumps(self.status)
        if args[:3] == ('docker', 'inspect', '--format'):
            return json.dumps(self.records[args[-1]])
        if args[:2] == ('docker', 'compose'):
            role = args[-1]
            identifiers = [ROLES[role]]
            if role == 'web' and not self.removed:
                identifiers.append(BACKUP)
                if self.extra_web is not None:
                    identifiers.append(self.extra_web)
            return '\n'.join(identifiers)
        if args[:2] == ('docker', 'rm'):
            self.assertEqual(args, ('docker', 'rm', BACKUP))
            self.removed = True
            return BACKUP
        self.fail('Unexpected command: ' + repr(args))

    def test_removes_only_the_verified_stopped_backup_oneoff(self):
        value = cleanup.cleanup(OPERATION, self.proof, self.call)
        self.assertTrue(self.removed)
        self.assertEqual([args for args in self.calls if args[:2] == ('docker', 'rm')],
                         [('docker', 'rm', BACKUP)])
        self.assertEqual(value['operation_id'], OPERATION)
        self.assertTrue(value['one_stopped_oneoff_removed'])
        public = (self.proof / 'm08-timeout-oneoff-cleanup.json').read_text()
        self.assertNotIn(BACKUP, public)
        self.assertNotIn(IMAGE, public)
        self.assertEqual(json.loads(public), value)

    def test_invalid_backup_identity_or_recovery_refuses_before_removal(self):
        for field, invalid in (('oneoff', 'False'), ('project', 'other'),
                               ('service', 'queue'), ('image', 'sha256:' + '0' * 64),
                               ('name', '/other'), ('status', 'running'),
                               ('running', True), ('exit_code', 0), ('paused', True)):
            with self.subTest(field=field):
                original = self.records[NAME][field]
                self.records[NAME][field] = invalid
                with self.assertRaises(ValueError):
                    cleanup.cleanup(OPERATION, self.proof, self.call)
                self.assertFalse(self.removed)
                self.assertFalse((self.proof / 'm08-timeout-oneoff-cleanup.json').exists())
                self.records[NAME][field] = original
                self.calls.clear()

        original = copy.deepcopy(self.status)
        self.status['active_operation'] = OPERATION
        with self.assertRaises(ValueError):
            cleanup.cleanup(OPERATION, self.proof, self.call)
        self.assertFalse(self.removed)
        self.status = original
        self.records[ROLES['web']]['image'] = 'sha256:' + '0' * 64
        with self.assertRaises(ValueError):
            cleanup.cleanup(OPERATION, self.proof, self.call)
        self.assertFalse(self.removed)

    def test_unexpected_second_web_container_refuses_before_removal(self):
        self.extra_web = '0' * 64
        with self.assertRaises(ValueError):
            cleanup.cleanup(OPERATION, self.proof, self.call)
        self.assertFalse(self.removed)
        self.assertFalse((self.proof / 'm08-timeout-oneoff-cleanup.json').exists())


if __name__ == '__main__':
    unittest.main()
