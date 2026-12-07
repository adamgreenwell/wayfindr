#!/usr/bin/env python3
"""M14 guest-local HTTP refusals through the actual operator session."""

import argparse
import hashlib
from html.parser import HTMLParser
from http.client import HTTPException
import http.cookiejar
import json
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import (build_opener, HTTPCookieProcessor, HTTPRedirectHandler,
                            HTTPSHandler, ProxyHandler, Request)
from uuid import uuid4

from response_audit import audit_body
from diagnostics import EXPECTED, marker, csrf_setup_marker


PROOF = Path('/var/tmp/wayfindr-m01-proof')
WORK = PROOF / 'operator'
PAIR = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())['identity']
WEB = 'wayfindr-self-hosting-web-1'


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.csrf = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name') == 'csrf-token':
            self.csrf = attrs.get('content')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def private_status(operation=None):
    command = ['/usr/local/bin/wayfindr-updater', 'status']
    if operation is not None:
        command += ['--operation', operation]
    command += ['--json']
    return json.loads(subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL))


def policy(mode):
    result = subprocess.run(['docker', 'exec', '-w', '/app/apps/server', WEB,
                             'php', '/tmp/m14-policy.php', mode],
                            check=True, capture_output=True, text=True, timeout=30)
    assert json.loads(result.stdout) == {'schema': 1, 'mode': mode, 'verified': True}


def save(name, value):
    path = PROOF / name
    assert not path.exists()
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)


class Client:
    def __init__(self, base):
        self.base = base.rstrip('/')
        assert self.base.startswith('https://') and self.base.endswith(':8443')
        self.cookies = http.cookiejar.MozillaCookieJar(str(WORK / 'cookies.txt'))
        self.cookies.load(ignore_discard=True, ignore_expires=True)
        self.password = (WORK / 'password.txt').read_text()
        self.context = ssl.create_default_context()
        self.opener = self.make_opener(self.cookies)
        self.diagnostic_emitted = False

    def make_opener(self, jar):
        return build_opener(ProxyHandler({}), HTTPCookieProcessor(jar),
                            HTTPSHandler(context=self.context), NoRedirect())

    def call(self, path, body=None, csrf=None, *, guest=False):
        self.call_phase = 'request'
        assert path.startswith('/operator/updates') or path == '/broadcasting/auth'
        # The console embeds its script and translations; JSON replies keep
        # the smaller bound used by the refusal probes.
        body_limit = 512 * 1024 if path == '/operator/updates/console' else 65_536
        headers = {'Accept': 'application/json'}
        data = None
        if body is not None:
            headers['Content-Type'] = 'application/json'
            data = json.dumps(body).encode()
        if csrf is not None:
            headers['X-CSRF-TOKEN'] = csrf
        request = Request(self.base + path, data=data, headers=headers)
        opener = self.make_opener(http.cookiejar.CookieJar()) if guest else self.opener
        self.call_phase = 'open'
        try:
            with opener.open(request, timeout=25) as response:
                self.call_phase = 'read'
                status, response_headers, raw = (response.status, response.headers,
                                                 response.read(body_limit + 1))
        except HTTPError as error:
            self.call_phase = 'read'
            status, response_headers, raw = (error.code, error.headers,
                                             error.read(body_limit + 1))
        if not guest:
            self.call_phase = 'cookie_save'
            self.cookies.save(ignore_discard=True, ignore_expires=True)
            self.call_phase = 'cookie_mode'
            (WORK / 'cookies.txt').chmod(0o600)
        self.call_phase = 'body_limit'
        assert len(raw) <= body_limit
        return status, response_headers, raw

    def csrf(self):
        self.call_phase = 'request'
        try:
            status, _, raw = self.call('/operator/updates/console')
        except (URLError, TimeoutError, ConnectionError, ssl.SSLError, HTTPException):
            print(marker('csrf', 'transport'), file=sys.stderr)
            self.diagnostic_emitted = True
            raise
        except Exception as failure:
            print(marker('csrf', 'setup'), file=sys.stderr)
            print(csrf_setup_marker(self.call_phase, failure), file=sys.stderr)
            self.diagnostic_emitted = True
            raise
        if status != 200:
            print(marker('csrf', 'status', status), file=sys.stderr)
            self.diagnostic_emitted = True
            raise AssertionError('operator console status')
        self.call_phase = 'token_parse'
        try:
            fields = Fields()
            fields.feed(raw.decode())
            assert isinstance(fields.csrf, str) and len(fields.csrf) >= 20
        except (UnicodeError, ValueError, AssertionError):
            # A 200 response without the expected token is still only a
            # bounded status observation; its body stays in the guest log.
            print(marker('csrf', 'status', status), file=sys.stderr)
            self.diagnostic_emitted = True
            raise
        except Exception as failure:
            print(marker('csrf', 'setup'), file=sys.stderr)
            print(csrf_setup_marker(self.call_phase, failure), file=sys.stderr)
            self.diagnostic_emitted = True
            raise
        return fields.csrf

    def reauthenticate(self, csrf, diagnostic_case):
        actual = None
        check = 'transport'
        try:
            status, _, raw = self.call('/operator/updates/reauthenticate',
                                       {'current_password': self.password}, csrf)
            actual = status
            check = 'status'
            assert status == 200
            check = 'body'
            assert json.loads(raw)['reauthenticated'] is True
        except Exception:
            print(marker(diagnostic_case, check, actual), file=sys.stderr)
            self.diagnostic_emitted = True
            raise

    def refusal(self, name, path, expected_status, *, body=None, csrf=None,
                reason=None, redirect=None, guest=False):
        actual = None
        check = 'transport'
        try:
            status, headers, raw = self.call(path, body, csrf, guest=guest)
            actual = status
            check = 'status'
            assert status == expected_status, (name, status)
            check = 'body'
            # The published role middleware aborts with a bare 403. Laravel
            # emits a single empty message in production for that exception.
            value = audit_body(raw, headers.get_content_type(), redirect=redirect is not None,
                               allow_empty_message=name == 'wrong_role' and status == 403)
            observed_reason = value.get('reason') if isinstance(value, dict) else None
            check = 'reason'
            if reason is not None:
                assert observed_reason == reason, (name, observed_reason)
            else:
                assert observed_reason is None, (name, observed_reason)
            check = 'redirect'
            location = urlparse(headers.get('Location', '')).path or None
            if redirect is not None:
                assert location == redirect, (name, location)
            check = 'redaction'
            supplied_password = body.get('current_password', '') if isinstance(body, dict) else ''
            secrets_to_check = [self.password, supplied_password, csrf or '',
                                *(cookie.value for cookie in self.cookies)]
            assert not any(needle and needle.encode() in raw for needle in secrets_to_check)
            check = 'cache'
            if redirect is None:
                assert headers.get('Cache-Control', '').startswith('no-store')
            result = {'status': status, 'reason': observed_reason if reason is not None else None,
                      'public_body_sha256': hashlib.sha256(raw).hexdigest(),
                      'public_body_redacted': True}
            if redirect is not None:
                result['redirect_path'] = location
            return name, result
        except Exception:
            if name in EXPECTED:
                print(marker(name, check, actual), file=sys.stderr)
                self.diagnostic_emitted = True
            raise


