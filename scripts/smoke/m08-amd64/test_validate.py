"""Adversarial checks for the bounded M08 evidence projection."""

import json
from pathlib import Path
import tempfile
import unittest

from validate import validate


FIRST = '11111111-1111-4111-8111-111111111111'
SECOND = '22222222-2222-4222-8222-222222222222'
ROLES = {'web': 'a' * 64, 'queue': 'b' * 64, 'backup-queue': 'c' * 64,
         'scheduler': 'd' * 64, 'reverb': 'e' * 64}


class LongJobReceipts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pair = {'source_tag': 'v1.7.1', 'target_tag': 'v1.7.2'}
        self.projected = {
            'helper_version': '0.11.1', 'source_role_ids': ROLES,
            'operation': {'operation_id': SECOND, 'phase': 'succeeded',
                          'checkpoint': 'serving_verified',
                          'protection': {'custody_verified': True},
                          'apply': {'migration_verified': True,
                                    'services_verified': True, 'origin_verified': True}}}
        self.records = {
            'm08-writer-init.json': {'table_initialized': True},
            'm08-writers-both-committed.json': {'committed_rows': 2},
            'helper-upgrade.json': {'from_helper_version': '0.11.0',
                                    'helper_version': '0.11.1',
                                    'schema': 1, 'protocol': 1,
                                    'bundle_sha256': '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c',
                                    'preserved': True, 'application_changed': False},
            'source-image.json': {'local_image_id': 'sha256:' + 'f' * 64},
            'm08-source-roles-before.json': {'schema': 1,
                                             'source_local_image_id': 'sha256:' + 'f' * 64,
                                             'roles': ROLES},
            'native-before.json': {'machine_id': 'source-machine'},
            'm08-restored-writers.json': {'stage': 'restored', 'committed_rows': 2,
                                          'machine_id': 'restore-machine', 'boot_id': 'boot-a'},
            'm08-restored-after-boot-writers.json': {
                'stage': 'restored-after-boot', 'committed_rows': 2,
                'machine_id': 'restore-machine', 'boot_id': 'boot-b'},
        }
        timeout_held = {
            'operation_id': FIRST, 'phase': 'recovery_required', 'checkpoint': 'drained',
            'error': 'writer_unverified', 'maintenance_owned': True,
            'application_gate_marker_bound': True,
            'mutation_started': False, 'archive_absent': True,
            'migration_started': False, 'backup_exit_code': 79,
            'source_roles_stopped_without_force_kill': True,
            'revision': 11, 'http_after_drain': {'health': 502, 'login': 502},
            'writer': {'backend_pid': 101, 'started_at': '2026-12-06T00:00:00Z',
                       'still_active_at': '2026-12-06T00:02:05Z', 'sleep_seconds': 200},
            'observed_at': '2026-12-06T00:02:06Z'}
        timeout_recovered = {
            'operation_id': FIRST, 'phase': 'failed_safe',
            'checkpoint': 'previous_serving_verified', 'error': 'writer_unverified',
            'revision': 12, 'mutation_started': False, 'archive_absent': True,
            'same_five_source_roles_verified': True,
            'source_nine_invariants_verified': True,
            'source_origin_support_wss_verified': True,
            'application_gate_released': True,
            'observed_at': '2026-12-06T00:03:35Z'}
        timeout_cleanup = {
            'schema': 1, 'operation_id': FIRST, 'backup_exit_code': 79,
            'exact_backup_oneoff_verified': True, 'source_image_verified': True,
            'five_source_roles_intact': True, 'active_operation_absent': True,
            'one_stopped_oneoff_removed': True,
            'observed_at': '2026-12-06T00:03:40Z'}
        settled_drained = {
            'operation_id': SECOND, 'phase': 'applying', 'checkpoint': 'drained',
            'maintenance_owned': True, 'mutation_started': False, 'archive_absent': True,
            'application_gate_marker_bound': True,
            'source_roles_stopped_without_force_kill': True, 'revision': 21,
            'http_after_drain': {'health': 502, 'login': 502},
            'writer': {'backend_pid': 202, 'started_at': '2026-12-06T00:04:00Z',
                       'still_active_at': '2026-12-06T00:04:10Z', 'sleep_seconds': 70},
            'observed_at': '2026-12-06T00:04:11Z'}
        first_commit = {'branch': 'timeout', 'client_exit_code': 0,
                        'backend_settled': True, 'committed_row_verified': True,
                        'archive_absent_during_active_writer': True, 'active_samples': 100,
                        'commit_observed_at': '2026-12-06T00:03:20Z'}
        second_commit = {'branch': 'settled', 'client_exit_code': 0,
                         'backend_settled': True, 'committed_row_verified': True,
                         'archive_absent_during_active_writer': True, 'active_samples': 80,
                         'commit_observed_at': '2026-12-06T00:05:10Z'}
        self.records.update({
            'm08-timeout-held.json': timeout_held,
            'm08-timeout-recovered.json': timeout_recovered,
            'm08-timeout-oneoff-cleanup.json': timeout_cleanup,
            'm08-settled-drained.json': settled_drained,
            'm08-writer-timeout-start.json': {
                'branch': 'timeout', 'backend_pid': 101, 'transaction_active': True,
                'sleep_seconds': 200, 'observed_at': '2026-12-06T00:00:00Z'},
            'm08-writer-timeout-held.json': {
                'branch': 'timeout', 'backend_pid': 101, 'transaction_active': True,
                'observed_at': '2026-12-06T00:02:05Z'},
            'm08-writer-timeout-commit.json': first_commit,
            'm08-writer-settled-start.json': {
                'branch': 'settled', 'backend_pid': 202, 'transaction_active': True,
                'sleep_seconds': 70, 'observed_at': '2026-12-06T00:04:00Z'},
            'm08-writer-settled-held.json': {
                'branch': 'settled', 'backend_pid': 202, 'transaction_active': True,
                'observed_at': '2026-12-06T00:04:10Z'},
            'm08-writer-settled-commit.json': second_commit,
            'm08-long-jobs.json': {
                'schema': 1, 'scenario': 'long_jobs', 'source_release': 'v1.7.1',
                'target_release': 'v1.7.2', 'helper_version': '0.11.1',
                'two_writer_rows_committed': True,
                'application_gate_released': True,
                'timeout': {'held': timeout_held, 'writer_commit': first_commit,
                            'recovered': timeout_recovered},
                'settled': {'drained': settled_drained, 'writer_commit': second_commit,
                            'operation_id': SECOND, 'phase': 'succeeded',
                            'checkpoint': 'serving_verified', 'backup_exit_code': 0,
                            'migration_verified': True, 'target_services_verified': True,
                            'target_origin_verified': True,
                            'all_nine_invariants_verified': True}}})
        self.write()

    def write(self):
        for name, value in self.records.items():
            (self.root / name).write_text(json.dumps(value))

    def test_consistent_real_writer_journey_is_accepted(self):
        validate(self.root, self.pair, self.projected)

    def test_timeout_without_hold_is_rejected(self):
        self.records['m08-long-jobs.json']['timeout']['held']['maintenance_owned'] = False
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_cleanup_receipt_must_prove_exact_stopped_oneoff_before_second_plan(self):
        for key, value in (('exact_backup_oneoff_verified', False),
                           ('backup_exit_code', 0),
                           ('operation_id', SECOND),
                           ('observed_at', '2026-12-06T00:04:01Z')):
            with self.subTest(key=key):
                original = self.records['m08-timeout-oneoff-cleanup.json'][key]
                self.records['m08-timeout-oneoff-cleanup.json'][key] = value
                self.write()
                with self.assertRaises(AssertionError):
                    validate(self.root, self.pair, self.projected)
                self.records['m08-timeout-oneoff-cleanup.json'][key] = original

    def test_successful_post_drain_login_is_rejected(self):
        self.records['m08-long-jobs.json']['settled']['drained']['http_after_drain']['login'] = 200
        self.records['m08-settled-drained.json']['http_after_drain']['login'] = 200
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_unsettled_backend_is_rejected(self):
        self.records['m08-writer-timeout-commit.json']['backend_settled'] = False
        self.records['m08-long-jobs.json']['timeout']['writer_commit']['backend_settled'] = False
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_writer_must_outlast_the_drain_deadline(self):
        self.records['m08-timeout-held.json']['observed_at'] = '2026-12-06T00:01:30Z'
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_restore_must_survive_cold_boot(self):
        self.records['m08-restored-after-boot-writers.json']['boot_id'] = 'boot-a'
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_helper_must_match_published_bundle(self):
        self.records['helper-upgrade.json']['bundle_sha256'] = '0' * 64
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)


if __name__ == '__main__':
    unittest.main()
