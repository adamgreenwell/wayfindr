#!/usr/bin/env python3
"""Classify an unexpected M05 pull terminal state without printing helper data."""

import json
import sys


ALLOWED = {
    'phase': {'recovery_required', 'succeeded', 'cancelled', 'rejected', 'blocked', 'failed_safe'},
    'checkpoint': {'accepted', 'prepare_started', 'plan_reported', 'protection_started',
                   'fenced', 'drained', 'backup_verified', 'services_resumed',
                   'protection_released', 'apply_started', 'target_download_intent',
                   'target_verified', 'data_protected', 'migration_intent',
                   'migrations_verified', 'target_restart_intent',
                   'target_services_started', 'runtime_verified',
                   'configuration_commit_intent', 'configuration_committed',
                   'apply_release_intent', 'serving_verified',
                   'previous_serving_verified'},
    'error': {'none', 'apply_unavailable', 'apply_failed', 'apply_timeout',
              'download_failed', 'artifact_invalid', 'artifact_verification_failed',
              'platform_mismatch', 'migration_failed', 'migration_ambiguous',
              'runtime_verification_failed', 'origin_verification_failed',
              'configuration_commit_failed', 'protection_unavailable',
              'protection_failed', 'protection_timeout', 'drain_timeout',
              'backup_failed', 'backup_invalid', 'custody_failed',
              'source_changed', 'writer_unverified', 'configuration_changed',
              'prerequisites_unmet', 'recovery_required', 'maintenance_present',
              'protection_verified', 'cancel_requested', 'cancelled'},
    'apply': {'none', 'downloading', 'protecting', 'applying', 'restarting',
              'verifying', 'fallback', 'recovery_required'},
    'protection': {'none', 'fencing', 'draining', 'backing_up', 'captured',
                   'retained', 'resuming', 'verified', 'recovery_required'},
    'mutation': {'true', 'false'},
    'hold': {'none', 'true', 'false'},
}


def fixed(name, value):
    if value is None:
        value = 'none'
    elif value is True:
        value = 'true'
    elif value is False:
        value = 'false'
    return value if isinstance(value, str) and value in ALLOWED[name] else 'other'


def classify(value):
    operation = value.get('operation') if isinstance(value, dict) else None
    operation = operation if isinstance(operation, dict) else {}
    apply = operation.get('apply')
    apply = apply if isinstance(apply, dict) else {}
    protection = operation.get('protection')
    protection = protection if isinstance(protection, dict) else {}
    fields = {
        'phase': operation.get('phase'),
        'checkpoint': operation.get('checkpoint'),
        'error': operation.get('error'),
        'apply': apply.get('phase'),
        'protection': protection.get('phase'),
        'mutation': operation.get('mutation_started'),
        'hold': protection.get('hold_owned'),
    }
    return 'M05_PULL_TERMINAL ' + ' '.join(
        f'{name}={fixed(name, field)}' for name, field in fields.items())


if __name__ == '__main__':
    try:
        status = json.load(sys.stdin)
    except (OSError, ValueError):
        status = {}
    print(classify(status))
