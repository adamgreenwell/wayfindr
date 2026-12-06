#!/usr/bin/env python3
"""Lose one authenticated Start transport, then reopen its saved operation.

The TLS socket is closed before a response read. The host journal, not the
client's sendall result, establishes that Start was admitted. Credentials and
full responses remain on the disposable guest; only bounded facts leave it.
"""

import argparse
import http.cookiejar
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
from uuid import UUID, uuid4


PROOF = Path('/var/tmp/wayfindr-m01-proof')
ACTIVE = {'downloading', 'protecting', 'applying', 'restarting', 'verifying'}
UPDATER = '/usr/local/bin/wayfindr-updater'


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tokens = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'input' and attrs.get('name') == '_token':
            self.tokens['form'] = attrs.get('value')
        if tag == 'meta' and attrs.get('name') == 'csrf-token':
            self.tokens['csrf'] = attrs.get('content')


def read_json(path):
    return json.loads(path.read_text())


def save(path, value):
    assert not path.exists(), path.name
    path.write_text(value if isinstance(value, str) else json.dumps(value, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)


def valid_uuid(value):
    return str(UUID(value)) == value


def helper(action, operation):
    command = [UPDATER, action]
    if action != 'history':
        command += ['--operation', operation]
    command += ['--json']
    return json.loads(subprocess.check_output(command, text=True, timeout=10))


class Browser:
    def __init__(self, base, cookie_path, fresh=False):
        self.base = base.rstrip('/')
        self.cookies = http.cookiejar.MozillaCookieJar(str(cookie_path))
        if not fresh:
            assert cookie_path.is_file()
            self.cookies.load(ignore_discard=True, ignore_expires=True)
        self.opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(self.cookies),
                                   HTTPSHandler(context=ssl.create_default_context()))

    def call(self, path, body=None, *, form=False, token=None):
        headers = {'Accept': 'text/html' if form else 'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
            body = urlencode(body).encode() if form else json.dumps(body).encode()
        if token is not None:
            headers['X-CSRF-TOKEN'] = token
        with self.opener.open(Request(self.base + path, data=body, headers=headers), timeout=20) as response:
            status, raw = response.status, response.read()
        self.cookies.save(ignore_discard=True, ignore_expires=True)
        return status, raw.decode()

    def csrf(self):
        status, page = self.call('/operator/updates/console', form=True)
        assert status == 200
        fields = Fields()
        fields.feed(page)
        assert fields.tokens.get('csrf')
        return fields.tokens['csrf']

    def cookie_header(self, path):
        request = Request(self.base + path)
        self.cookies.add_cookie_header(request)
        header = request.get_header('Cookie')
        assert header and '\r' not in header and '\n' not in header
        return header


def disconnect(base, work):
    operation_id = (work / 'operation-id.txt').read_text()
    plan_id = (work / 'plan-id.txt').read_text()
    assert valid_uuid(operation_id) and len(plan_id) == 64
    assert not (work / 'start-request-id.txt').exists()
    browser = Browser(base, work / 'cookies.txt')
    token = browser.csrf()
    status, raw = browser.call('/operator/updates/reauthenticate',
                               {'current_password': (work / 'password.txt').read_text()}, token=token)
    assert status == 200 and json.loads(raw)['reauthenticated'] is True
    status, raw = browser.call('/operator/updates/' + operation_id + '/review')
    review = json.loads(raw)
    assert status == 200 and review['execution_available'] is True
    assert review['review']['plan_id'] == plan_id and review['review']['status'] == 'update_available'
    status, raw = browser.call('/operator/updates/status?' + urlencode({'operation_id': operation_id}))
    before = json.loads(raw)['snapshot']['operation']
    assert status == 200 and before['operation_id'] == operation_id
    assert before['plan_id'] == plan_id and before['operator']['start'] is None
    assert before['phase'] == 'blocked' and before['checkpoint'] == 'plan_reported'

    request_id = str(uuid4())
    save(work / 'start-request-id.txt', request_id)  # Durable intent precedes exactly one POST.
    path = '/operator/updates/' + operation_id + '/start'
    body = json.dumps({'request_id': request_id, 'plan_id': plan_id}, separators=(',', ':')).encode()
    address = urlsplit(base)
    assert address.scheme == 'https' and address.port == 8443 and address.hostname
    headers = [f'POST {path} HTTP/1.1', f'Host: {address.hostname}:{address.port}',
               'Accept: application/json', 'Content-Type: application/json',
               f'Content-Length: {len(body)}', 'Connection: close',
               f'Cookie: {browser.cookie_header(path)}', f'X-CSRF-TOKEN: {token}']
    request_bytes = ('\r\n'.join(headers) + '\r\n\r\n').encode('ascii') + body
    first = None
    with socket.create_connection((address.hostname, address.port), timeout=10) as transport:
        with ssl.create_default_context().wrap_socket(transport, server_hostname=address.hostname) as tls:
            tls.settimeout(20)
            tls.sendall(request_bytes)
            # The helper is an independent observer. Wait for its durable Start
            # while leaving the browser response unread, then drop transport.
            for _ in range(150):
                observed = helper('status', operation_id)
                op = observed['operation']
                started = op.get('operator', {}).get('start')
                if started is not None:
                    assert started['request_id'] == request_id and started['plan_id'] == plan_id
                    assert op['operation_id'] == operation_id and op['plan_id'] == plan_id
                    assert op['revision'] > before['revision'] and op['phase'] in ACTIVE
                    first = {'phase': op['phase'], 'revision': op['revision'],
                             'generation': observed['generation']}
                    break
                time.sleep(0.2)
            assert first is not None, 'Host did not admit the unread Start within 30 seconds'
            # A reset closes this browser transport. There is deliberately no
            # recv, response parser, or retry path after sendall.
            tls.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))

    continued = None
    # The parent source runner gives a healthy update fifteen minutes to settle.
    # Artifact download and preparation can hold one revision for most of it.
    for _ in range(180):
        observed = helper('status', operation_id)
        op = observed['operation']
        assert op['operation_id'] == operation_id and observed['generation'] == first['generation']
        if op['revision'] > first['revision']:
            assert op['phase'] in ACTIVE | {'succeeded'}
            continued = {'phase': op['phase'], 'revision': op['revision']}
            break
        time.sleep(5)
    assert continued is not None, 'Host did not advance after browser disconnect within fifteen minutes'
    save(PROOF / 'browser-disconnect.json', {
        'schema': 1, 'case': 'browser_network_loss', 'operation_id': operation_id,
        'plan_id': plan_id, 'start_request_id': request_id,
        'request_bytes_written': True, 'connection_closed_before_read': True,
        'http_response_read': False, 'tcp_reset_after_acceptance': True,
        'start_attempt_count': 1,
        'last_confirmed_revision': before['revision'],
        'host_acceptance_phase': first['phase'],
        'host_acceptance_revision': first['revision'],
        'post_disconnect_phase': continued['phase'],
        'post_disconnect_revision': continued['revision'],
        'host_generation': first['generation'],
    })
    print('One unread Start was admitted; the host advanced after browser transport closed.')


