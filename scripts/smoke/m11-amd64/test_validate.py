import json
from pathlib import Path
import tempfile
import unittest

from validate import validate


OP = '11111111-1111-4111-8111-111111111111'
REQUEST = '22222222-2222-4222-8222-222222222222'
BOOT_BEFORE = '33333333-3333-4333-8333-333333333333'
BOOT_AFTER = '44444444-4444-4444-8444-444444444444'
BOOT_RESTORE = '55555555-5555-4555-8555-555555555555'
BOOT_RESTORE_AFTER = '66666666-6666-4666-8666-666666666666'
MIGRATION = 'a' * 64
ARCHIVE = 'b' * 64
SOURCE_IMAGE = '6' * 64
TARGET_IMAGE = '7' * 64
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
SOURCE_ROLES = {role: {'id': str(index) * 64, 'image': SOURCE_IMAGE,
                       'status': 'exited', 'running': False}
                for index, role in enumerate(ROLES, 1)}


class M11ValidationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pair = {'source_tag': 'v1.7.1', 'source_commit': 'c' * 40,
                     'target_tag': 'v1.7.2', 'target_commit': 'd' * 40}
        self.projected = {'helper_version': '0.11.1',
                          'source_role_ids': {role: value['id'] for role, value in SOURCE_ROLES.items()},
                          'target_image': {'local_image_id': TARGET_IMAGE},
                          'operation': {
            'operation_id': OP, 'request_id': REQUEST, 'plan_id': 'e' * 64,
            'source': {'version': '1.7.1', 'commit': 'c' * 40},
            'target': {'version': '1.7.2', 'commit': 'd' * 40},
            'apply': {'migration_receipt_sha256': MIGRATION,
                      'migration_verified': True, 'services_verified': True,
                      'origin_verified': True},
            'protection': {'archive_sha256': ARCHIVE, 'archive_bytes': 1024,
                           'custody_verified': True}}}
        self.values = {
            'm11-before-reboot.json': {
                'schema': 1, 'scenario': 'vm_reboot', 'operation_id': OP,
                'plan_id': 'e' * 64, 'request_id': REQUEST,
                'phase': 'restarting', 'checkpoint': 'target_restart_intent',
                'revision': 16, 'machine_id': 'f' * 32, 'boot_id': BOOT_BEFORE,
                'helper_generation': 'generation-1',
                'migration_receipt_sha256': MIGRATION, 'archive_sha256': ARCHIVE,
                'archive_bytes': 1024, 'migration_verified': True,
                'maintenance_and_protection_holds_retained': True,
                'no_target_creation_intents': True, 'migration_intent_count': 1,
                'target_restart_intent_count': 1,
                'source_roles': SOURCE_ROLES, 'fence_oneoff': {'status': 'absent'},
                'observed_at': '2026-12-06T00:00:00Z'},
            'm11-after-reboot.json': {
                'schema': 1, 'operation_id': OP, 'machine_id': 'f' * 32,
                'boot_id_before': BOOT_BEFORE, 'boot_id_after': BOOT_AFTER,
                'phase_before_recovery': 'recovery_required',
                'checkpoint_before_recovery': 'target_restart_intent',
                'revision_before_recovery': 17,
                'helper_generation_before': 'generation-1',
                'helper_generation_after': 'generation-2',
                'migration_receipt_sha256': MIGRATION, 'archive_sha256': ARCHIVE,
                'automatic_resume_refused': True,
                'explicit_recover_apply_requested': True,
                'maintenance_and_protection_holds_retained': True,
                'systemd_updater_active': True, 'systemd_docker_active': True,
                'source_roles': SOURCE_ROLES, 'fence_oneoff': {'status': 'absent'},
                'reboot_requested_at': '2026-12-06T00:00:01Z',
                'reboot_observed_at': '2026-12-06T00:00:30Z',
                'pre_recovery_observed_at': '2026-12-06T00:00:31Z',
                'observed_at': '2026-12-06T00:00:31Z'},
            'm11-final.json': {
                'schema': 1, 'operation_id': OP, 'phase': 'succeeded',
                'checkpoint': 'serving_verified', 'revision': 27,
                'helper_generation': 'generation-2',
                'migration_receipt_sha256': MIGRATION, 'archive_sha256': ARCHIVE,
                'migration_intent_count': 1, 'target_restart_intent_count': 2,
                'target_roles_origin_support_wss_verified': True,
                'nine_invariants_verified': True,
                'observed_at': '2026-12-06T00:01:00Z'},
            'helper-upgrade.json': {
                'schema': 1, 'from_helper_version': '0.11.0',
                'helper_version': '0.11.1', 'protocol': 1, 'preserved': True,
                'application_changed': False,
                'bundle_sha256': '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'},
            'updated-source-wss.json': {
                'stage': 'updated_source', 'configured_wss': True,
                'private_subscription_authenticated': True,
                'published_nonce_received': True, 'peer_verification': True},
            'restored-wss.json': {
                'stage': 'independent_restore', 'configured_wss': True,
                'private_subscription_authenticated': True,
                'published_nonce_received': True, 'peer_verification': True},
            'support-loop-updated_source.json': {'passed': True},
            'support-loop-independent_restore.json': {'passed': True},
            'source-image.json': {'local_image_id': SOURCE_IMAGE},
            'native-before.json': {'machine_id': 'f' * 32, 'boot_id': BOOT_BEFORE,
                                   'app_snapshot': {'all_nine_verified': True}},
            'native-after.json': {'machine_id': 'f' * 32, 'boot_id': BOOT_AFTER,
                                  'app_snapshot': {'all_nine_verified': True}},
            'native-post_erasure.json': {'machine_id': 'f' * 32, 'boot_id': BOOT_AFTER,
                                         'app_snapshot': {'all_nine_verified': True}},
            'native-restored.json': {'machine_id': '0' * 32, 'boot_id': BOOT_RESTORE,
                                     'app_snapshot': {'all_nine_verified': True}},
            'restore-post-restart-boot.json': {'machine_id': '0' * 32,
                                               'boot_id': BOOT_RESTORE_AFTER},
        }
        self.write()

    def write(self):
        for name, value in self.values.items():
            (self.root / name).write_text(json.dumps(value))

    def test_accepts_bounded_reboot_and_independent_restore(self):
        validate(self.root, self.pair, self.projected)

    def test_accepts_settled_fence_oneoff(self):
        fence = {'status': 'exited_ok', 'id': '8' * 64, 'image': TARGET_IMAGE}
        self.values['m11-before-reboot.json']['fence_oneoff'] = fence
        self.values['m11-after-reboot.json']['fence_oneoff'] = fence
        self.write()
        validate(self.root, self.pair, self.projected)

    def test_rejects_unchanged_source_boot(self):
        self.values['m11-after-reboot.json']['boot_id_after'] = BOOT_BEFORE
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_rejects_changed_migration_receipt(self):
        self.values['m11-final.json']['migration_receipt_sha256'] = '1' * 64
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_rejects_unverified_target_wss(self):
        self.values['updated-source-wss.json']['peer_verification'] = False
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_rejects_missing_systemd_startup(self):
        self.values['m11-after-reboot.json']['systemd_docker_active'] = False
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_rejects_restarted_source_role(self):
        self.values['m11-after-reboot.json']['source_roles'] = {
            **SOURCE_ROLES, 'web': {**SOURCE_ROLES['web'], 'running': True}}
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)

    def test_rejects_unsettled_fence_after_boot(self):
        self.values['m11-after-reboot.json']['fence_oneoff'] = {
            'status': 'unsettled', 'id': '8' * 64, 'image': TARGET_IMAGE}
        self.write()
        with self.assertRaises(AssertionError):
            validate(self.root, self.pair, self.projected)


if __name__ == '__main__':
    unittest.main()
