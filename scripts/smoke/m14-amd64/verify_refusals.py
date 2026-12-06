"""Validate bounded M14 receipts before constructing two schema-2 cells."""

import json
from pathlib import Path
import re
from datetime import datetime, timezone


HEX = re.compile(r'[0-9a-f]{64}\Z')
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z')
HTTP_PRE = {
    'guest_status': (401, None),
    'no_reauthentication': (428, 'reauthentication_required'),
    'missing_csrf': (419, None),
    'wrong_password': (422, None),
    'forbidden_plan_field': (422, None),
    'forbidden_actor': (422, None),
}
HTTP_POST = {
    'stale_plan': (409, 'stale_plan'),
    'forbidden_start_command': (422, None),
    'forbidden_start_path': (422, None),
    'forbidden_start_image': (422, None),
    'forbidden_start_force': (422, None),
    'forbidden_start_actor': (422, None),
    'missing_start_csrf': (419, None),
    'cross_operation_request_id': (409, 'helper_refused:idempotency_conflict'),
    'wrong_role': (403, None),
    'mfa_required': (302, None),
    'wrong_password': (422, None),
    'proof_cleared': (428, 'reauthentication_required'),
    'naturally_expired_reauthentication': (428, 'reauthentication_required'),
}
SOCKET_CASES = {
    'protocol_version': 'protocol_unsupported',
    'installation_identity': 'installation_mismatch',
    'expired_nonce': 'request_expired',
    'malformed_nonce': 'request_invalid',
    'replayed_nonce': 'replay_detected',
    'wrong_credential': 'authentication_failed',
    'invalid_mac': 'authentication_failed',
    'wrong_peer_uid': 'authentication_failed',
    'root_only_action_from_client_uid': 'authentication_failed',
    'forbidden_command': 'request_invalid',
    'forbidden_path': 'request_invalid',
    'forbidden_image': 'request_invalid',
}
BUNDLE = '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'
ROLES = {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}


def _check_http(cases, expected):
    assert isinstance(cases, dict) and set(cases) == set(expected)
    for name, (status, reason) in expected.items():
        item = cases[name]
        assert set(item) == ({'status', 'reason', 'public_body_sha256',
                             'public_body_redacted', 'redirect_path'} if name == 'mfa_required'
                            else {'status', 'reason', 'public_body_sha256', 'public_body_redacted'})
        assert item['status'] == status and item['reason'] == reason
        assert item['public_body_redacted'] is True and HEX.fullmatch(item['public_body_sha256'])
        if name == 'mfa_required':
            assert item['redirect_path'] == '/dashboard/profile'


def _read(root, name):
    return json.loads((root / name).read_text())


def _check_browsers(browsers):
    assert len(browsers) == 2
    for stage, browser in zip(('before_start', 'updated_source'), browsers):
        assert browser['schema'] == 1 and browser['stage'] == stage
        assert datetime.fromisoformat(browser['observed_at_utc'].replace('Z', '+00:00')).tzinfo == timezone.utc
        assert all(browser[key] is True for key in ('authenticated_session',
                   'own_private_channel_authorized', 'foreign_channel_refused',
                   'foreign_conversation_exists', 'distinct_accounts', 'public_body_redacted'))
        assert browser['foreign_channel_status'] == 403
        for key in ('authorization_body_sha256', 'refusal_body_sha256',
                    'own_channel_sha256', 'foreign_channel_sha256'):
            assert HEX.fullmatch(browser[key])
        assert browser['own_channel_sha256'] != browser['foreign_channel_sha256']
    assert browsers[0]['own_channel_sha256'] == browsers[1]['own_channel_sha256']
    assert browsers[0]['foreign_channel_sha256'] == browsers[1]['foreign_channel_sha256']


