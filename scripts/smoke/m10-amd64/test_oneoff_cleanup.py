"""Remove only the two captured M10 one-offs after checking archive custody."""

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
BACKUP = 'e' * 64
SOURCE = 'sha256:' + 'b' * 64
TARGET = 'sha256:' + 'c' * 64
ARCHIVE = 'f' * 64
ROLES = {role: str(index + 1) * 64 for index, role in enumerate(restarts.SOURCE_PROCESSES)}
EXPECTED = {'name': 'wayfindr-updater-apply-assess-' + OPERATION,
            'id': ONEOFF, 'image_id': TARGET, 'running': False,
            'exit_code': 0, 'restart_count': 0}
BACKUP_EXPECTED = {'name': 'wayfindr-updater-backup-' + OPERATION,
                   'id': BACKUP, 'image_id': SOURCE, 'running': False,
                   'exit_code': 0, 'restart_count': 0}


def fixture(proof):
    values = {
        'm10-preparation.json': {'schema': 1, 'phase_terminal': 'blocked'},
        'm10-pre-migration.json': {
            'schema': 1, 'operation_id': OPERATION, 'oneoff': EXPECTED,
            'phase_terminal': 'failed_safe',
            'checkpoint_terminal': 'previous_serving_verified',
            'oneoff_identity_preserved': True, 'archive_preserved': True,
            'custody_verified': True, 'protection_hold_owned': True,
            'archive_sha256': ARCHIVE,
            'source_data_verified': True, 'source_support_verified': True},
        'source-image.json': {'local_image_id': SOURCE},
        'target-image.json': {'local_image_id': TARGET},
    }
    for name, value in values.items():
        (proof / name).write_text(json.dumps(value) + '\n')


