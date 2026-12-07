#!/usr/bin/env python3
"""Exercise M07 operator requests and verify their durable guest evidence."""

import argparse
from collections import Counter
import http.cookiejar
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
from uuid import uuid4

from authorization import ensure_recent, handoff_cookie


PROOF = Path('/var/tmp/wayfindr-m01-proof')
ARCHIVE_ROOT = Path('/var/lib/wayfindr-updater/protection')
PAIR = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())['patch']


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.csrf = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name') == 'csrf-token':
            self.csrf = attrs.get('content')


def save(path, value):
    assert not path.exists(), path.name
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)


def helper(action, operation=None):
    command = ['/usr/local/bin/wayfindr-updater', action]
    if operation is not None:
        command += ['--operation', operation]
    command += ['--json']
    return json.loads(subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL))


def counts(operation):
    return dict(Counter(event['code'] for event in operation['events']))


def assert_one_success(operation, expected_id, expected_plan):
    assert operation['operation_id'] == expected_id and operation['plan_id'] == expected_plan
    assert operation['phase'] == 'succeeded' and operation['checkpoint'] == 'serving_verified'
    assert operation['mutation_started'] is True
    assert operation['apply']['migration_started'] and operation['apply']['migration_verified']
    assert operation['protection']['custody_verified'] is True
    events = counts(operation)
    for code in ('operation_accepted', 'operator_started', 'backup_verified',
                 'migration_intent', 'migrations_verified', 'succeeded'):
        assert events.get(code) == 1, (code, events.get(code))
    return events


