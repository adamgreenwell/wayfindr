"""The captured M10 assessment one-off is the only removable container."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'm10_cleanup_restarts', Path(__file__).with_name('run-restarts.py'))
restarts = importlib.util.module_from_spec(spec)
with patch.object(Path, 'read_text', return_value='10.0.2.15'):
    spec.loader.exec_module(restarts)

OPERATION = '12345678-1234-4234-8234-123456789abc'
ONEOFF = 'a' * 64
SOURCE = 'sha256:' + 'b' * 64
TARGET = 'sha256:' + 'c' * 64
ROLES = {role: str(index + 1) * 64 for index, role in enumerate(restarts.SOURCE_PROCESSES)}
EXPECTED = {'name': 'wayfindr-updater-apply-assess-' + OPERATION,
            'id': ONEOFF, 'image_id': TARGET, 'running': False,
            'exit_code': 0, 'restart_count': 0}


def fixture(proof):
    values = {
        'm10-preparation.json': {'schema': 1, 'phase_terminal': 'blocked'},
        'm10-pre-migration.json': {
            'schema': 1, 'operation_id': OPERATION, 'oneoff': EXPECTED,
            'phase_terminal': 'failed_safe',
            'checkpoint_terminal': 'previous_serving_verified',
            'oneoff_identity_preserved': True, 'archive_preserved': True,
            'source_data_verified': True, 'source_support_verified': True},
        'source-image.json': {'local_image_id': SOURCE},
        'target-image.json': {'local_image_id': TARGET},
    }
    for name, value in values.items():
        (proof / name).write_text(json.dumps(value) + '\n')


class OneoffCleanupTest(unittest.TestCase):
    def test_removes_only_captured_exited_oneoff_then_preserves_five_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            fixture(proof)
            events = []
            observations = iter((EXPECTED, EXPECTED, None))
            status = {'operation': {'phase': 'failed_safe',
                                    'checkpoint': 'previous_serving_verified',
                                    'revision': 5}, 'active_operation': None}

            def oneoff(name, operation):
                self.assertEqual((name, operation), ('apply-assess', OPERATION))
                events.append('oneoff')
                return next(observations)

            def roles(image, oneoff_id, _call):
                self.assertEqual(image, SOURCE)
                self.assertEqual(oneoff_id, ONEOFF if events.count('oneoff') == 1 else None)
                events.append('roles')
                return ROLES

            def command(args, *, timeout):
                self.assertEqual(timeout, 20)
                events.append(tuple(args))
                if args[:3] == ['docker', 'inspect', '--format']:
                    self.assertEqual(args[-1], ONEOFF)
                    return SimpleNamespace(stdout='exited\n')
                self.assertEqual(args, ['docker', 'rm', ONEOFF])
                return SimpleNamespace(stdout=ONEOFF + '\n')

            receipt = restarts.cleanup_early_oneoff(
                proof, command, roles, oneoff, lambda _operation: status,
                lambda: events.append('source_verified'))
            self.assertEqual(receipt['oneoff_id'], ONEOFF)
            self.assertEqual(receipt['source_role_ids'], ROLES)
            self.assertTrue(receipt['five_source_roles_preserved'])
            self.assertEqual(events.count(('docker', 'rm', ONEOFF)), 1)
            self.assertLess(events.index(('docker', 'inspect', '--format',
                                          '{{.State.Status}}', ONEOFF)),
                            events.index(('docker', 'rm', ONEOFF)))
            output = proof / 'm10-oneoff-cleanup.json'
            self.assertEqual(json.loads(output.read_text()), receipt)
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)

    def test_wrong_oneoff_refuses_removal_and_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            fixture(proof)
            calls = []
            state = {'operation': {'phase': 'failed_safe',
                                   'checkpoint': 'previous_serving_verified',
                                   'revision': 5}, 'active_operation': None}
            with self.assertRaisesRegex(RuntimeError, 'oneoff_unverified'):
                restarts.cleanup_early_oneoff(
                    proof, lambda args, **_kwargs: calls.append(args),
                    lambda *_args: self.fail('roles must not be checked'),
                    lambda *_args: {**EXPECTED, 'id': 'd' * 64},
                    lambda _operation: state, lambda: None)
            self.assertEqual(calls, [])
            self.assertFalse((proof / 'm10-oneoff-cleanup.json').exists())

    def test_role_probe_rejects_extra_oneoff_and_wrong_source_process(self):
        records = {}
        for index, (role, process) in enumerate(restarts.SOURCE_PROCESSES.items()):
            records[ROLES[role]] = {
                'Id': ROLES[role], 'Image': SOURCE,
                'Config': {'Labels': {'com.docker.compose.project': 'wayfindr-self-hosting',
                                      'com.docker.compose.service': role,
                                      'com.docker.compose.oneoff': 'False'}},
                'State': {'Running': True, 'Status': 'running', 'Pid': index + 20,
                          'Paused': False, 'Restarting': False, 'Dead': False,
                          'OOMKilled': False, 'Error': ''}}
        records[ONEOFF] = {
            'Id': ONEOFF, 'Image': TARGET,
            'Config': {'Labels': {'com.docker.compose.project': 'wayfindr-self-hosting',
                                  'com.docker.compose.service': 'web',
                                  'com.docker.compose.oneoff': 'True'}},
            'State': {'Running': False, 'Status': 'exited', 'Pid': 0,
                      'Paused': False, 'Restarting': False, 'Dead': False,
                      'OOMKilled': False, 'Error': ''}}

        def command(args, *, timeout):
            self.assertEqual(timeout, 20)
            if args[:2] == ['docker', 'compose']:
                role = args[-1]
                ids = [ROLES[role]] + ([ONEOFF] if role == 'web' else [])
                return SimpleNamespace(stdout='\n'.join(ids) + '\n')
            return SimpleNamespace(stdout=json.dumps(records[args[-1]]))

        processes = {index + 20: name for index, name in enumerate(restarts.SOURCE_PROCESSES.values())}
        self.assertEqual(restarts.source_role_ids(
            SOURCE, ONEOFF, command, processes.__getitem__), ROLES)
        with self.assertRaisesRegex(RuntimeError, 'other_oneoff_present'):
            restarts.source_role_ids(SOURCE, None, command, processes.__getitem__)
        processes[20] = 'wrong-process'
        with self.assertRaisesRegex(RuntimeError, 'source_roles_unverified'):
            restarts.source_role_ids(SOURCE, ONEOFF, command, processes.__getitem__)


if __name__ == '__main__':
    unittest.main()