def verify(root: Path, pair: dict, source_image: dict, projected: dict) -> dict:
    pre = _read(root, 'm14-operator-pre.json')
    http = _read(root, 'm14-operator-refusals.json')
    socket = _read(root, 'm14-socket-refusals.json')
    final = _read(root, 'm14-final.json')
    upgrade = _read(root, 'helper-upgrade.json')
    roles_before = _read(root, 'source-roles-before.json')
    roles_after = _read(root, 'source-roles-after_fault.json')
    before = _read(root, 'native-before.json')
    fault = _read(root, 'native-after_fault.json')
    support = _read(root, 'support-loop-refused_source.json')
    wss = _read(root, 'refused-source-wss.json')
    browsers = [_read(root, f'm14-browser-auth-{stage}.json')
                for stage in ('before_start', 'updated_source')]

    assert pre['schema'] == 1 and pre['no_operation_dispatched'] is True
    _check_http(pre['cases'], HTTP_PRE)
    assert http['schema'] == 1 and http['operation_unchanged'] is True
    assert type(http['natural_expiry_seconds']) is int and http['natural_expiry_seconds'] >= 301
    _check_http(http['cases'], HTTP_POST)
    assert socket['schema'] == 1 and socket['operation_unchanged'] is True
    assert socket['root_status_authenticated'] is socket['client_status_authenticated'] is True
    assert socket['helper_version'] == '0.11.1' and socket['helper_protocol'] == 1
    assert socket['cases'] == SOCKET_CASES

    operation = http['pre_start_operation']
    assert set(operation) == {'operation_id', 'request_id', 'release_tag', 'phase',
                              'checkpoint', 'revision', 'error', 'mutation_started',
                              'source', 'target', 'plan_id'}
    assert UUID.fullmatch(operation['operation_id']) and UUID.fullmatch(operation['request_id'])
    assert HEX.fullmatch(operation['plan_id'])
    assert operation['phase'] == http['phase'] == socket['phase'] == 'blocked'
    assert operation['checkpoint'] == http['checkpoint'] == socket['checkpoint'] == 'plan_reported'
    assert operation['revision'] == http['revision'] == socket['revision'] == 4
    assert operation['error'] == 'execution_not_available'
    assert operation['mutation_started'] is http['mutation_started'] is socket['mutation_started'] is False
    assert operation['operation_id'] == http['operation_id'] == socket['operation_id']
    assert operation['plan_id'] == http['plan_id'] == socket['plan_id']
    assert operation['release_tag'] == pair['target_tag']
    assert operation['source'] == {'version': pair['source_tag'][1:], 'commit': pair['source_commit']}
    assert operation['target'] == {'tag': pair['target_tag'], 'version': pair['target_tag'][1:],
                                   'commit': pair['target_commit'], 'image_digest': pair['target_index']}

    assert upgrade['schema'] == 1 and upgrade['from_helper_version'] == '0.11.0'
    assert upgrade['helper_version'] == '0.11.1' and upgrade['protocol'] == 1
    assert upgrade['bundle_sha256'] == BUNDLE and upgrade['preserved'] is True
    assert upgrade['application_changed'] is False
    assert roles_before['stage'] == 'before' and roles_after['stage'] == 'after_fault'
    assert set(roles_before['roles']) == set(roles_after['roles']) == ROLES
    assert roles_before['roles'] == roles_after['roles'] == projected['source_role_ids']
    assert roles_before['source_local_image_id'] == roles_after['source_local_image_id'] == source_image['local_image_id']
    assert len(set(roles_before['roles'].values())) == 5
    assert all(HEX.fullmatch(cid) for cid in roles_before['roles'].values())

    assert before['machine_id'] == fault['machine_id'] and before['boot_id'] == fault['boot_id']
    assert before['app_snapshot']['run_id'] == fault['app_snapshot']['run_id']
    assert before['app_snapshot']['all_nine_verified'] is fault['app_snapshot']['all_nine_verified'] is True
    assert len(before['app_snapshot']['invariants']) == 9
    assert before['app_snapshot']['invariants'] == fault['app_snapshot']['invariants']
    assert before['host_leaf_der_sha256'] == fault['host_leaf_der_sha256']
    assert before['app_snapshot']['observed_at_utc'] < fault['app_snapshot']['observed_at_utc']
    assert support['stage'] == 'refused_source' and support['passed'] is True
    assert support['expected_version'] == pair['source_tag']
    assert wss['stage'] == 'refused_source'
    assert all(wss[key] is True for key in ('configured_wss', 'private_subscription_authenticated',
                                           'published_nonce_received', 'peer_verification'))
    _check_browsers(browsers)

    assert final['schema'] == 1 and final['operation_id'] == operation['operation_id']
    assert final['plan_id'] == operation['plan_id'] and final['helper_version'] == '0.11.1'
    assert projected['operation']['operation_id'] == final['operation_id']
    assert projected['operation']['plan_id'] == final['plan_id']
    assert final['phase'] == 'succeeded' and final['checkpoint'] == 'serving_verified'
    assert final['one_authenticated_start'] is final['same_operator_actor'] is True
    assert final['no_cancel'] is final['active_operation_cleared'] is True
    assert final['revision'] == projected['operation']['revision']
    assert set(final['required_event_counts']) == {'operation_accepted', 'plan_reported',
        'operator_started', 'apply_started', 'backup_verified', 'migration_intent',
        'migrations_verified', 'serving_verified'}
    assert all(count == 1 for count in final['required_event_counts'].values())

    return {'operation': operation, 'before': before, 'fault': fault,
            'http_request_count': len(pre['cases']) + len(http['cases']),
            'socket_request_count': len(socket['cases']) + 2}
