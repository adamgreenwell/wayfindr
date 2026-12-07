"""Reject private detail in the actual M14 HTTP refusal bodies."""

import json
import re


MAX_BODY = 4096
PRIVATE_DETAIL = re.compile(
    r'(?i)(?:traceback|stack\s*trace|exception|sqlstate|<script|'
    r'-----begin\s+.*private key|base64:|app_key|'
    r'/(?:app|etc|opt|root|run|usr|var)/|[A-Za-z]:\\)'
)
REASON = re.compile(r'[a-z_:.]+\Z')
FIELD = re.compile(r'[a-z_]+\Z')


def _pairs(items):
    value = {}
    for key, item in items:
        assert key not in value
        value[key] = item
    return value


def _safe_text(value):
    assert type(value) is str and 0 < len(value) <= 400
    assert '\n' not in value and '\r' not in value
    assert PRIVATE_DETAIL.search(value) is None


def audit_body(raw: bytes, content_type: str, *, redirect: bool = False,
               allow_empty_message: bool = False):
    """Return a bounded JSON refusal or accept one fixed-route redirect body."""
    assert type(raw) is bytes and len(raw) <= MAX_BODY
    text = raw.decode('utf-8', errors='strict')
    assert PRIVATE_DETAIL.search(text) is None
    if redirect:
        assert content_type == 'text/html' or raw == b''
        return None

    assert content_type == 'application/json'
    value = json.loads(text, object_pairs_hook=_pairs)
    assert type(value) is dict and value
    if allow_empty_message and value == {'message': ''}:
        return value
    assert set(value) <= {'schema', 'reason', 'message', 'errors'}
    if 'schema' in value:
        assert type(value['schema']) is int and value['schema'] == 1
    if 'reason' in value:
        assert type(value['reason']) is str and REASON.fullmatch(value['reason'])
    if 'message' in value:
        _safe_text(value['message'])
    if 'errors' in value:
        errors = value['errors']
        assert type(errors) is dict and 0 < len(errors) <= 3
        for field, messages in errors.items():
            assert type(field) is str and FIELD.fullmatch(field)
            assert type(messages) is list and 0 < len(messages) <= 3
            for message in messages:
                _safe_text(message)
    return value