def pre_plan(client):
    stage = 'source_state'
    try:
        before = private_status()
        assert before['active_operation'] is None and before['operation'] is None
        stage = 'csrf'
        csrf = client.csrf()
        plan = {'release_tag': PAIR['target_tag'], 'request_id': str(uuid4())}
        cases = dict([
            client.refusal('guest_status', '/operator/updates/status', 401, guest=True),
            client.refusal('no_reauthentication', '/operator/updates/plan', 428,
                           body=plan, csrf=csrf, reason='reauthentication_required'),
            client.refusal('missing_csrf', '/operator/updates/reauthenticate', 419,
                           body={'current_password': client.password}),
            client.refusal('wrong_password', '/operator/updates/reauthenticate', 422,
                           body={'current_password': 'wrong-' + secrets.token_hex(16)}, csrf=csrf),
            client.refusal('forbidden_plan_field', '/operator/updates/plan', 422,
                           body={**plan, 'command': 'php artisan migrate'}, csrf=csrf),
            client.refusal('forbidden_actor', '/operator/updates/plan', 422,
                           body={**plan, 'actor': {'id': 999999}}, csrf=csrf),
        ])
        stage = 'final_state'
        assert private_status()['operation'] is None
        stage = 'receipt'
        save('m14-operator-pre.json', {'schema': 1, 'cases': cases,
                                       'no_operation_dispatched': True})
    except Exception:
        if not client.diagnostic_emitted:
            print(marker(stage, 'setup'), file=sys.stderr)
        raise


def post_plan(client):
    client.post_stage = 'post_state'
    try:
        _post_plan(client)
    except Exception:
        if not client.diagnostic_emitted:
            print(marker(client.post_stage, 'setup'), file=sys.stderr)
        raise