class OneoffCleanupTest(unittest.TestCase):
    def test_nested_plan_failure_emits_only_fixed_fields_without_retry(self):
        calls = []

        def failed_command(args, **kwargs):
            calls.append((args, kwargs))
            return SimpleNamespace(returncode=1,
                                   stdout='M01_PLAN_STEP submit\n'
                                          'M01_PLAN_HTTP submit/429/metadata_rate_limited\n'
                                          'operation-id=private\n',
                                   stderr='private response body\n')

        markers = []
        with patch.object(restarts, 'command', failed_command), \
             patch.object(restarts, 'EARLY_STAGE', 'pre_migration_plan'), \
             patch.object(restarts, 'NESTED_PLAN_MARKERS', markers):
            with self.assertRaisesRegex(RuntimeError, 'command_failed_python3'):
                restarts.operator('plan', Path('/private/operator'))
        self.assertEqual(len(calls), 1)
        self.assertFalse(calls[0][1]['check'])
        self.assertEqual(markers, ['M10_PLAN_STEP submit',
                                   'M10_PLAN_HTTP submit/429/metadata_rate_limited'])
        self.assertNotIn('private', '\n'.join(markers))

    def test_removes_both_bound_exited_oneoffs_then_preserves_five_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            fixture(proof)
            events = []
            removed = set()
            status = {'operation': {'phase': 'failed_safe',
                                    'checkpoint': 'previous_serving_verified',
                                    'revision': 5}, 'active_operation': None}

            def oneoff(name, operation):
                self.assertEqual(operation, OPERATION)
                events.append(('oneoff', name))
                selected = EXPECTED if name == 'apply-assess' else BACKUP_EXPECTED
                return None if selected['id'] in removed else selected

            def roles(image, expected_oneoffs, _call):
                self.assertEqual(image, SOURCE)
                self.assertEqual(expected_oneoffs,
                                 {cid: digest for cid, digest in
                                  ((ONEOFF, TARGET), (BACKUP, SOURCE)) if cid not in removed})
                events.append('roles')
                return ROLES

            def command(args, *, timeout):
                self.assertEqual(timeout, 20)
                events.append(tuple(args))
                if args[:3] == ['docker', 'inspect', '--format']:
                    self.assertIn(args[-1], {ONEOFF, BACKUP} - removed)
                    return SimpleNamespace(stdout='exited\n')
                self.assertEqual(args[:2], ['docker', 'rm'])
                self.assertIn(args[-1], {ONEOFF, BACKUP} - removed)
                removed.add(args[-1])
                return SimpleNamespace(stdout=args[-1] + '\n')

            def verify_archive(operation, digest):
                self.assertEqual((operation, digest), (OPERATION, ARCHIVE))
                events.append('archive_verified')

            receipt = restarts.cleanup_early_oneoff(
                proof, command, roles, oneoff, lambda _operation: status,
                lambda: events.append('source_verified'), verify_archive)
            self.assertEqual(receipt['oneoff_id'], ONEOFF)
            self.assertEqual(receipt['backup_oneoff_id'], BACKUP)
            self.assertEqual(receipt['backup_oneoff_name'], BACKUP_EXPECTED['name'])
            self.assertEqual(receipt['backup_oneoff_image_id'], SOURCE)
            self.assertIs(receipt['backup_oneoff_running'], False)
            self.assertEqual(receipt['backup_oneoff_exit_code'], 0)
            self.assertEqual(receipt['backup_oneoff_restart_count'], 0)
            self.assertEqual(receipt['archive_sha256'], ARCHIVE)
            self.assertEqual(receipt['source_role_ids'], ROLES)
            self.assertTrue(receipt['five_source_roles_preserved'])
            self.assertTrue(receipt['exact_exited_backup_oneoff_removed'])
            self.assertTrue(receipt['no_unrecognized_source_role_oneoffs'])
            self.assertEqual(events.count('archive_verified'), 3)
            self.assertEqual(events.count('roles'), 3)
            self.assertEqual(events.count(('docker', 'rm', ONEOFF)), 1)
            self.assertEqual(events.count(('docker', 'rm', BACKUP)), 1)
            self.assertLess(events.index(('docker', 'rm', ONEOFF)),
                            events.index(('docker', 'rm', BACKUP)))
            self.assertLess(events.index(('docker', 'inspect', '--format',
                                          '{{.State.Status}}', ONEOFF)),
                            events.index(('docker', 'rm', ONEOFF)))
            self.assertLess(events.index(('docker', 'inspect', '--format',
                                          '{{.State.Status}}', BACKUP)),
                            events.index(('docker', 'rm', BACKUP)))
            self.assertEqual(removed, {ONEOFF, BACKUP})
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

    def test_wrong_backup_or_archive_refuses_before_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            fixture(proof)
            calls = []
            state = {'operation': {'phase': 'failed_safe',
                                   'checkpoint': 'previous_serving_verified'},
                     'active_operation': None}

            def command(args, **_kwargs):
                calls.append(args)
                self.fail('no Docker removal or role probe may happen')

            for invalid_backup in ({**BACKUP_EXPECTED, 'image_id': TARGET},
                                   {**BACKUP_EXPECTED, 'exit_code': False},
                                   {**BACKUP_EXPECTED,
                                    'name': 'wayfindr-updater-backup-' +
                                            'ffffffff-ffff-4fff-8fff-ffffffffffff'}):
                with self.subTest(backup=invalid_backup['name']):
                    def oneoff(name, _operation):
                        return EXPECTED if name == 'apply-assess' else invalid_backup

                    with self.assertRaisesRegex(RuntimeError, 'backup_oneoff_unverified'):
                        restarts.cleanup_early_oneoff(
                            proof, command, lambda *_args: self.fail('roles checked'),
                            oneoff, lambda _operation: state, lambda: None,
                            lambda *_args: self.fail('archive checked'))
            self.assertEqual(calls, [])

            def correct_oneoff(name, _operation):
                return EXPECTED if name == 'apply-assess' else BACKUP_EXPECTED

            def changed_archive(_operation, _digest):
                raise RuntimeError('archive changed')

            with self.assertRaisesRegex(RuntimeError, 'archive_custody_unverified'):
                restarts.cleanup_early_oneoff(
                    proof, command, lambda *_args: self.fail('roles checked'),
                    correct_oneoff, lambda _operation: state, lambda: None,
                    changed_archive)
            self.assertEqual(calls, [])
            self.assertFalse((proof / 'm10-oneoff-cleanup.json').exists())

    def test_changed_backup_after_assessment_removal_refuses_backup_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory)
            fixture(proof)
            removed = set()
            backup_reads = 0
            removals = []
            state = {'operation': {'phase': 'failed_safe',
                                   'checkpoint': 'previous_serving_verified'},
                     'active_operation': None}

            def oneoff(name, _operation):
                nonlocal backup_reads
                if name == 'apply-assess':
                    return None if ONEOFF in removed else EXPECTED
                backup_reads += 1
                return ({**BACKUP_EXPECTED, 'running': True} if backup_reads == 4
                        else BACKUP_EXPECTED)

            def roles(_image, expected_oneoffs, _call):
                self.assertEqual(expected_oneoffs,
                                 {cid: digest for cid, digest in
                                  ((ONEOFF, TARGET), (BACKUP, SOURCE)) if cid not in removed})
                return ROLES

            def command(args, *, timeout):
                self.assertEqual(timeout, 20)
                if args[:3] == ['docker', 'inspect', '--format']:
                    return SimpleNamespace(stdout='exited\n')
                removals.append(args)
                self.assertEqual(args, ['docker', 'rm', ONEOFF])
                removed.add(ONEOFF)
                return SimpleNamespace(stdout=ONEOFF + '\n')

            with self.assertRaisesRegex(RuntimeError, 'backup_oneoff_unverified'):
                restarts.cleanup_early_oneoff(
                    proof, command, roles, oneoff, lambda _operation: state,
                    lambda: None, lambda *_args: None)
            self.assertEqual(removals, [['docker', 'rm', ONEOFF]])
            self.assertFalse((proof / 'm10-oneoff-cleanup.json').exists())

    def test_role_probe_accepts_only_bound_backup_and_assessment_oneoffs(self):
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
        records[BACKUP] = {
            'Id': BACKUP, 'Image': SOURCE, 'RestartCount': 0,
            'Config': {'Labels': {'com.docker.compose.project': 'wayfindr-self-hosting',
                                  'com.docker.compose.service': 'web',
                                  'com.docker.compose.oneoff': 'True'}},
            'State': {'Running': False, 'Status': 'exited', 'Pid': 0, 'ExitCode': 0,
                      'Paused': False, 'Restarting': False, 'Dead': False,
                      'OOMKilled': False, 'Error': ''}}
        records[ONEOFF]['RestartCount'] = 0
        records[ONEOFF]['State']['ExitCode'] = 0
        web_oneoffs = [BACKUP, ONEOFF]

        def command(args, *, timeout):
            self.assertEqual(timeout, 20)
            if args[:2] == ['docker', 'compose']:
                role = args[-1]
                ids = [ROLES[role]] + (web_oneoffs if role == 'web' else [])
                return SimpleNamespace(stdout='\n'.join(ids) + '\n')
            return SimpleNamespace(stdout=json.dumps(records[args[-1]]))

        processes = {index + 20: name for index, name in enumerate(restarts.SOURCE_PROCESSES.values())}
        self.assertEqual(restarts.source_role_ids(
            SOURCE, {ONEOFF: TARGET, BACKUP: SOURCE}, command, processes.__getitem__), ROLES)
        web_oneoffs.remove(ONEOFF)
        self.assertEqual(restarts.source_role_ids(
            SOURCE, {BACKUP: SOURCE}, command, processes.__getitem__), ROLES)
        with self.assertRaisesRegex(RuntimeError, 'other_oneoff_present'):
            restarts.source_role_ids(SOURCE, {}, command, processes.__getitem__)
        web_oneoffs.remove(BACKUP)
        self.assertEqual(restarts.source_role_ids(
            SOURCE, {}, command, processes.__getitem__), ROLES)
        web_oneoffs.append(BACKUP)
        web_oneoffs.append(ONEOFF)
        extra = '9' * 64
        records[extra] = {**records[BACKUP], 'Id': extra}
        web_oneoffs.append(extra)
        with self.assertRaisesRegex(RuntimeError, 'other_oneoff_present'):
            restarts.source_role_ids(
                SOURCE, {ONEOFF: TARGET, BACKUP: SOURCE}, command, processes.__getitem__)
        web_oneoffs.remove(extra)
        records[BACKUP]['Image'] = TARGET
        with self.assertRaisesRegex(RuntimeError, 'other_oneoff_present'):
            restarts.source_role_ids(
                SOURCE, {ONEOFF: TARGET, BACKUP: SOURCE}, command, processes.__getitem__)
        records[BACKUP]['Image'] = SOURCE
        processes[20] = 'wrong-process'
        with self.assertRaisesRegex(RuntimeError, 'source_roles_unverified'):
            restarts.source_role_ids(
                SOURCE, {ONEOFF: TARGET, BACKUP: SOURCE}, command, processes.__getitem__)


if __name__ == '__main__':
    unittest.main()
