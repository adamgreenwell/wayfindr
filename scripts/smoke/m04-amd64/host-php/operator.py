#!/usr/bin/env python3
"""Authenticated operator refusal from the guest; credentials remain private."""
from __future__ import annotations

import http.cookiejar
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import secrets
import ssl
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
from uuid import uuid4

BASE = 'https://10.0.2.15:8443'
WORK = Path('/var/tmp/wayfindr-m04-proof/operator')
WORK.mkdir(mode=0o700, parents=True, exist_ok=True)
os.umask(0o077)
cookies = http.cookiejar.MozillaCookieJar(str(WORK / 'cookies.txt'))
if (WORK / 'cookies.txt').exists():
    cookies.load(ignore_discard=True, ignore_expires=True)
opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies),
                      HTTPSHandler(context=ssl.create_default_context()))


class Tokens(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.fields: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        item = dict(attrs)
        if tag == 'input' and item.get('name') == '_token':
            self.fields['form'] = item.get('value') or ''
        if tag == 'meta' and item.get('name') == 'csrf-token':
            self.fields['csrf'] = item.get('content') or ''


def request(path: str, body: dict | None = None, csrf: str | None = None,
            form: bool = False) -> tuple[int, bytes]:
    headers = {'Accept': 'text/html' if form else 'application/json'}
    data = None
    if body is not None:
        headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
        data = urlencode(body).encode() if form else json.dumps(body).encode()
    if csrf:
        headers['X-CSRF-TOKEN'] = csrf
    try:
        with opener.open(Request(BASE + path, data=data, headers=headers), timeout=25) as response:
            result = response.status, response.read()
    except HTTPError as error:
        result = error.code, error.read()
    cookies.save(ignore_discard=True, ignore_expires=True)
    (WORK / 'cookies.txt').chmod(0o600)
    return result


def page_token(path: str, name: str) -> str:
    status, raw = request(path, form=True)
    if status != 200:
        raise ValueError('operator_page_unavailable')
    fields = Tokens()
    fields.feed(raw.decode())
    result = fields.fields.get(name)
    if not result:
        raise ValueError('csrf_missing')
    return result


def setup() -> None:
    if (WORK / 'password.txt').exists():
        raise ValueError('operator_already_setup')
    token = page_token('/setup', 'form')
    password = secrets.token_urlsafe(30) + 'aA1!'
    body = {'_token': token, 'account_name': 'Wayfindr M04 Host Lab',
            'agent_name': 'Lab Operator', 'agent_email': 'operator@example.test',
            'password': password, 'password_confirmation': password,
            'site_name': 'Host Lab Site'}
    status, _ = request('/setup', body, form=True)
    if status != 200:
        raise ValueError('operator_setup_failed')
    (WORK / 'password.txt').write_text(password)
    (WORK / 'password.txt').chmod(0o600)


def login() -> None:
    token = page_token('/login', 'form')
    password = (WORK / 'password.txt').read_text()
    status, _ = request('/login', {'_token': token, 'email': 'operator@example.test',
                                   'password': password}, form=True)
    if status != 200:
        raise ValueError('operator_login_failed')
    page_token('/operator/updates/console', 'csrf')


def refuse() -> None:
    token = page_token('/operator/updates/console', 'csrf')
    password = (WORK / 'password.txt').read_text()
    status, raw = request('/operator/updates/reauthenticate',
                          {'current_password': password}, csrf=token)
    if status != 200 or json.loads(raw).get('reauthenticated') is not True:
        raise ValueError('operator_reauthentication_failed')
    status, raw = request('/operator/updates')
    capabilities = json.loads(raw)
    installation = capabilities.get('installation') or {}
    if (status != 200 or capabilities.get('managed_execution_available') is not False
            or installation.get('ownership') != 'host-php'
            or installation.get('runtime_profile') != 'host'
            or installation.get('enrolled') is not False):
        raise ValueError('host_capability_refusal_missing')
    status, raw = request('/operator/updates/plan',
                          {'release_tag': 'v1.7.2', 'request_id': str(uuid4())}, csrf=token)
    result = json.loads(raw)
    if status != 503 or result.get('reason') != 'installation_ineligible':
        raise ValueError('authenticated_refusal_missing')
    output = {'authenticated_http_status': 503,
              'authenticated_reason': 'installation_ineligible',
              'managed_execution_available': False,
              'reported_owner': 'host-php', 'runtime_profile': 'host',
              'helper_enrolled': False,
              'ownership_blocker_present': 'ownership_not_installer_managed' in
                  installation.get('managed_blockers', [])}
    if not output['ownership_blocker_present']:
        raise ValueError('ownership_blocker_missing')
    (WORK / 'refusal.json').write_text(json.dumps(output, sort_keys=True) + '\n')
    (WORK / 'refusal.json').chmod(0o600)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['setup']:
            setup()
        elif sys.argv[1:] == ['login']:
            login()
        elif sys.argv[1:] == ['refuse']:
            refuse()
        else:
            raise ValueError('usage')
        print(json.dumps({'action': sys.argv[1], 'verified': True}))
    except Exception as error:
        print(json.dumps({'verified': False, 'reason': str(error) if isinstance(error, ValueError)
                          else 'operator_request_failed'}), file=sys.stderr)
        raise SystemExit(1)
