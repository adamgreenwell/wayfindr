"""Fixed public labels for a failed M14 operator HTTP refusal."""

EXPECTED = {
    'source_state': None,
    'csrf': 200,
    'guest_status': 401,
    'no_reauthentication': 428,
    'missing_csrf': 419,
    'wrong_password': 422,
    'forbidden_plan_field': 422,
    'forbidden_actor': 422,
    'final_state': None,
    'receipt': None,
    'post_state': None,
    'reauthenticate_before_refusals': 200,
    'post_refusals': None,
    'stale_plan': 409,
    'forbidden_start_command': 422,
    'forbidden_start_path': 422,
    'forbidden_start_image': 422,
    'forbidden_start_force': 422,
    'forbidden_start_actor': 422,
    'missing_start_csrf': 419,
    'cross_operation_request_id': 409,
    'role_off': None,
    'wrong_role': 403,
    'role_on': None,
    'mfa_on': None,
    'mfa_required': 302,
    'mfa_off': None,
    'proof_cleared': 428,
    'reauthenticate_before_expiry': 200,
    'naturally_expired_reauthentication': 428,
    'post_final_state': None,
    'post_receipt': None,
}
CHECKS = frozenset({'setup', 'transport', 'status', 'body', 'reason',
                    'redirect', 'redaction', 'cache'})
CSRF_PHASES = frozenset({'request', 'open', 'read', 'cookie_save',
                         'cookie_mode', 'body_limit', 'token_parse'})
CSRF_EXCEPTIONS = frozenset({'AssertionError', 'AttributeError',
                             'FileNotFoundError', 'OSError', 'PermissionError',
                             'RuntimeError', 'TypeError', 'ValueError'})


def marker(case, check, actual=None):
    """Drop all raw HTTP/body data, including unexpected status shapes."""
    if case not in EXPECTED or check not in CHECKS:
        raise ValueError('invalid M14 diagnostic code')
    expected = EXPECTED[case]
    expected_code = 'none' if expected is None else str(expected)
    actual_code = ('none' if actual is None else str(actual)
                   if type(actual) is int and 100 <= actual <= 599 else 'other')
    return (f'M14_HTTP_DIAG case={case} check={check} '
            f'expected={expected_code} actual={actual_code}')


def csrf_setup_marker(phase, failure):
    """Expose only fixed request phase and exception class labels."""
    safe_phase = phase if isinstance(phase, str) and phase in CSRF_PHASES else 'other'
    name = type(failure).__name__
    safe_name = name if name in CSRF_EXCEPTIONS else 'Other'
    return f'M14_CSRF_SETUP phase={safe_phase} exception={safe_name}'