def final_requests(work, kind, *, replay_start=None):
    stage = 'inputs'
    try:
        operation_id = (work / 'operation-id.txt').read_text()
        plan_id = (work / 'plan-id.txt').read_text()

        stage = 'initial_status'
        before = helper('status', operation_id)
        operation = before['operation']
        assert operation['operation_id'] == operation_id and operation['plan_id'] == plan_id

        code = None
        if kind == 'duplicate':
            stage = 'start_replay'
            request_id = (work / 'start-request-id.txt').read_text()
            code, replay = replay_start('/operator/updates/' + operation_id + '/start',
                                        {'plan_id': plan_id, 'request_id': request_id})
            assert code == 202 and replay['snapshot']['operation']['operation_id'] == operation_id
            assert replay['snapshot']['operation']['plan_id'] == plan_id

        stage = 'terminal_status'
        after = helper('status', operation_id)
        stage = 'terminal_proof'
        assert after['active_operation'] is None
        events = assert_one_success(after['operation'], operation_id, plan_id)
        if kind == 'duplicate':
            assert after['operation']['operator']['start']['request_id'] == request_id
            assert after['operation']['revision'] == operation['revision']
            assert after['operation']['events'] == operation['events']

        stage = 'history'
        history = helper('history')
        expected_count = 2 if kind == 'duplicate' else 1
        assert len(history['operations']) == expected_count and not history['has_more']
        assert {entry['operation_id'] for entry in history['operations']} == (
            {operation_id, json.loads((PROOF / 'cancelled-request.json').read_text())['operation_id']}
            if kind == 'duplicate' else {operation_id})

        stage = 'archive'
        archives = list(ARCHIVE_ROOT.glob('*/archive.tar.gz'))
        assert len(archives) == 1 and archives[0].parent.name == operation_id

        stage = 'receipt'
        save(PROOF / 'operation-history.json', {'schema': 1,
            'kind': 'duplicate_requests' if kind == 'duplicate' else 'conflicting_operations',
            'operation_id': operation_id, 'plan_id': plan_id,
            'phase': 'succeeded', 'checkpoint': 'serving_verified',
            'mutation_started': True, 'event_counts': events,
            'history_count': expected_count, 'archive_count': 1,
            'start_replay_http': code, 'generation': after['generation']})
        print(json.dumps({'one_start_backup_and_migration': True,
                          'one_archive': True, 'history_count': expected_count}))
    except Exception:
        print(f'M07_FINAL_STAGE {stage}', file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('cancelled', 'replay_plan', 'arm_conflict', 'conflict', 'final'))
    parser.add_argument('--base', required=True)
    parser.add_argument('--kind', choices=('duplicate', 'conflict'), required=True)
    args = parser.parse_args()
    os.umask(0o077)
    assert args.base.startswith('https://') and args.base.endswith(':8443')
    assert (PROOF / 'native-before.json').exists()
    work = PROOF / ('operator-cancel' if args.action == 'cancelled' else 'operator')
    assert work.is_dir() and not work.stat().st_mode & 0o077
    if args.action == 'final' and args.kind == 'conflict':
        final_requests(work, args.kind)
        return
    cookies = http.cookiejar.MozillaCookieJar(str(work / 'cookies.txt'))
    cookies.load(ignore_discard=True, ignore_expires=True)
    opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies),
                          HTTPSHandler(context=ssl.create_default_context()))

    def call(path, body=None):
        headers = {'Accept': 'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
            body = json.dumps(body).encode()
        response = opener.open(Request(args.base + path, data=body, headers=headers), timeout=30)
        with response:
            result = response.status, json.loads(response.read())
        cookies.save(ignore_discard=True, ignore_expires=True)
        (work / 'cookies.txt').chmod(0o600)
        return result

    def csrf():
        with opener.open(Request(args.base + '/operator/updates/console',
                                 headers={'Accept': 'text/html'}), timeout=30) as response:
            html = response.read().decode()
        fields = Fields()
        fields.feed(html)
        assert fields.csrf
        return fields.csrf

    def post(path, body, token):
        headers = {'Accept': 'application/json', 'Content-Type': 'application/json',
                   'X-CSRF-TOKEN': token}
        try:
            with opener.open(Request(args.base + path, data=json.dumps(body).encode(),
                                     headers=headers), timeout=30) as response:
                result = response.status, json.loads(response.read())
        except HTTPError as error:
            with error:
                return error.code, json.loads(error.read())
        cookies.save(ignore_discard=True, ignore_expires=True)
        (work / 'cookies.txt').chmod(0o600)
        return result

    if args.action == 'conflict':
        token = (work / 'conflict-csrf.txt').read_text()
    else:
        token = csrf()
        auth_marker = PROOF / 'operator/m07-authorization.json'

        def confirm():
            password = (work / 'password.txt').read_text()
            status, reauth = post('/operator/updates/reauthenticate',
                                  {'current_password': password}, token)
            assert status == 200 and reauth['reauthenticated'] is True
            return reauth['expires_at']

        if args.kind == 'duplicate':
            ensure_recent(auth_marker, confirm)
        else:
            confirm()

    if args.action == 'cancelled':
        assert args.kind == 'duplicate'
        prepare_id, start_id, cancel_id = (str(uuid4()) for _ in range(3))
        payload = {'release_tag': PAIR['target_tag'], 'request_id': prepare_id}
        first_code, first = post('/operator/updates/plan', payload, token)
        replay_code, replay = post('/operator/updates/plan', payload, token)
        assert first_code == replay_code == 202
        operation_id = first['snapshot']['operation']['operation_id']
        assert replay['snapshot']['operation']['operation_id'] == operation_id
        assert first['snapshot']['operation']['request_id'] == prepare_id
        for _ in range(150):
            _, current = call('/operator/updates/status?' + urlencode({'operation_id': operation_id}))
            operation = current['snapshot']['operation']
            if operation['checkpoint'] == 'plan_reported':
                break
            time.sleep(2)
        else:
            raise RuntimeError('cancelled_plan_unsettled')
        assert operation['phase'] == 'blocked' and operation['error'] == 'execution_not_available'
        _, review = call('/operator/updates/' + operation_id + '/review')
        plan_id = review['review']['plan_id']
        assert review['execution_available'] is True and review['review']['status'] == 'update_available'
        assert plan_id == operation['plan_id']
        action_path = '/operator/updates/' + operation_id
        start_code, started = post(action_path + '/start',
                                   {'plan_id': plan_id, 'request_id': start_id}, token)
        assert start_code == 202 and started['snapshot']['operation']['operation_id'] == operation_id
        cancel_payload = {'plan_id': plan_id, 'request_id': cancel_id}
        cancel_code, cancelled = post(action_path + '/cancel', cancel_payload, token)
        cancel_replay_code, cancel_replay = post(action_path + '/cancel', cancel_payload, token)
        assert cancel_code == cancel_replay_code == 202
        assert cancelled['snapshot']['operation']['operation_id'] == operation_id
        assert cancel_replay['snapshot']['operation']['operation_id'] == operation_id
        for _ in range(180):
            observed = helper('status', operation_id)
            operation = observed['operation']
            if operation['phase'] == 'cancelled':
                break
            if operation['phase'] in {'succeeded', 'failed_safe', 'recovery_required', 'rejected'}:
                raise RuntimeError('cancelled_operation_wrong_terminal')
            time.sleep(5)
        else:
            raise RuntimeError('cancelled_operation_unsettled')
        assert operation['checkpoint'] == 'previous_serving_verified'
        assert operation['mutation_started'] is False and observed['active_operation'] is None
        assert operation['operator']['cancel']['request_id'] == cancel_id
        assert operation['operator']['cancel']['state'] == 'completed'
        assert not (Path('/var/lib/wayfindr-updater/protection') / operation_id / 'archive.tar.gz').exists()
        event_counts = counts(operation)
        assert all(event_counts.get(code) == 1 for code in
                   ('operation_accepted', 'operator_started', 'cancel_requested', 'cancelled'))
        assert event_counts.get('backup_verified', 0) == event_counts.get('migration_intent', 0) == 0
        history = helper('history')
        assert not history['has_more'] and len(history['operations']) == 1
        assert history['operations'][0]['operation_id'] == operation_id
        receipt = {'schema': 1, 'kind': 'duplicate_requests', 'operation_id': operation_id,
                   'plan_id': plan_id, 'prepare_request_id': prepare_id,
                   'start_request_id': start_id, 'cancel_request_id': cancel_id,
                   'prepare_http': [first_code, replay_code],
                   'cancel_http': [cancel_code, cancel_replay_code],
                   'start_http': start_code, 'phase': operation['phase'],
                   'checkpoint': operation['checkpoint'], 'mutation_started': False,
                   'archive_created': False, 'event_counts': event_counts,
                   'history_count': 1, 'generation': observed['generation']}
        save(PROOF / 'cancelled-request.json', receipt)
        # Reuse this session's 300-second proof for the new Plan and Start.
        # The published server still checks it on every write. Another password
        # request here would exhaust the shared per-operator throttle bucket.
        handoff_cookie(work / 'cookies.txt', PROOF / 'operator/cookies.txt')
        print(json.dumps({'cancelled_before_mutation': True, 'stable_replay_identity': True}))
        return

    if args.action == 'final':
        final_requests(work, args.kind, replay_start=lambda path, body: post(path, body, token))
        return

    primary = work
    operation_id = (primary / 'operation-id.txt').read_text()
    plan_id = (primary / 'plan-id.txt').read_text()

    if args.action == 'conflict':
        assert args.kind == 'conflict'
        started = json.loads((primary / 'start-response.json').read_text())['snapshot']
        start_operation = started['operation']
        assert start_operation['operation_id'] == operation_id
        assert start_operation['plan_id'] == plan_id
        assert start_operation['mutation_started'] is False
        assert started['active_operation'] == operation_id
        conflict_id = str(uuid4())
        code, refusal = post('/operator/updates/plan',
                             {'release_tag': PAIR['target_tag'], 'request_id': conflict_id}, token)
        after = helper('status', operation_id)
        history = helper('history')
        operation = after['operation']
        assert code == 409 and refusal['reason'] == 'helper_refused:operation_busy'
        assert operation['operation_id'] == operation_id and operation['plan_id'] == plan_id
        assert operation['mutation_started'] is False
        assert after['active_operation'] == operation_id
        assert len(history['operations']) == 1 and not history['has_more']
        assert history['operations'][0]['operation_id'] == operation_id
        save(PROOF / 'conflict-refusal.json', {'schema': 1, 'kind': 'conflicting_operations',
            'http': code, 'reason': refusal['reason'], 'operation_id': operation_id,
            'plan_id': plan_id, 'original_request_id': operation['request_id'],
            'conflicting_request_id': conflict_id, 'phase_at_start': start_operation['phase'],
            'phase_after_refusal': operation['phase'], 'checkpoint_after_refusal': operation['checkpoint'],
            'mutation_started': False, 'active_operation_preserved': True,
            'history_count': 1,
            'generation': after['generation']})
        print(json.dumps({'conflict_refused': True, 'original_operation_preserved': True}))
        return

    before = helper('status', operation_id)
    operation = before['operation']
    assert operation['operation_id'] == operation_id and operation['plan_id'] == plan_id

    if args.action == 'arm_conflict':
        assert args.kind == 'conflict'
        assert operation['phase'] == 'blocked' and operation['checkpoint'] == 'plan_reported'
        assert before['active_operation'] is None
        assert operation['mutation_started'] is False
        path = work / 'conflict-csrf.txt'
        assert not path.exists()
        path.write_text(token)
        path.chmod(0o600)
        print(json.dumps({'conflict_authentication_ready': True}))
        return

    if args.action == 'replay_plan':
        assert args.kind == 'duplicate'
        initial = json.loads((primary / 'plan-initial.json').read_text())
        prepare_id = initial['operation']['request_id']
        code, replay = post('/operator/updates/plan',
                            {'release_tag': PAIR['target_tag'], 'request_id': prepare_id}, token)
        after = helper('status', operation_id)
        assert code == 202 and replay['snapshot']['operation']['operation_id'] == operation_id
        assert replay['snapshot']['operation']['plan_id'] == plan_id
        assert after['operation']['plan_id'] == plan_id
        assert after['operation']['revision'] == operation['revision']
        save(PROOF / 'plan-replay.json', {'schema': 1, 'kind': 'duplicate_requests',
            'http': code, 'operation_id': operation_id, 'plan_id': plan_id,
            'request_id': prepare_id, 'revision_unchanged': True})
        print(json.dumps({'plan_replayed': True, 'same_operation_and_plan': True}))
        return

    raise AssertionError('unexpected_m07_action')


if __name__ == '__main__':
    main()
