#!/usr/bin/env python3
"""Prove a real operator session can authorize its private channel."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import subprocess

from response_audit import audit_body


ROOT = Path('/root/m14-amd64')
PROOF = Path('/var/tmp/wayfindr-m01-proof')
spec = importlib.util.spec_from_file_location('m14_operator_probe', ROOT / 'operator-probe.py')
operator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operator)


def channel():
    result = subprocess.run(['docker', 'exec', '-w', '/app/apps/server',
                             'wayfindr-self-hosting-web-1', 'php', '/tmp/m14-policy.php', 'channel'],
                            check=True, capture_output=True, text=True, timeout=30)
    value = json.loads(result.stdout)
    assert value['schema'] == 1
    assert re.fullmatch(r'private-conversations\.M01-[A-F0-9]{10}', value['channel'])
    assert re.fullmatch(r'private-conversations\.M14-[A-F0-9]{10}', value['foreign_channel'])
    assert value['foreign_conversation_exists'] is True and value['distinct_accounts'] is True
    assert value['channel'] != value['foreign_channel']
    return value['channel'], value['foreign_channel']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('before_start', 'updated_source'))
    parser.add_argument('--base', required=True)
    args = parser.parse_args()
    client = operator.Client(args.base)
    csrf = client.csrf()
    name, foreign = channel()
    socket_id = f'{secrets.randbelow(900000) + 100000}.{secrets.randbelow(900000) + 100000}'
    valid = {'socket_id': socket_id, 'channel_name': name}
    status, _, raw = client.call('/broadcasting/auth', valid, csrf)
    assert status == 200 and len(raw) < 4096
    value = json.loads(raw)
    assert set(value) == {'auth'} and re.fullmatch(r'[A-Za-z0-9_-]+:[0-9a-f]{64}', value['auth'])
    status, headers, refused = client.call('/broadcasting/auth',
                                     {**valid, 'channel_name': foreign}, csrf)
    assert status == 403 and len(refused) < 4096
    # Laravel's broadcaster raises an access-denied exception with no message
    # when the conversation channel policy refuses this existing foreign channel.
    audit_body(refused, headers.get_content_type(), allow_empty_message=True)
    secrets_to_check = [client.password, csrf, *(cookie.value for cookie in client.cookies)]
    assert not any(secret and secret.encode() in raw + refused for secret in secrets_to_check)
    receipt = {'schema': 1, 'stage': args.stage, 'authenticated_session': True,
               'observed_at_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
               'own_private_channel_authorized': True, 'foreign_channel_refused': True,
               'foreign_conversation_exists': True, 'distinct_accounts': True,
               'foreign_channel_status': status,
               'own_channel_sha256': hashlib.sha256(name.encode()).hexdigest(),
               'foreign_channel_sha256': hashlib.sha256(foreign.encode()).hexdigest(),
               'authorization_body_sha256': hashlib.sha256(raw).hexdigest(),
               'refusal_body_sha256': hashlib.sha256(refused).hexdigest(),
               'public_body_redacted': True}
    path = PROOF / f'm14-browser-auth-{args.stage}.json'
    assert not path.exists()
    path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)
    print('M14 user-session channel authorization and refusal verified.')


if __name__ == '__main__':
    main()
