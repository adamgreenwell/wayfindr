"""Keep M10 lock evidence tied to the exact target one-off container."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'm10_restarts', Path(__file__).with_name('run-restarts.py'))
restarts = importlib.util.module_from_spec(spec)
with patch.object(Path, 'read_text', return_value='10.0.2.15'):
    spec.loader.exec_module(restarts)

ONEOFF = 'a' * 64
POSTGRES = 'b' * 64
TARGET = 'sha256:' + 'c' * 64


def docker_networks(**items):
    return SimpleNamespace(stdout=json.dumps(items))


class WaiterBindingTest(unittest.TestCase):
    def test_only_shared_database_network_supplies_the_client_address(self):
        oneoff = docker_networks(stack={'IPAddress': '172.20.0.8'},
                                 unrelated={'IPAddress': '172.21.0.8'})
        database = docker_networks(stack={'IPAddress': '172.20.0.2'})
        with patch.object(restarts, 'command', side_effect=[oneoff, database]) as call:
            self.assertEqual(restarts.database_peer_address(ONEOFF, POSTGRES), '172.20.0.8')
        self.assertEqual(call.call_count, 2)

    def test_missing_or_ambiguous_peer_cannot_claim_a_blocked_oneoff(self):
        cases = [
            (docker_networks(other={'IPAddress': '172.21.0.8'}),
             docker_networks(stack={'IPAddress': '172.20.0.2'})),
            (docker_networks(stack={'IPAddress': '172.20.0.2'}),
             docker_networks(stack={'IPAddress': '172.20.0.2'})),
            (docker_networks(stack={'IPAddress': 'private-data'}),
             docker_networks(stack={'IPAddress': '172.20.0.2'})),
        ]
        for oneoff, database in cases:
            with self.subTest(oneoff=oneoff.stdout), patch.object(
                    restarts, 'command', side_effect=[oneoff, database]):
                with self.assertRaises(RuntimeError):
                    restarts.database_peer_address(ONEOFF, POSTGRES)

    def test_database_waiter_query_requires_the_exact_oneoff_peer(self):
        lock = object.__new__(restarts.RelationLock)
        lock.name = 'wayfindr_m10_possible_migration'
        lock.container = POSTGRES

        def answer(container, query):
            self.assertEqual(container, POSTGRES)
            self.assertIn("holder.application_name='wayfindr_m10_possible_migration'", query)
            self.assertIn("waiter.client_addr='172.20.0.8'::inet", query)
            self.assertIn('waiter.datname=current_database()', query)
            return '1'

        with patch.object(restarts, 'database_peer_address', return_value='172.20.0.8') as peer, \
             patch.object(restarts, 'sql', side_effect=answer):
            self.assertEqual(lock.blocked_waiter_count({'id': ONEOFF}), 1)
        peer.assert_called_once_with(ONEOFF, POSTGRES)

    def test_wrong_image_or_stopped_oneoff_cannot_satisfy_lock_gate(self):
        class Lock:
            calls = 0

            def blocked_waiter_count(self, oneoff):
                self.calls += 1
                return 1

        lock = Lock()
        record = {'id': ONEOFF, 'image_id': TARGET, 'running': True}
        self.assertFalse(restarts.target_oneoff_blocked(None, TARGET, lock))
        self.assertFalse(restarts.target_oneoff_blocked({**record, 'running': False}, TARGET, lock))
        self.assertFalse(restarts.target_oneoff_blocked({**record, 'image_id': 'sha256:' + 'd' * 64}, TARGET, lock))
        self.assertEqual(lock.calls, 0)
        self.assertTrue(restarts.target_oneoff_blocked(record, TARGET, lock))
        self.assertEqual(lock.calls, 1)


if __name__ == '__main__':
    unittest.main()
