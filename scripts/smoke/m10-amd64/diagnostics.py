"""Bound M10 early-restart failures before they leave the disposable guest."""

from pathlib import Path
import re
import subprocess
import sys


STAGES = frozenset({
    'preparation_plan', 'preparation_interrupt', 'preparation_reconcile',
    'pre_migration_plan', 'pre_migration_start', 'pre_migration_assessment',
    'pre_migration_interrupt', 'pre_migration_recovery', 'setup',
})
REASONS = frozenset({
    'preparation_plan_failed', 'preparation_operation_missing',
    'preparation_operation_invalid', 'interruption_not_observed',
    'interruption_binding', 'status_timeout', 'helper_not_active',
    'journey_changed', 'preparation_restart_unverified',
    'preparation_reconcile_unverified', 'preparation_invariants_unverified',
    'pre_migration_operation_invalid', 'target_image_identity',
    'pre_migration_lock_not_ready', 'assessment_lock_wait_unverified',
    'pre_migration_restart_unverified', 'assessment_did_not_survive_restart',
    'archive_missing', 'archive_digest_changed', 'relation_lock_release',
    'assessment_oneoff_unverified', 'pre_migration_silently_resumed',
    'pre_migration_recovery_unverified', 'assessment_oneoff_replayed_after_recovery',
    'source_data_unverified', 'pre_migration_archive_changed',
    'status_identity', 'installation_identity', 'relation_lock_not_acquired',
    'postgres_identity', 'container_networks_unverified',
    'database_network_unverified', 'database_peer_unverified',
    'oneoff_identity', 'oneoff_digest', 'oneoff_not_settled',
    'receipt_exists', 'unclassified_runtime', 'command_timeout',
    'invalid_observation', 'other',
    'command_failed_python3', 'command_failed_wayfindr-updater',
    'command_failed_systemctl', 'command_failed_docker', 'command_failed_bash',
})
LINE = re.compile(r'M10_EARLY_DIAG stage=([a-z_]+) reason=([a-z_0-9-]+)\Z')


def marker(stage: str, error: BaseException) -> str:
    bounded_stage = stage if stage in STAGES else 'setup'
    if isinstance(error, RuntimeError):
        reason = str(error)
        bounded_reason = reason if reason in REASONS else 'unclassified_runtime'
    elif isinstance(error, subprocess.TimeoutExpired):
        bounded_reason = 'command_timeout'
    elif isinstance(error, (KeyError, TypeError, ValueError, IndexError, OSError)):
        bounded_reason = 'invalid_observation'
    else:
        bounded_reason = 'other'
    return f'M10_EARLY_DIAG stage={bounded_stage} reason={bounded_reason}'


def filter_log(path: Path) -> str | None:
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 8192))
        lines = source.read().decode('utf-8', errors='replace').splitlines()
    for line in reversed(lines):
        matched = LINE.fullmatch(line)
        if matched and matched[1] in STAGES and matched[2] in REASONS:
            return line
    return None


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'filter':
        result = filter_log(Path(sys.argv[2]))
        if result is not None:
            print(result)
    else:
        raise SystemExit(2)