def _post_plan(client):
    operation_id = (WORK / 'operation-id.txt').read_text()
    plan_id = (WORK / 'plan-id.txt').read_text()
    before = private_status(operation_id)['operation']
    assert before['phase'] == 'blocked' and before['checkpoint'] == 'plan_reported'
    assert before['error'] == 'execution_not_available' and before['revision'] == 4
    assert before['mutation_started'] is False and before['operator']['start'] is None
    assert before['release_tag'] == PAIR['target_tag'] and before['plan_id'] == plan_id
    # Pre-Plan refusals and the real Plan share the operator's minute bucket
    # with reauthentication. Let that window expire before the next proof.
    time.sleep(65)
    csrf = client.csrf()
    valid = {'request_id': str(uuid4()), 'plan_id': plan_id}
    start = f'/operator/updates/{operation_id}/start'
    client.post_stage = 'reauthenticate_before_refusals'
    client.reauthenticate(csrf, client.post_stage)
    client.post_stage = 'post_refusals'
    cases = dict([
        client.refusal('stale_plan', start, 409,
                       body={**valid, 'plan_id': '0' * 64}, csrf=csrf, reason='stale_plan'),
        client.refusal('forbidden_start_command', start, 422,
                       body={**valid, 'command': 'php artisan migrate'}, csrf=csrf),
        client.refusal('forbidden_start_path', start, 422,
                       body={**valid, 'path': '/etc/shadow'}, csrf=csrf),
        client.refusal('forbidden_start_image', start, 422,
                       body={**valid, 'image': 'ghcr.io/example/other:latest'}, csrf=csrf),
        client.refusal('forbidden_start_force', start, 422,
                       body={**valid, 'force': True}, csrf=csrf),
        client.refusal('forbidden_start_actor', start, 422,
                       body={**valid, 'actor': {'id': 999999}}, csrf=csrf),
        client.refusal('missing_start_csrf', start, 419, body=valid),
        client.refusal('cross_operation_request_id', '/operator/updates/plan', 409,
                       body={'release_tag': PAIR['source_tag'],
                             'request_id': before['request_id']}, csrf=csrf,
                       reason='helper_refused:idempotency_conflict'),
    ])
    # The Start and Plan refusals also consume that bucket. Keep the role/MFA
    # and wrong-password probes in a fresh window so their statuses are real
    # authorization results rather than a throttle response.
    time.sleep(65)
    client.post_stage = 'role_off'
    policy('role_off')
    try:
        name, result = client.refusal('wrong_role', start, 403,
                                      body=valid, csrf=csrf)
        cases[name] = result
    finally:
        client.post_stage = 'role_on'
        policy('role_on')
    client.post_stage = 'mfa_on'
    policy('mfa_on')
    try:
        name, result = client.refusal('mfa_required', start, 302,
                                      body=valid, csrf=csrf, redirect='/dashboard/profile')
        cases[name] = result
    finally:
        client.post_stage = 'mfa_off'
        policy('mfa_off')
    name, result = client.refusal('wrong_password', '/operator/updates/reauthenticate',
                                  422, body={'current_password': 'wrong-' + secrets.token_hex(16)},
                                  csrf=csrf)
    cases[name] = result
    name, result = client.refusal('proof_cleared', start, 428, body=valid,
                                  csrf=csrf, reason='reauthentication_required')
    cases[name] = result
    # Keep the next legitimate proof outside the five-per-minute route limit.
    time.sleep(65)
    client.post_stage = 'reauthenticate_before_expiry'
    client.reauthenticate(csrf, client.post_stage)
    started = time.monotonic()
    time.sleep(301)
    elapsed = int(time.monotonic() - started)
    assert elapsed >= 301
    name, result = client.refusal('naturally_expired_reauthentication', start, 428,
                                  body=valid, csrf=csrf, reason='reauthentication_required')
    cases[name] = result
    client.post_stage = 'post_final_state'
    after = private_status(operation_id)['operation']
    assert after == before and after['operator']['start'] is None
    operation_fields = ('operation_id', 'request_id', 'release_tag', 'phase',
                        'checkpoint', 'revision', 'error', 'mutation_started',
                        'source', 'target', 'plan_id')
    client.post_stage = 'post_receipt'
    save('m14-operator-refusals.json', {
        'schema': 1, 'operation_id': operation_id, 'plan_id': plan_id,
        'phase': after['phase'], 'checkpoint': after['checkpoint'],
        'revision': after['revision'], 'mutation_started': False,
        'operation_unchanged': True, 'natural_expiry_seconds': elapsed,
        'pre_start_operation': {key: after[key] for key in operation_fields},
        'cases': cases,
    })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('pre_plan', 'post_plan'))
    parser.add_argument('--base', required=True)
    args = parser.parse_args()
    client = Client(args.base)
    if args.mode == 'pre_plan':
        pre_plan(client)
    else:
        post_plan(client)
    print('M14 operator refusals verified; raw HTTP responses remained in the guest.')


if __name__ == '__main__':
    main()
