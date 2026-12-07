#!/usr/bin/env python3
"""Expose only fixed helper status codes for an unexpected M06 clean terminal."""

import json
import sys


# These are the public status codes of the published v1.7.0 helper (0.11.0).
# Unknown values, operation identifiers, and the rest of the status stay private.
PHASES = {'failed_safe', 'recovery_required', 'cancelled'}
CHECKPOINTS = {
    'accepted', 'prepare_started', 'plan_reported', 'protection_started',
    'fenced', 'drained', 'backup_verified', 'services_resumed',
    'protection_released', 'apply_started', 'target_download_intent',
    'target_verified', 'data_protected', 'migration_intent',
    'migrations_verified', 'target_restart_intent', 'target_services_started',
    'runtime_verified', 'configuration_commit_intent', 'configuration_committed',
    'apply_release_intent', 'serving_verified', 'previous_serving_verified',
}
ERRORS = {
    'apply_unavailable', 'apply_failed', 'apply_timeout', 'download_failed',
    'artifact_invalid', 'artifact_verification_failed', 'platform_mismatch',
    'migration_failed', 'migration_ambiguous', 'runtime_verification_failed',
    'origin_verification_failed', 'configuration_commit_failed',
    'protection_unavailable', 'protection_failed', 'protection_timeout',
    'drain_timeout', 'backup_failed', 'backup_invalid', 'custody_failed',
    'source_changed', 'writer_unverified', 'configuration_changed',
    'prerequisites_unmet', 'recovery_required', 'maintenance_present',
    'protection_verified', 'cancel_requested', 'cancelled',
}
APPLY_PHASES = {'downloading', 'protecting', 'applying', 'restarting',
                'verifying', 'fallback', 'recovery_required'}
PROTECTION_PHASES = {'fencing', 'draining', 'backing_up', 'captured',
                     'retained', 'resuming', 'verified', 'recovery_required'}


def fixed(value, allowed):
    if value is None:
        return 'none'
    if type(value) is bool:
        value = 'true' if value else 'false'
    return value if isinstance(value, str) and value in allowed else 'other'


def classify(status, expected_operation):
    operation = status.get('operation') if isinstance(status, dict) else None
    if (not isinstance(operation, dict)
            or not isinstance(expected_operation, str)
            or operation.get('operation_id') != expected_operation
            or type(status.get('schema')) is not int
            or status['schema'] != 1
            or status.get('helper_version') != '0.11.0'):
        return 'M06_CLEAN_TERMINAL unavailable'
    apply = operation.get('apply')
    apply = apply if isinstance(apply, dict) else {}
    protection = operation.get('protection')
    protection = protection if isinstance(protection, dict) else {}
    fields = (
        ('phase', operation.get('phase'), PHASES),
        ('checkpoint', operation.get('checkpoint'), CHECKPOINTS),
        ('error', operation.get('error'), ERRORS),
        ('apply', apply.get('phase'), APPLY_PHASES),
        ('apply_error', apply.get('error'), ERRORS),
        ('protection', protection.get('phase'), PROTECTION_PHASES),
        ('protection_error', protection.get('error'), ERRORS),
        ('mutation', operation.get('mutation_started'), {'true', 'false'}),
        ('hold', protection.get('hold_owned'), {'true', 'false'}),
    )
    return 'M06_CLEAN_TERMINAL ' + ' '.join(
        f'{name}={fixed(value, allowed)}' for name, value, allowed in fields)


if __name__ == '__main__':
    try:
        status = json.load(sys.stdin)
    except (OSError, RecursionError, ValueError):
        status = None
    expected = sys.argv[1] if len(sys.argv) == 2 else None
    print(classify(status, expected))
