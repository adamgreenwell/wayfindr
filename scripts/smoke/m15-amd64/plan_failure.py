#!/usr/bin/env python3
"""Classify a failed M15 Plan while preserving its operation journal."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import plan_failure_custody as guard


PROOF = Path('/var/tmp/wayfindr-m01-proof')
OLD_RECEIPT = PROOF / 'm15-old-journal-after.json'
HELPER_RECEIPT = PROOF / 'm15-helper-provenance.json'
SOURCE_INDEX = 'sha256:c47f6b4e7b19fe803face94d41f6a0cbbf5cf68603261634d79c1cc82f63b7bf'
TARGET = 'v1.7.0'
OLD_HELPER_VERSION = '0.11.0'
OLD_PROBE_LINE = re.compile(r'M01_OLD_PLAN_PROBE ' + guard.PROBE_FIELD + r'\Z')


def old_custody():
    """Bind the pre-upgrade Plan record to its verified post-upgrade receipt."""
    receipt_bytes = OLD_RECEIPT.read_bytes()
    receipt = json.loads(receipt_bytes, object_pairs_hook=guard.unique_object)
    history = json.loads(guard.read_output((guard.UPDATER, 'history', '--json')),
                         object_pairs_hook=guard.unique_object)
    if not isinstance(receipt, dict) or not isinstance(history, dict):
        raise ValueError('old_journal_unverified')
    if (receipt.get('authenticated') is not True or receipt.get('phase') != 'blocked'
            or receipt.get('checkpoint') != 'plan_reported'
            or receipt.get('error') != 'execution_not_available'
            or receipt.get('mutation_started') is not False
            or history.get('schema') != 1 or history.get('has_more') is not False
            or 'active_operation' not in history or history['active_operation'] is not None
            or not isinstance(history.get('operations'), list)):
        raise ValueError('old_journal_unverified')
    matches = [item for item in history['operations'] if isinstance(item, dict)
               and item.get('operation_id') == receipt.get('operation_id')]
    if len(matches) != 1:
        raise ValueError('old_journal_unverified')
    old = matches[0]
    binding = ('operation_id', 'request_id', 'plan_id', 'revision')
    if (any(old.get(key) != receipt.get(key) for key in binding)
            or old.get('release_tag') != TARGET or old.get('phase') != 'blocked'
            or old.get('checkpoint') != 'plan_reported'
            or old.get('error') != 'execution_not_available'
            or old.get('mutation_started') is not False
            or not isinstance(old.get('operator'), dict)
            or old['operator'].get('start') is not None):
        raise ValueError('old_journal_unverified')
    old_bytes = (json.dumps(old, sort_keys=True, separators=(',', ':')) + '\n').encode()
    old_digest = hashlib.sha256(old_bytes).hexdigest()
    if old_digest != receipt.get('record_sha256'):
        raise ValueError('old_journal_unverified')
    return (old_digest, hashlib.sha256(receipt_bytes).digest(),
            hashlib.sha256(HELPER_RECEIPT.read_bytes()).digest())


def diagnose(operation, target, source_index):
    """Observe a separate CLI Plan only after exact M15 custody is established."""
    return _diagnose(operation, target, source_index,
                     lambda: (guard.custody(operation, source_index), old_custody()))


def diagnose_old(operation, target, source_index):
    """Observe the same published CLI on the original 0.11.0 helper lane."""
    if not isinstance(operation, dict) or operation.get('executor_version') != OLD_HELPER_VERSION:
        return None
    return _diagnose(operation, target, source_index, lambda: guard.custody(
        operation, source_index, expected_helper_version=OLD_HELPER_VERSION))


def _diagnose(operation, target, source_index, custody):
    if (not guard.failed_before_start(operation) or os.geteuid() != 0
            or target != TARGET or operation.get('release_tag') != TARGET
            or source_index != SOURCE_INDEX
            or not isinstance(operation.get('operation_id'), str)
            or not guard.UUID.fullmatch(operation['operation_id'])):
        return None
    try:
        if guard.STORE.read_text().strip() != 'containerd':
            return None
        before = custody()
    except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired):
        return 'skipped/unknown/unknown/custody_unverified'

    try:
        code, raw = guard.command((*guard.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan',
                                   'wayfindr:update-plan', '--ref=' + TARGET, '--json'), 90)
        observed = guard.classify(code, raw)
    except subprocess.TimeoutExpired:
        observed = 'timeout/unknown/unknown/other'
    except OSError:
        observed = 'other/unknown/unknown/other'

    try:
        unchanged = custody() == before
    except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired):
        unchanged = False
    return observed if unchanged else 'unverified/unknown/unknown/custody_changed'


def filter_log(path, *, old=False):
    """Export only the last allowlisted code from the private operator log."""
    pattern = OLD_PROBE_LINE if old else guard.PROBE_LINE
    marker = 'M15_OLD_PLAN_PROBE ' if old else 'M15_PLAN_PROBE '
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 8192))
        lines = source.read().decode('utf-8', errors='replace').splitlines()
    for line in reversed(lines):
        if pattern.fullmatch(line):
            return marker + line.split(' ', 1)[1]
    return None


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in {'filter', 'filter-old'}:
        raise SystemExit(2)
    marker = filter_log(Path(sys.argv[2]), old=sys.argv[1] == 'filter-old')
    if marker is not None:
        print(marker)
