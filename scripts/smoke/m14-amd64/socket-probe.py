#!/usr/bin/env python3
"""Send signed M14 refusals to the published helper's real Unix socket."""

import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
SOURCE = Path('/root/wayfindr-target-distribution/scripts/self-host/updater.py')
SOCKET = '/run/wayfindr-updater/updater.sock'
SEND_AS_UID = r'''
import socket,sys
s=socket.socket(socket.AF_UNIX)
s.settimeout(5)
s.connect("/run/wayfindr-updater/updater.sock")
s.sendall(sys.stdin.buffer.read())
raw=bytearray()
while not raw.endswith(b"\n"):
    part=s.recv(4096)
    if not part or len(raw)+len(part)>1048576:
        raise RuntimeError("socket_response_invalid")
    raw.extend(part)
sys.stdout.buffer.write(raw)
'''


def load_helper():
    assert SOURCE.is_file()
    spec = importlib.util.spec_from_file_location('m14_published_helper', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.VERSION == '0.11.1' and module.PROTOCOL == 1
    return module


def send(wire, uid=0):
    if uid == 0:
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(5)
            connection.connect(SOCKET)
            connection.sendall(wire)
            raw = bytearray()
            while not raw.endswith(b'\n'):
                part = connection.recv(4096)
                if not part or len(raw) + len(part) > 1_048_576:
                    raise RuntimeError('socket_response_invalid')
                raw.extend(part)
            return bytes(raw)

    assert uid in {1000, 65534}

    def drop():
        os.setgroups([1000])
        os.setgid(1000)
        os.setuid(uid)

    result = subprocess.run([sys.executable, '-c', SEND_AS_UID], input=wire,
                            capture_output=True, timeout=10, preexec_fn=drop, check=True)
    assert len(result.stdout) <= 1_048_576 and result.stdout.endswith(b'\n')
    return result.stdout


def payload(config, **changes):
    value = {'protocol': 1, 'installation_id': config.installation_id,
             'nonce': uuid.uuid4().hex, 'issued_at': int(time.time()),
             'action': 'status', 'operation_id': OPERATION}
    value.update(changes)
    return value


def answer(helper, config, request, *, uid=0, token=None, bad_mac=False):
    wire = helper.envelope(request, config.token if token is None else token, 'request')
    if bad_mac:
        object_wire = json.loads(wire)
        mac = object_wire['mac']
        object_wire['mac'] = ('0' if mac[0] != '0' else '1') + mac[1:]
        wire = json.dumps(object_wire, separators=(',', ':')).encode() + b'\n'
    raw = send(wire, uid)
    untrusted = json.loads(raw)
    if set(untrusted) == {'error'}:
        assert untrusted['error'] == 'authentication_failed'
        return {'error': untrusted['error']}
    response = helper.unpack_envelope(raw, config.token, 'response')
    assert response['protocol'] == 1 and response['installation_id'] == config.installation_id
    assert response['nonce'] == request['nonce']
    return response


def expect(helper, config, name, reason, request=None, **options):
    result = answer(helper, config, request or payload(config), **options)
    assert result.get('error') == reason and result.get('ok') is not True, (name, result.get('error'))
    return name, reason


if __name__ == '__main__':
    assert os.geteuid() == 0
    OPERATION = (PROOF / 'operator/operation-id.txt').read_text()
    PLAN = (PROOF / 'operator/plan-id.txt').read_text()
    helper = load_helper()
    config = helper.Configuration.load()
    assert config.value['client_uid'] == config.value['client_gid'] == 1000
    before = json.loads(subprocess.check_output(
        ['/usr/local/bin/wayfindr-updater', 'status', '--operation', OPERATION, '--json'],
        text=True, stderr=subprocess.DEVNULL))['operation']
    assert before['phase'] == 'blocked' and before['checkpoint'] == 'plan_reported'
    assert before['plan_id'] == PLAN and before['mutation_started'] is False
    root_status = answer(helper, config, payload(config))
    client_status = answer(helper, config, payload(config), uid=1000)
    assert root_status['ok'] is client_status['ok'] is True
    assert root_status['result']['operation'] == client_status['result']['operation'] == before

    replay = payload(config)
    first = answer(helper, config, replay)
    assert first['ok'] is True
    cases = dict([
        expect(helper, config, 'protocol_version', 'protocol_unsupported',
               payload(config, protocol=2)),
        expect(helper, config, 'installation_identity', 'installation_mismatch',
               payload(config, installation_id=str(uuid.uuid4()))),
        expect(helper, config, 'expired_nonce', 'request_expired',
               payload(config, issued_at=int(time.time()) - 31)),
        expect(helper, config, 'malformed_nonce', 'request_invalid',
               payload(config, nonce='not-a-nonce')),
        expect(helper, config, 'replayed_nonce', 'replay_detected', replay),
        expect(helper, config, 'wrong_credential', 'authentication_failed',
               token='0' * 64 if config.token != '0' * 64 else '1' * 64),
        expect(helper, config, 'invalid_mac', 'authentication_failed', bad_mac=True),
        expect(helper, config, 'wrong_peer_uid', 'authentication_failed', uid=65534),
        expect(helper, config, 'root_only_action_from_client_uid', 'authentication_failed',
               payload(config, action='protect'), uid=1000),
        expect(helper, config, 'forbidden_command', 'request_invalid',
               payload(config, command='php artisan migrate')),
        expect(helper, config, 'forbidden_path', 'request_invalid',
               payload(config, path='/etc/shadow')),
        expect(helper, config, 'forbidden_image', 'request_invalid',
               payload(config, image='ghcr.io/example/other:latest')),
    ])
    after = json.loads(subprocess.check_output(
        ['/usr/local/bin/wayfindr-updater', 'status', '--operation', OPERATION, '--json'],
        text=True, stderr=subprocess.DEVNULL))['operation']
    assert after == before and after['operator']['start'] is None
    receipt = {'schema': 1, 'operation_id': OPERATION, 'plan_id': PLAN,
               'helper_version': helper.VERSION, 'helper_protocol': helper.PROTOCOL,
               'root_status_authenticated': True, 'client_status_authenticated': True,
               'operation_unchanged': True, 'phase': after['phase'],
               'checkpoint': after['checkpoint'], 'revision': after['revision'],
               'mutation_started': False, 'cases': cases}
    path = PROOF / 'm14-socket-refusals.json'
    assert not path.exists()
    path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + '\n')
    path.chmod(0o600)
    print('M14 socket refusals verified; credentials and raw frames remained in the guest.')
