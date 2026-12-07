#!/usr/bin/env python3
"""Prove the recovered agent session can authorize a real private channel."""

from datetime import datetime, timezone
from html.parser import HTMLParser
import http.cookiejar
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
WEB = 'wayfindr-self-hosting-web-1'
FIXTURE = '''
require "/app/apps/server/vendor/autoload.php";
$app = require "/app/apps/server/bootstrap/app.php";
$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();
$state = json_decode(file_get_contents("/app/apps/server/storage/app/m01-private.json"), true, 512, JSON_THROW_ON_ERROR);
$conversation = App\\Models\\Conversation::query()->findOrFail($state["people"]["survivor"]["conversation_id"]);
$owner = App\\Models\\User::query()->findOrFail($state["owner_id"]);
if ((int) $conversation->site?->account_id !== (int) $state["account_id"]
    || (int) $owner->account_id !== (int) $state["account_id"]) {
    throw new RuntimeException("fixture_account_mismatch");
}
echo json_encode(["support_code" => $conversation->support_code], JSON_THROW_ON_ERROR);
'''


class Tokens(HTMLParser):
    def __init__(self):
        super().__init__()
        self.input = None
        self.meta = None

    def handle_starttag(self, tag, attrs):
        value = dict(attrs)
        if tag == 'input' and value.get('name') == '_token':
            self.input = value.get('value')
        if tag == 'meta' and value.get('name') == 'csrf-token':
            self.meta = value.get('content')


def tokens(html):
    parser = Tokens()
    parser.feed(html)
    return parser


def client(base, cookies):
    opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies),
                          HTTPSHandler(context=ssl.create_default_context()))

    def call(path, fields=None, headers=None):
        headers = {'Accept': 'text/html', **(headers or {})}
        body = None if fields is None else urlencode(fields).encode()
        if body is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        request = Request(base + path, data=body, headers=headers)
        try:
            response = opener.open(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read(1024 * 1024 + 1)
            assert len(raw) <= 1024 * 1024
            return response.status, raw.decode(), response.geturl()

    return call


def main(operation):
    assert os.geteuid() == 0 and str(uuid.UUID(operation)) == operation
    assert Path('/root/m01-amd64/span').read_text().strip() in {'stale', 'origin', 'realtime'}
    address = (PROOF / 'guest-ip').read_text().strip()
    assert re.fullmatch(r'[0-9.]+', address)
    base = 'https://' + address + ':8443'
    assert not (PROOF / 'm13-broadcast-auth.json').exists()

    fixture = subprocess.run(['docker', 'exec', '-w', '/app/apps/server', WEB,
                              'php', '-r', FIXTURE], check=True, capture_output=True,
                             timeout=20)
    assert len(fixture.stdout) <= 1024
    support_code = json.loads(fixture.stdout)['support_code']
    assert isinstance(support_code, str) and re.fullmatch(r'M01-[A-F0-9]{10}', support_code)
    channel = 'private-conversations.' + support_code
    socket_id = str(secrets.randbelow(9000000) + 1000000) + '.' + str(secrets.randbelow(9000000) + 1000000)
    fields = {'socket_id': socket_id, 'channel_name': channel}

    anonymous = client(base, http.cookiejar.CookieJar())
    status, html, _ = anonymous('/login')
    assert status == 200
    anonymous_token = tokens(html).input
    assert isinstance(anonymous_token, str) and anonymous_token
    guest_status, _, _ = anonymous('/broadcasting/auth', fields, {
        'Accept': 'application/json', 'X-CSRF-TOKEN': anonymous_token,
        'X-Requested-With': 'XMLHttpRequest'})
    assert guest_status == 401

    authenticated = client(base, http.cookiejar.CookieJar())
    status, html, _ = authenticated('/login')
    assert status == 200
    login_token = tokens(html).input
    assert isinstance(login_token, str) and login_token
    password = (PROOF / 'operator/password.txt').read_text()
    assert password and len(password) <= 256
    status, _, location = authenticated('/login', {
        '_token': login_token, 'email': 'operator@example.test',
        'password': password}, {'X-CSRF-TOKEN': login_token})
    assert status == 200 and urlparse(location).path != '/login'
    status, conversation_html, location = authenticated(
        '/dashboard/conversations/' + support_code)
    assert status == 200 and urlparse(location).path.endswith('/' + support_code)
    assert support_code in conversation_html
    csrf = tokens(conversation_html).meta
    assert isinstance(csrf, str) and csrf
    auth_status, raw, _ = authenticated('/broadcasting/auth', fields, {
        'Accept': 'application/json', 'X-CSRF-TOKEN': csrf,
        'X-Requested-With': 'XMLHttpRequest'})
    assert auth_status == 200
    auth = json.loads(raw)
    assert isinstance(auth, dict) and isinstance(auth.get('auth'), str)
    assert re.fullmatch(r'[^:]{1,128}:[0-9a-f]{64}', auth['auth'])

    receipt = {'schema': 1, 'stage': 'updated_source', 'operation_id': operation,
               'auth_status': auth_status, 'unauthenticated_status': guest_status,
               'browser_session_authenticated': True,
               'private_conversation_authorized': True,
               'auth_response_format_verified': True,
               'unauthenticated_request_refused': True,
               'verified_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    path = PROOF / 'm13-broadcast-auth.json'
    with path.open('x') as output:
        json.dump(receipt, output, sort_keys=True, indent=2)
        output.write('\n')
    path.chmod(0o600)
    print(json.dumps(receipt, sort_keys=True))


if __name__ == '__main__':
    assert len(sys.argv) == 2
    os.umask(0o077)
    main(sys.argv[1])
