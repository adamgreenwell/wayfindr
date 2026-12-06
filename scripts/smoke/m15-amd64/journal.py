#!/usr/bin/env python3
"""Bind an old helper's real Plan record across a supported helper upgrade.

The raw journal, operator session, and HTTP response stay in the guest. Only a
fixed, credential-free record summary is exported to the public receipt set.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import ssl
import subprocess
import time
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
OLD_WORK = PROOF / 'operator-old'
FIELDS = ('operation_id', 'request_id', 'plan_id', 'phase', 'checkpoint',
          'error', 'revision', 'mutation_started', 'record_sha256', 'authenticated',
          'observed_at')


def utc():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def canonical_uuid(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def digest(value):
    raw = (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()
    return hashlib.sha256(raw).hexdigest()


def summarize(root_status, http_operation, history, expected_id, expected_plan, helper_version):
    assert root_status['schema'] == 1 and root_status['helper_version'] == helper_version
    assert root_status['active_operation'] is None
    operation = root_status['operation']
    assert operation['operation_id'] == expected_id and canonical_uuid(expected_id)
    assert operation['plan_id'] == expected_plan and len(expected_plan) == 64
    assert operation['phase'] == 'blocked' and operation['checkpoint'] == 'plan_reported'
    assert operation['error'] == 'execution_not_available' and operation['mutation_started'] is False
    assert operation['operator']['start'] is None
    assert isinstance(operation['revision'], int) and operation['revision'] > 0
    assert canonical_uuid(operation['request_id'])
    assert history['schema'] == 1 and history['has_more'] is False
    assert len(history['operations']) == 1
    assert history['operations'][0] == operation
    assert isinstance(http_operation, dict)
    for key in ('operation_id', 'request_id', 'plan_id', 'phase', 'checkpoint',
                'error', 'revision', 'mutation_started'):
        assert http_operation[key] == operation[key], key
    return {
        'operation_id': expected_id,
        'request_id': operation['request_id'],
        'plan_id': expected_plan,
        'phase': 'blocked',
        'checkpoint': 'plan_reported',
        'error': 'execution_not_available',
        'revision': operation['revision'],
        'mutation_started': False,
        'record_sha256': digest(operation),
        'authenticated': True,
    }


def helper(action, operation_id=None):
    command = ['/usr/local/bin/wayfindr-updater', action]
    if operation_id is not None:
        command.extend(('--operation', operation_id))
    command.append('--json')
    raw = subprocess.check_output(command, text=True, stderr=subprocess.DEVNULL)
    return json.loads(raw)


def authenticated_operation(base, operation_id):
    assert base.startswith('https://') and base.endswith(':8443')
    cookies_file = OLD_WORK / 'cookies.txt'
    assert cookies_file.is_file() and not cookies_file.stat().st_mode & 0o077
    cookies = http.cookiejar.MozillaCookieJar(str(cookies_file))
    cookies.load(ignore_discard=True, ignore_expires=True)
    opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies),
                          HTTPSHandler(context=ssl.create_default_context()))
    url = base + '/operator/updates/status?' + urlencode({'operation_id': operation_id})
    with opener.open(Request(url, headers={'Accept': 'application/json'}), timeout=20) as response:
        assert response.status == 200
        payload = json.loads(response.read())
    return payload['snapshot']['operation']


def write_new(path, value):
    assert set(value) == set(FIELDS)
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        output.write(raw)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('before', 'after'))
    parser.add_argument('--base', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    assert OLD_WORK.is_dir() and not OLD_WORK.stat().st_mode & 0o077
    operation_id = (OLD_WORK / 'operation-id.txt').read_text()
    plan_id = (OLD_WORK / 'plan-id.txt').read_text()
    expected_version = '0.11.0' if args.stage == 'before' else '0.11.1'
    record = summarize(helper('status', operation_id),
                       authenticated_operation(args.base, operation_id),
                       helper('history'), operation_id, plan_id, expected_version)
    if args.stage == 'after':
        old = json.loads((PROOF / 'm15-old-journal-before.json').read_text())
        upgrade = json.loads((PROOF / 'm15-upgrade-complete.json').read_text())
        assert {key: value for key, value in old.items() if key != 'observed_at'} == record
        assert old['observed_at'] < upgrade['observed_at']
        for _ in range(30):
            if utc() > upgrade['observed_at']:
                break
            time.sleep(0.1)
        else:
            raise RuntimeError('post_upgrade_clock_unavailable')
    record['observed_at'] = utc()
    if args.stage == 'after':
        assert upgrade['observed_at'] < record['observed_at']
    write_new(PROOF / ('m15-old-journal-' + args.stage + '.json'), record)
    print(json.dumps({'old_journal_readable': True, 'stage': args.stage}, sort_keys=True))


if __name__ == '__main__':
    main()
