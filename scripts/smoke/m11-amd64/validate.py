"""Bind M11 same-guest reboot receipts to the published update and restore."""

from datetime import datetime
import json
from pathlib import Path
import uuid


def validate(root: Path, pair: dict, projected: dict) -> None:
    read = lambda name: json.loads((root / name).read_text())
    stamp = lambda value: datetime.fromisoformat(value.replace('Z', '+00:00'))
    before, after, final = (read('m11-' + name + '.json') for name in
                            ('before-reboot', 'after-reboot', 'final'))
    operation = projected['operation']
    op_id = operation['operation_id']
    assert str(uuid.UUID(op_id)) == op_id
    assert before['schema'] == after['schema'] == final['schema'] == 1
    assert before['scenario'] == 'vm_reboot'
    assert before['operation_id'] == after['operation_id'] == final['operation_id'] == op_id
    assert before['plan_id'] == operation['plan_id']
    assert before['request_id'] == operation['request_id']
    assert before['phase'] == 'restarting' and before['checkpoint'] == 'target_restart_intent'
    assert before['migration_verified'] is True
    assert before['maintenance_and_protection_holds_retained'] is True
    assert before['no_target_creation_intents'] is True
    assert before['migration_intent_count'] == before['target_restart_intent_count'] == 1
    assert after['phase_before_recovery'] == 'recovery_required'
    assert after['checkpoint_before_recovery'] == 'target_restart_intent'
    assert after['automatic_resume_refused'] is True
    assert after['explicit_recover_apply_requested'] is True
    assert after['maintenance_and_protection_holds_retained'] is True
    assert final['phase'] == 'succeeded' and final['checkpoint'] == 'serving_verified'
    assert final['target_roles_origin_support_wss_verified'] is True
    assert final['nine_invariants_verified'] is True
    assert final['migration_intent_count'] == 1
    assert final['target_restart_intent_count'] == 2
    assert before['revision'] < after['revision_before_recovery'] < final['revision']
    assert before['helper_generation'] == after['helper_generation_before']
    assert after['helper_generation_after'] == final['helper_generation']
    assert before['helper_generation'] != final['helper_generation']
    assert before['machine_id'] == after['machine_id']
    assert before['boot_id'] == after['boot_id_before'] != after['boot_id_after']
    assert before['migration_receipt_sha256'] == after['migration_receipt_sha256'] == \
        final['migration_receipt_sha256'] == operation['apply']['migration_receipt_sha256']
    assert before['archive_sha256'] == after['archive_sha256'] == \
        final['archive_sha256'] == operation['protection']['archive_sha256']
    assert before['archive_bytes'] == operation['protection']['archive_bytes'] > 0
    assert after['systemd_updater_active'] is True
    assert after['systemd_docker_active'] is True
    assert before['source_roles'] == after['source_roles']
    assert before['fence_oneoff'] == after['fence_oneoff']
    roles = before['source_roles']
    assert set(roles) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
    assert len({item['id'] for item in roles.values()}) == len(roles)
    source_image = read('source-image.json')['local_image_id']
    assert all(item == {'id': projected['source_role_ids'][role],
                        'image': source_image, 'status': 'exited', 'running': False}
               for role, item in roles.items())
    fence = before['fence_oneoff']
    assert fence == {'status': 'absent'} or (
        set(fence) == {'status', 'id', 'image'} and fence['status'] == 'exited_ok'
        and fence['image'] == projected['target_image']['local_image_id']
        and len(fence['id']) == 64 and all(c in '0123456789abcdef' for c in fence['id']))
    assert stamp(before['observed_at']) <= stamp(after['reboot_requested_at']) <= \
        stamp(after['reboot_observed_at']) <= stamp(after['pre_recovery_observed_at']) <= \
        stamp(after['observed_at']) < \
        stamp(final['observed_at'])
    assert pair['source_tag'] == 'v1.7.1' and pair['target_tag'] == 'v1.7.2'
    assert projected['helper_version'] == '0.11.1'
    assert operation['source'] == {'version': '1.7.1', 'commit': pair['source_commit']}
    assert operation['target']['version'] == '1.7.2'
    assert operation['target']['commit'] == pair['target_commit']
    assert operation['apply']['migration_verified'] is True
    assert operation['apply']['services_verified'] is True
    assert operation['apply']['origin_verified'] is True
    assert operation['protection']['custody_verified'] is True
    helper = read('helper-upgrade.json')
    assert helper['schema'] == 1 and helper['from_helper_version'] == '0.11.0'
    assert helper['helper_version'] == '0.11.1' and helper['protocol'] == 1
    assert helper['preserved'] is True and helper['application_changed'] is False
    assert helper['bundle_sha256'] == \
        '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'
    initial = read('native-before.json')
    target = read('native-after.json')
    erased = read('native-post_erasure.json')
    restored = read('native-restored.json')
    restored_boot = read('restore-post-restart-boot.json')
    assert initial['machine_id'] == target['machine_id'] == before['machine_id']
    assert initial['boot_id'] == before['boot_id'] and target['boot_id'] == after['boot_id_after']
    assert restored['machine_id'] != before['machine_id']
    assert restored_boot['machine_id'] == restored['machine_id']
    assert restored_boot['boot_id'] != restored['boot_id']
    assert all(item['app_snapshot']['all_nine_verified'] is True
               for item in (initial, target, erased, restored))
    wss = read('updated-source-wss.json')
    assert wss['stage'] == 'updated_source'
    assert all(wss[field] is True for field in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))
    assert read('support-loop-updated_source.json')['passed'] is True
    assert read('support-loop-independent_restore.json')['passed'] is True
    assert all(read('restored-wss.json')[field] is True for field in
               ('configured_wss', 'private_subscription_authenticated',
                'published_nonce_received', 'peer_verification'))
