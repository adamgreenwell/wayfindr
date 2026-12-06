"""Check the bounded origin observation and exact migration container binding."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


module = Path(__file__).with_name('run-interrupted.py')
spec = importlib.util.spec_from_file_location('m12_run_interrupted', module)
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)

OPERATION = '23d57ecd-7841-4aca-bec4-cc9afd1db2af'
CONTAINER = 'a' * 64
IMAGE = 'b' * 64


class M12EvidenceTest(unittest.TestCase):
    def test_held_origin_requires_verified_tls_and_maintenance(self):
        for response in ('502 0', '503 0'):
            with patch.object(run, 'command', return_value=SimpleNamespace(stdout=response)):
                self.assertEqual(run.held_origin('https://example.test'), int(response[:3]))
        for response in ('200 0', '503 1', '502'):
            with patch.object(run, 'command', return_value=SimpleNamespace(stdout=response)):
                with self.assertRaisesRegex(RuntimeError, 'held_origin_unverified'):
                    run.held_origin('https://example.test')

    def test_oneoff_requires_exact_published_migration_argv(self):
        state = {'plan_id': 'c' * 64,
                 'target': {'version': '1.7.2', 'commit': 'd' * 40},
                 'source_context': {'capture_binding_sha256': 'e' * 64},
                 'artifacts': {'execution_reference': 'ghcr.io/example/target@sha256:' + 'f' * 64,
                               'local_image_id': IMAGE}}
        name = 'wayfindr-updater-migration-' + OPERATION
        command = ['artisan', 'wayfindr:managed-apply', OPERATION, '--action=migrate',
                   '--plan-id=' + state['plan_id'], '--target-version=1.7.2',
                   '--commit=' + 'd' * 40, '--binding=' + 'e' * 64, '--json']
        value = {'Name': '/' + name, 'Id': CONTAINER, 'Image': IMAGE,
                 'State': {'Running': True, 'ExitCode': 0}, 'RestartCount': 0,
                 'NetworkSettings': {'Networks': {
                     'wayfindr-self-hosting_default': {'IPAddress': '172.20.0.7'}}},
                 'Config': {'Labels': {'com.docker.compose.oneoff': 'True',
                                       'com.docker.compose.project': 'wayfindr-self-hosting',
                                       'com.docker.compose.service': 'web',
                                       'io.wayfindr.managed-operation': OPERATION},
                            'Entrypoint': ['php'], 'Cmd': command,
                            'Image': state['artifacts']['execution_reference']}}
        with (patch.object(run, 'read', return_value=state),
              patch.object(run, 'command', return_value=SimpleNamespace(returncode=0,
                                                                         stdout=json.dumps(value)))):
            self.assertEqual(run.oneoff(OPERATION)['id'], CONTAINER)
            self.assertEqual(run.oneoff(OPERATION)['network_ip'], '172.20.0.7')
            value['Config']['Cmd'][3] = '--action=verify'
            with patch.object(run, 'command', return_value=SimpleNamespace(returncode=0,
                                                                            stdout=json.dumps(value))):
                with self.assertRaisesRegex(RuntimeError, 'migration_oneoff_identity'):
                    run.oneoff(OPERATION)
            value['Config']['Cmd'][3] = '--action=migrate'
            value['NetworkSettings']['Networks']['wayfindr-self-hosting_default']['IPAddress'] = '172.20.0.999'
            with patch.object(run, 'command', return_value=SimpleNamespace(returncode=0,
                                                                            stdout=json.dumps(value))):
                with self.assertRaisesRegex(RuntimeError, 'migration_oneoff_network'):
                    run.oneoff(OPERATION)

    def test_unrelated_relation_waiter_does_not_prove_the_oneoff_waited(self):
        lock = object.__new__(run.RelationLock)
        lock.container = 'f' * 64
        oneoff_ip = '172.20.0.7'
        unrelated_ip = '172.20.0.8'
        queries = []

        def activity(_container, query):
            queries.append(query)
            self.assertIn("l.relation='public.migrations'::regclass", query)
            self.assertIn("l.locktype='relation' AND NOT l.granted", query)
            self.assertIn("a.wait_event_type='Lock' AND a.wait_event='relation'", query)
            return '1' if "a.client_addr='" + unrelated_ip + "'::inet" in query else '0'

        with patch.object(run, 'sql', side_effect=activity):
            self.assertEqual(lock.blocked_readers(oneoff_ip), 0)
            self.assertEqual(lock.blocked_readers(unrelated_ip), 1)
        self.assertIn("a.client_addr='" + oneoff_ip + "'::inet", queries[0])

        inspected = {'id': CONTAINER, 'image_id': IMAGE, 'running': True,
                     'network_ip': oneoff_ip}
        with patch.object(run, 'oneoff', return_value=inspected):
            with patch.object(lock, 'blocked_readers', return_value=0) as blocked:
                self.assertIsNone(run.blocked_migration(OPERATION, lock, IMAGE))
                blocked.assert_called_once_with(oneoff_ip)
            with patch.object(lock, 'blocked_readers', return_value=1):
                self.assertIs(run.blocked_migration(OPERATION, lock, IMAGE), inspected)


if __name__ == '__main__':
    unittest.main()
