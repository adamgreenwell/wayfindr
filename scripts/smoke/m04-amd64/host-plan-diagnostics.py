#!/usr/bin/env python3
"""Project only fixed failure codes from an existing private host PHP Plan."""

import json
from pathlib import Path
import sys


MAX_BODY = 2_000_000
EXIT_CODES = {'0', '1', '2', '78', '126', '127'}
STATUSES = {'blocked', 'failed', 'identity_conflict', 'identity_unknown',
            'downgrade_refused', 'requirements_outstanding', 'up_to_date',
            'update_available'}
REASONS = {'assessment_failed', 'asset_integrity_mismatch',
           'history_coverage_unverifiable', 'identity_mismatch',
           'malformed_digest', 'malformed_history', 'malformed_manifest',
           'malformed_release', 'metadata_forbidden', 'metadata_http_error',
           'metadata_missing', 'metadata_rate_limited', 'metadata_too_large',
           'metadata_unavailable'}


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate_json_key')
        value[key] = item
    return value


def receipt_status(path):
    try:
        with path.open('rb') as source:
            raw = source.read(MAX_BODY + 1)
        if len(raw) <= MAX_BODY:
            receipt = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)
            if (type(receipt) is dict and type(receipt.get('schema')) is int
                    and receipt['schema'] == 1 and type(receipt.get('status')) is str
                    and receipt['status'] in STATUSES):
                return receipt
    except (OSError, ValueError, RecursionError):
        pass
    return None


def diagnostic(path, code):
    receipt = receipt_status(path)
    status = receipt['status'] if receipt is not None else 'unknown'
    stage = ('command_exit' if code not in ('0', '78') else
             'receipt_shape' if receipt is None else 'plan_contract')
    reason = 'none'
    if status == 'failed':
        candidate = receipt.get('reason')
        reason = (candidate if set(receipt) == {'schema', 'status', 'reason'}
                  and type(candidate) is str and candidate in REASONS else 'other')
    exit_code = code if code in EXIT_CODES else 'other'
    return f'M04_HOST_PLAN_DIAG stage={stage} exit={exit_code} status={status} reason={reason}'


if __name__ == '__main__':
    print(diagnostic(Path(sys.argv[1]), sys.argv[2]))