def reconnect(base, work):
    lost = read_json(PROOF / 'browser-disconnect.json')
    operation_id = lost['operation_id']
    browser = Browser(base, work / 'reconnect-cookies.txt', fresh=True)
    status, page = browser.call('/login', form=True)
    assert status == 200
    fields = Fields()
    fields.feed(page)
    assert fields.tokens.get('form')
    status, _ = browser.call('/login', {'_token': fields.tokens['form'],
                                       'email': 'operator@example.test',
                                       'password': (work / 'password.txt').read_text()}, form=True)
    assert status == 200  # Redirect completed in the fresh browser session.
    status, page = browser.call('/operator/updates/console', form=True)
    assert status == 200 and 'operator' in page.lower()
    status, raw = browser.call('/operator/updates/status?' + urlencode({'operation_id': operation_id}))
    op = json.loads(raw)['snapshot']['operation']
    assert status == 200 and op['operation_id'] == operation_id
    assert op['plan_id'] == lost['plan_id']
    assert op['operator']['start']['request_id'] == lost['start_request_id']
    assert op['phase'] == 'succeeded' and op['checkpoint'] == 'serving_verified'
    assert op['revision'] > lost['host_acceptance_revision']
    status, raw = browser.call('/operator/updates/' + operation_id + '/events?cursor=0&limit=100')
    events = json.loads(raw)['events']
    assert status == 200 and events['operation_id'] == operation_id and not events['has_more']
    assert events['next_cursor'] == op['revision']
    status, raw = browser.call('/operator/updates/history?cursor=0&limit=20')
    history = json.loads(raw)['snapshot']
    assert status == 200 and not history['has_more']
    assert len(history['operations']) == 1 and history['operations'][0]['operation_id'] == operation_id
    assert history['operations'][0]['revision'] == op['revision']

    host = helper('status', operation_id)
    journal = helper('logs', operation_id)
    assert host['operation']['revision'] == op['revision']
    assert host['generation'] == lost['host_generation']
    assert journal['events'] == events['events'] and not journal['has_more']
    codes = [event['code'] for event in journal['events']]
    counts = {code: codes.count(code) for code in
              ('operator_started', 'backup_verified', 'migration_intent')}
    assert counts == {'operator_started': 1, 'backup_verified': 1, 'migration_intent': 1}
    assert host['operation']['operator']['start']['request_id'] == lost['start_request_id']
    assert host['operation']['operator']['cancel'] is None
    save(PROOF / 'browser-reconnect.json', {
        'schema': 1, 'case': 'browser_network_loss', 'operation_id': operation_id,
        'plan_id': lost['plan_id'], 'start_request_id': lost['start_request_id'],
        'fresh_login': True, 'console_http': 200, 'status_http': 200,
        'events_http': 200, 'history_http': 200, 'read_only_reconnect': True,
        'update_mutation_requests_on_reconnect': 0,
        'history_operations': 1, 'events_seen': len(events['events']),
        'last_confirmed_revision': op['revision'],
        'terminal_phase': op['phase'], 'terminal_checkpoint': op['checkpoint'],
        'host_generation': host['generation'], 'journal_counts': counts,
    })
    print('Fresh browser login reopened the same terminal operation with reads only.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('disconnect', 'reconnect'))
    parser.add_argument('--base', required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    assert args.base.startswith('https://') and args.base.endswith(':8443')
    assert args.work.is_dir() and args.work.stat().st_mode & 0o077 == 0
    if args.action == 'disconnect':
        disconnect(args.base, args.work)
    else:
        reconnect(args.base, args.work)


if __name__ == '__main__':
    main()
