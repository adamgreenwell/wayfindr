"""Fail closed on the bounded M08 branch receipts before schema-2 projection."""

from datetime import datetime, timedelta
import json
from pathlib import Path
import uuid


def validate(root: Path, pair: dict, projected: dict) -> None:
    read = lambda name: json.loads((root / name).read_text())
    stamp = lambda value: datetime.fromisoformat(value.replace('Z', '+00:00'))
    report = read('m08-long-jobs.json')
    assert report['schema'] == 1 and report['scenario'] == 'long_jobs'
    assert report['source_release'] == pair['source_tag'] == 'v1.7.1'
    assert report['target_release'] == pair['target_tag'] == 'v1.7.2'
    assert report['helper_version'] == projected['helper_version'] == '0.11.1'
    assert report['two_writer_rows_committed'] is True
    assert read('m08-writer-init.json')['table_initialized'] is True
    assert read('m08-writers-both-committed.json')['committed_rows'] == 2
    helper = read('helper-upgrade.json')
    assert helper['schema'] == 1 and helper['protocol'] == 1
    assert helper['from_helper_version'] == '0.11.0' and helper['helper_version'] == '0.11.1'
    assert helper['bundle_sha256'] == '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'
    assert helper['preserved'] is True and helper['application_changed'] is False

    before_roles = read('m08-source-roles-before.json')
    assert before_roles['schema'] == 1
    assert before_roles['source_local_image_id'] == read('source-image.json')['local_image_id']
    assert before_roles['roles'] == projected['source_role_ids']
    assert set(before_roles['roles']) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}

    timeout = report['timeout']
    held, recovered = timeout['held'], timeout['recovered']
    assert held == read('m08-timeout-held.json')
    assert recovered == read('m08-timeout-recovered.json')
    first = held['operation_id']
    assert str(uuid.UUID(first)) == first
    assert first == recovered['operation_id'] and first != projected['operation']['operation_id']
    assert held['phase'] == 'recovery_required' and held['checkpoint'] == 'drained'
    assert held['error'] == 'writer_unverified' and held['maintenance_owned'] is True
    assert held['application_gate_marker_bound'] is True
    assert held['mutation_started'] is False and held['archive_absent'] is True
    assert held['migration_started'] is False and held['backup_exit_code'] == 79
    assert held['source_roles_stopped_without_force_kill'] is True
    assert recovered['phase'] == 'failed_safe' and recovered['checkpoint'] == 'previous_serving_verified'
    assert recovered['error'] == 'writer_unverified' and recovered['revision'] > held['revision']
    assert recovered['mutation_started'] is False and recovered['archive_absent'] is True
    assert recovered['same_five_source_roles_verified'] is True
    assert recovered['source_nine_invariants_verified'] is True
    assert recovered['source_origin_support_wss_verified'] is True
    assert recovered['application_gate_released'] is True
    cleanup = read('m08-timeout-oneoff-cleanup.json')
    assert set(cleanup) == {'schema', 'operation_id', 'backup_exit_code',
                            'exact_backup_oneoff_verified', 'source_image_verified',
                            'five_source_roles_intact', 'active_operation_absent',
                            'one_stopped_oneoff_removed', 'observed_at'}
    assert cleanup['schema'] == 1 and cleanup['operation_id'] == first
    assert type(cleanup['backup_exit_code']) is int and cleanup['backup_exit_code'] == 79
    assert all(cleanup[key] is True for key in (
        'exact_backup_oneoff_verified', 'source_image_verified',
        'five_source_roles_intact', 'active_operation_absent',
        'one_stopped_oneoff_removed'))

    settled = report['settled']
    drained = settled['drained']
    assert drained == read('m08-settled-drained.json')
    second = drained['operation_id']
    assert str(uuid.UUID(second)) == second == projected['operation']['operation_id']
    assert settled['operation_id'] == second and settled['phase'] == 'succeeded'
    assert settled['checkpoint'] == 'serving_verified'
    assert drained['checkpoint'] == 'drained' and drained['maintenance_owned'] is True
    assert drained['application_gate_marker_bound'] is True
    assert drained['mutation_started'] is False and drained['archive_absent'] is True
    assert drained['source_roles_stopped_without_force_kill'] is True
    assert settled['backup_exit_code'] == 0 and settled['migration_verified'] is True
    assert settled['target_services_verified'] is True and settled['target_origin_verified'] is True
    assert settled['all_nine_invariants_verified'] is True
    assert report['application_gate_released'] is True

    for branch, fence in (('timeout', held), ('settled', drained)):
        started = read(f'm08-writer-{branch}-start.json')
        active = read(f'm08-writer-{branch}-held.json')
        commit = read(f'm08-writer-{branch}-commit.json')
        assert fence['writer'] == {
            'backend_pid': started['backend_pid'], 'started_at': started['observed_at'],
            'still_active_at': active['observed_at'], 'sleep_seconds': started['sleep_seconds']}
        assert active['backend_pid'] == started['backend_pid']
        assert started['transaction_active'] is True and active['transaction_active'] is True
        assert started['branch'] == active['branch'] == commit['branch'] == branch
        assert started['sleep_seconds'] == (200 if branch == 'timeout' else 70)
        assert commit['client_exit_code'] == 0 and commit['backend_settled'] is True
        assert commit['committed_row_verified'] is True
        assert commit['archive_absent_during_active_writer'] is True
        assert type(commit['active_samples']) is int and commit['active_samples'] > 0
        assert stamp(started['observed_at']) <= stamp(active['observed_at'])
        assert stamp(active['observed_at']) <= stamp(fence['observed_at']) < stamp(commit['commit_observed_at'])
        assert fence['http_after_drain']['health'] in {502, 503}
        assert fence['http_after_drain']['login'] in {502, 503}
    assert timeout['writer_commit'] == read('m08-writer-timeout-commit.json')
    assert settled['writer_commit'] == read('m08-writer-settled-commit.json')
    assert stamp(held['observed_at']) < stamp(timeout['writer_commit']['commit_observed_at'])
    assert stamp(held['observed_at']) - stamp(held['writer']['started_at']) >= timedelta(seconds=120)
    assert stamp(timeout['writer_commit']['commit_observed_at']) - stamp(held['writer']['started_at']) >= timedelta(seconds=185)
    assert stamp(timeout['writer_commit']['commit_observed_at']) <= stamp(recovered['observed_at'])
    assert stamp(recovered['observed_at']) <= stamp(cleanup['observed_at'])
    assert stamp(cleanup['observed_at']) <= stamp(read('m08-writer-settled-start.json')['observed_at'])
    assert stamp(drained['observed_at']) < stamp(settled['writer_commit']['commit_observed_at'])
    assert stamp(settled['writer_commit']['commit_observed_at']) - stamp(drained['writer']['started_at']) >= timedelta(seconds=60)
    assert projected['operation']['phase'] == 'succeeded'
    assert projected['operation']['checkpoint'] == 'serving_verified'
    assert projected['operation']['protection']['custody_verified'] is True
    assert projected['operation']['apply']['migration_verified'] is True
    assert projected['operation']['apply']['services_verified'] is True
    assert projected['operation']['apply']['origin_verified'] is True
    restore = read('m08-restored-writers.json')
    boot = read('m08-restored-after-boot-writers.json')
    assert restore['stage'] == 'restored' and boot['stage'] == 'restored-after-boot'
    assert restore['committed_rows'] == boot['committed_rows'] == 2
    assert restore['machine_id'] == boot['machine_id']
    assert restore['boot_id'] != boot['boot_id']
    assert restore['machine_id'] != read('native-before.json')['machine_id']
