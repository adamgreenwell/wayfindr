"""Check the browser loss boundary without a VM or a real operator session."""

import importlib.util
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4


SCRIPT = Path(__file__).with_name('browser-network.py')
SPEC = importlib.util.spec_from_file_location('m09_browser_network', SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class Context:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class TLS(Context):
    def __init__(self):
        self.requests = []
        self.options = []

    def settimeout(self, *_):
        pass

    def sendall(self, request):
        self.requests.append(request)

    def setsockopt(self, *options):
        self.options.append(options)

    def recv(self, *_):
        raise AssertionError('The browser must not read a Start response')


class Browser:
    def __init__(self, *_):
        pass

    def csrf(self):
        return 'csrf-token'

    def cookie_header(self, *_):
        return 'wayfindr_session=private-test-cookie'

    def call(self, path, *_args, **_kwargs):
        if path.endswith('/reauthenticate'):
            return 200, '{"reauthenticated":true}'
        if path.endswith('/review'):
            return 200, json.dumps({'execution_available': True,
                                    'review': {'plan_id': self.plan, 'status': 'update_available'}})
        if '/status?' in path:
            return 200, json.dumps({'snapshot': {'operation': {
                'operation_id': self.operation, 'plan_id': self.plan,
                'operator': {'start': None}, 'phase': 'blocked',
                'checkpoint': 'plan_reported', 'revision': 5}}})
        raise AssertionError(path)


class BrowserNetworkTest(unittest.TestCase):
    def test_one_unread_start_and_post_disconnect_progress(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            work = root / 'operator'
            work.mkdir(mode=0o700)
            operation, plan = str(uuid4()), 'a' * 64
            (work / 'operation-id.txt').write_text(operation)
            (work / 'plan-id.txt').write_text(plan)
            (work / 'password.txt').write_text('private-test-password')
            Browser.operation, Browser.plan = operation, plan
            tls = TLS()
            observations = []

            def helper(_action, _operation):
                self.assertEqual(_action, 'status')
                self.assertEqual(_operation, operation)
                request_id = (work / 'start-request-id.txt').read_text()
                # The first checkpoint can remain unchanged through a slow
                # artifact download before the host writes its next revision.
                revision, phase = ((7, 'downloading') if len(observations) <= 150
                                   else (8, 'protecting'))
                observations.append(revision)
                return {'generation': generation,
                        'operation': {'operation_id': operation, 'plan_id': plan,
                                      'revision': revision, 'phase': phase,
                                      'operator': {'start': {'request_id': request_id,
                                                             'plan_id': plan}}}}

            generation = str(uuid4())
            class TLSContext:
                def wrap_socket(self, *_args, **_kwargs):
                    return tls

            with patch.object(MODULE, 'PROOF', root), \
                 patch.object(MODULE, 'Browser', Browser), \
                 patch.object(MODULE, 'helper', helper), \
                 patch.object(MODULE.time, 'sleep', return_value=None), \
                 patch.object(MODULE.socket, 'create_connection', return_value=Context()), \
                 patch.object(MODULE.ssl, 'create_default_context', return_value=TLSContext()):
                MODULE.disconnect('https://127.0.0.1:8443', work)
                with self.assertRaises(AssertionError):
                    MODULE.disconnect('https://127.0.0.1:8443', work)

            self.assertEqual(len(tls.requests), 1)
            self.assertTrue(tls.requests[0].startswith(
                f'POST /operator/updates/{operation}/start HTTP/1.1\r\n'.encode()))
            self.assertIn(b'X-CSRF-TOKEN: csrf-token\r\n', tls.requests[0])
            self.assertEqual(len(tls.options), 1)
            self.assertEqual(tls.options[0][:2], (socket.SOL_SOCKET, socket.SO_LINGER))
            receipt = json.loads((root / 'browser-disconnect.json').read_text())
            self.assertEqual(receipt['start_attempt_count'], 1)
            self.assertFalse(receipt['http_response_read'])
            self.assertEqual(receipt['host_acceptance_revision'], 7)
            self.assertEqual(receipt['post_disconnect_revision'], 8)
            self.assertGreater(len(observations), 150)

    def test_fresh_reconnect_uses_reads_and_rejects_duplicate_start_event(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            work = root / 'operator'
            work.mkdir(mode=0o700)
            (work / 'password.txt').write_text('private-test-password')
            operation, request_id, generation = (str(uuid4()) for _ in range(3))
            plan = 'b' * 64
            (root / 'browser-disconnect.json').write_text(json.dumps({
                'operation_id': operation, 'plan_id': plan,
                'start_request_id': request_id, 'host_acceptance_revision': 7,
                'host_generation': generation}))
            record = {'operation_id': operation, 'plan_id': plan,
                      'operator': {'start': {'request_id': request_id}, 'cancel': None},
                      'phase': 'succeeded', 'checkpoint': 'serving_verified', 'revision': 23}
            events = [{'revision': 7, 'code': 'operator_started'},
                      {'revision': 10, 'code': 'backup_verified'},
                      {'revision': 18, 'code': 'migration_intent'}]
            calls = []

            class ReopenedBrowser:
                def __init__(self, _base, _cookies, fresh=False):
                    self_test.assertTrue(fresh)

                def call(self, path, body=None, **_kwargs):
                    calls.append((path, body))
                    if path == '/login' and body is None:
                        return 200, '<input name="_token" value="login-token">'
                    if path == '/login':
                        return 200, 'signed in'
                    if path == '/operator/updates/console':
                        return 200, '<h1>Operator updates</h1>'
                    if path.startswith('/operator/updates/status?'):
                        return 200, json.dumps({'snapshot': {'operation': record}})
                    if path.endswith('/events?cursor=0&limit=100'):
                        return 200, json.dumps({'events': {'operation_id': operation,
                            'events': events, 'next_cursor': 23, 'has_more': False}})
                    if path == '/operator/updates/history?cursor=0&limit=20':
                        return 200, json.dumps({'snapshot': {'operations': [record], 'has_more': False}})
                    raise AssertionError(path)

            self_test = self
            def host(action, requested):
                self.assertEqual(requested, operation)
                return ({'generation': generation, 'operation': record} if action == 'status'
                        else {'events': events, 'has_more': False})

            with patch.object(MODULE, 'PROOF', root), \
                 patch.object(MODULE, 'Browser', ReopenedBrowser), \
                 patch.object(MODULE, 'helper', host):
                MODULE.reconnect('https://127.0.0.1:8443', work)
                self.assertTrue(all('/start' not in path and '/cancel' not in path
                                    for path, _ in calls))
                self.assertEqual(sum(path == '/login' and body is not None for path, body in calls), 1)
                (root / 'browser-reconnect.json').unlink()
                events.append({'revision': 19, 'code': 'operator_started'})
                with self.assertRaises(AssertionError):
                    MODULE.reconnect('https://127.0.0.1:8443', work)
                self.assertFalse((root / 'browser-reconnect.json').exists())


if __name__ == '__main__':
    unittest.main()
