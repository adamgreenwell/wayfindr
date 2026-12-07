"""Bound M10 early-restart failures before they leave the disposable guest."""

from pathlib import Path
import re
import subprocess
import sys

from plan_failure import PROBE_FIELD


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
PLAN_FIELDS = {
    'STEP': r'(workdir|csrf|reauthenticate|capabilities|submit|settle|review)',
    'HTTP': (r'(console|reauthenticate|capabilities|submit|status|review)/'
             r'(400|401|403|404|409|419|422|429|500|502|503|504|other)/'
             r'(installation_ineligible|managed_update_busy|metadata_rate_limited|'
             r'metadata_unavailable|operation_already_active|reauthentication_required|'
             r'plan_not_ready|identity_unverified|configuration_changed|'
             r'execution_not_available|other)'),
    'STATE': (r'(accepted|preparing|blocked|reconciliation_required|unknown)/'
              r'(accepted|prepare_started|plan_reported|unknown)/'
              r'(prepare_failed|prepare_timeout|prepare_unavailable|'
              r'prepare_output_invalid|prerequisites_unmet|identity_unverified|'
              r'no_update_required|configuration_changed|execution_not_available|'
              r'reconciliation_required|interrupted_prepare|other)'),
    'PROBE': PROBE_FIELD,
}
PLAN_INPUT = {kind: re.compile(r'M01_PLAN_' + kind + r' ' + field + r'\Z')
              for kind, field in PLAN_FIELDS.items()}
PLAN_OUTPUT = {kind: re.compile(r'M10_PLAN_' + kind + r' ' + field + r'\Z')
               for kind, field in PLAN_FIELDS.items()}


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


def _tail_lines(path: Path) -> list[str]:
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 8192))
        return source.read().decode('utf-8', errors='replace').splitlines()


def nested_plan_markers(stdout: str, stderr: str) -> list[str]:
    """Project only the operator's fixed Plan markers from private output."""
    observed = {}
    for line in (stdout + '\n' + stderr).splitlines():
        for kind, pattern in PLAN_INPUT.items():
            match = pattern.fullmatch(line)
            if match:
                observed[kind] = ('M10_PLAN_' + kind + ' '
                                  + line.removeprefix('M01_PLAN_' + kind + ' '))
    return [observed[kind] for kind in PLAN_FIELDS if kind in observed]


def filter_nested_plan(path: Path) -> list[str]:
    """The source runner may print only allowlisted Plan fields."""
    observed = {}
    for line in _tail_lines(path):
        for kind, pattern in PLAN_OUTPUT.items():
            if pattern.fullmatch(line):
                observed[kind] = line
    return [observed[kind] for kind in PLAN_FIELDS if kind in observed]


def filter_log(path: Path) -> str | None:
    for line in reversed(_tail_lines(path)):
        matched = LINE.fullmatch(line)
        if matched and matched[1] in STAGES and matched[2] in REASONS:
            return line
    return None


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'filter':
        result = filter_log(Path(sys.argv[2]))
        if result is not None:
            print(result)
    elif len(sys.argv) == 3 and sys.argv[1] == 'filter-plan':
        for result in filter_nested_plan(Path(sys.argv[2])):
            print(result)
    else:
        raise SystemExit(2)
