#!/usr/bin/env python3
"""Allowlist public host-PHP receipts only after live VM checks have passed."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from uuid import NAMESPACE_URL, uuid5

PROOF = Path('/var/tmp/wayfindr-m04-proof')
PUBLIC = Path('/var/tmp/wayfindr-m04-public')
HANDOFF = PROOF / 'handoff'
NAMES = {'conversations', 'local_attachments', 'remote_attachments',
         'encrypted_settings', 'application_key', 'erasure_tombstones',
         'installation_identity', 'tls_certificates', 'proxy_configuration'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
COMMIT = 'c47a3d6f342d4ba98c11b1e7353942320b45f0ec'


def read(path: Path) -> dict:
    value = json.loads(path.read_text())
    if type(value) is not dict:
        raise ValueError('receipt_input_invalid')
    return value


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stage(path: Path, expected: str) -> dict:
    value = read(path)
    if (value.get('stage') != expected or set(value.get('invariants', {})) != NAMES
            or value.get('signed_https_status') != 200
            or value.get('runtime_profile') != 'host'
            or not all(HEX.fullmatch(item.get('run_hmac', '')) and item.get('verified') is True
                       and type(item.get('count')) is int and item['count'] > 0
                       for item in value['invariants'].values())):
        raise ValueError('stage_invalid')
    return value


def same_stages(before: dict, after: dict, erased: dict) -> None:
    if len({item['machine_id'] for item in (before, after, erased)}) != 1:
        raise ValueError('source_machine_changed')
    if len({item['boot_id'] for item in (before, after, erased)}) != 1:
        raise ValueError('source_boot_changed')
    for name in NAMES:
        values = [item['invariants'][name]['run_hmac'] for item in (before, after, erased)]
        if values[0] != values[1] or (values[1] != values[2]) != (name == 'erasure_tombstones'):
            raise ValueError('source_invariant_mismatch')
    for key in ('tls_leaf_sha256', 'tls_root_sha256', 'host_caddyfile_sha256', 'run_id'):
        if len({item[key] for item in (before, after, erased)}) != 1:
            raise ValueError('source_tls_or_fixture_changed')


def project_stage(value: dict, erasure_state: str) -> dict:
    return {'machine_id': value['machine_id'], 'boot_id': value['boot_id'],
            'host_leaf_der_sha256': value['tls_leaf_sha256'],
            'host_root_pem_sha256': value['tls_root_sha256'],
            'host_proxy_caddyfile_sha256': value['host_caddyfile_sha256'],
            'run_id': value['run_id'], 'erasure_state': erasure_state,
            'invariants': value['invariants']}


def source() -> None:
    before = stage(PROOF / 'native-before.json', 'before')
    after = stage(PROOF / 'native-after.json', 'after')
    erased = stage(PROOF / 'native-post_erasure.json', 'post_erasure')
    same_stages(before, after, erased)
    snapshots = [read(PROOF / f'host-{name}.json') for name in
                 ('before-cli', 'after-cli', 'after-operator')]
    if snapshots[0] != snapshots[1] or snapshots[1] != snapshots[2]:
        raise ValueError('host_snapshot_changed')
    plan = read(PROOF / 'source-plan.json')
    refusal = read(PROOF / 'operator/refusal.json')
    backup = read(PROOF / 'source-backup.json')
    handoff = read(PROOF / 'handoff-summary.json')
    if (type(plan.get('planner_exit')) is not int or
            (plan.get('status'), plan.get('planner_exit'))
            not in (('blocked', 78), ('update_available', 0))
            or refusal.get('authenticated_http_status') != 503
            or refusal.get('authenticated_reason') != 'installation_ineligible'
            or refusal.get('reported_owner') != 'host-php'
            or backup.get('archive_version') != '1.7.1'
            or backup.get('local_remote_bytes_equal') is not True
            or backup.get('ordinary_command_exit') != 0
            or not HEX.fullmatch(backup.get('archive_sha256', ''))
            or not HEX.fullmatch(handoff.get('handoff_sha256', ''))
            or handoff.get('handoff_files_verified') != 18):
        raise ValueError('source_evidence_incomplete')
    if subprocess.check_output(['git', '-C', '/opt/wayfindr', 'rev-parse', 'HEAD'],
                               text=True).strip() != COMMIT:
        raise ValueError('source_commit_mismatch')
    if Path('/etc/wayfindr-updater').exists() or Path('/var/lib/docker').exists():
        raise ValueError('unsupported_host_changed')
    output = {
        'schema': 1, 'owner': 'host-php',
        'machine_id': before['machine_id'], 'boot_id': before['boot_id'],
        'source': {'tag': 'v1.7.1', 'commit': COMMIT,
                   'provenance': 'public_host_source', 'baked_version': '1.7.1',
                   'identity_verified': True},
        'owner_proof': {'runtime_profile': 'host', 'php_version': before['php_version']},
        'plan': {**plan, 'before_after_host_snapshot_equal': True,
                 'updater_paths_absent': True,
                 'authenticated_http_status': 503,
                 'authenticated_reason': 'installation_ineligible',
                 'authenticated_host_snapshot_equal': True},
        'backup': backup,
        'stages': {'before': project_stage(before, 'not_yet_erased'),
                   'after': project_stage(after, 'not_yet_erased'),
                   'post_erasure': project_stage(erased, 'erased')},
        'fixture_id': str(uuid5(NAMESPACE_URL, 'wayfindr-m04-' + before['run_id'])),
        'handoff_sha256': handoff['handoff_sha256'],
        'handoff_files_verified': handoff['handoff_files_verified'],
    }
    destination = PUBLIC / 'source.json'
    if destination.exists():
        raise ValueError('source_receipt_exists')
    destination.write_text(json.dumps(output, sort_keys=True, indent=2) + '\n')


def restore_preboot() -> None:
    before = stage(HANDOFF / 'native-before.json', 'before')
    erased = stage(HANDOFF / 'native-post_erasure.json', 'post_erasure')
    restored = stage(PROOF / 'native-restored.json', 'restored')
    if before['machine_id'] == restored['machine_id'] or erased['run_id'] != restored['run_id']:
        raise ValueError('restore_independence_invalid')
    for name in NAMES:
        if erased['invariants'][name]['run_hmac'] != restored['invariants'][name]['run_hmac']:
            raise ValueError('restore_invariant_mismatch')
    for key in ('tls_leaf_sha256', 'tls_root_sha256', 'host_caddyfile_sha256'):
        if before[key] != restored[key]:
            raise ValueError('original_tls_proxy_mismatch')
    if not (PROOF / 'logs/ordinary-restore-private.log').is_file():
        raise ValueError('ordinary_restore_log_missing')
    destination = PROOF / 'restore-preboot.json'
    if destination.exists():
        raise ValueError('restore_preboot_exists')
    destination.write_text(json.dumps({'machine_id': restored['machine_id'],
                                       'boot_id': restored['boot_id'],
                                       'nine_source_matched': True,
                                       'tls_proxy_source_matched': True},
                                      sort_keys=True) + '\n')
    destination.chmod(0o600)


def restore_final() -> None:
    preboot = read(PROOF / 'restore-preboot.json')
    boot = read(PROOF / 'boot-verified.json')
    restored = stage(PROOF / 'native-restored.json', 'restored')
    cold = stage(PROOF / 'native-cold_boot.json', 'cold_boot')
    erased = stage(HANDOFF / 'native-post_erasure.json', 'post_erasure')
    before = stage(HANDOFF / 'native-before.json', 'before')
    handoff = read(PROOF / 'handoff-summary.json')
    backup = read(HANDOFF / 'source-backup.json')
    if (preboot['machine_id'] != cold['machine_id'] or preboot['boot_id'] == cold['boot_id']
            or boot.get('boot_id') != cold['boot_id']
            or boot.get('runtime_services_verified') is not True
            or boot.get('docker_absent') is not True
            or boot.get('owner_refusal_verified') is not True
            or restored['machine_id'] != cold['machine_id']
            or restored['boot_id'] != preboot['boot_id']
            or before['machine_id'] == cold['machine_id']
            or backup['archive_sha256'] != sha(HANDOFF / 'archive.tar.gz')):
        raise ValueError('cold_boot_evidence_incomplete')
    for name in NAMES:
        expected = erased['invariants'][name]['run_hmac']
        if restored['invariants'][name]['run_hmac'] != expected or cold['invariants'][name]['run_hmac'] != expected:
            raise ValueError('cold_boot_invariant_mismatch')
    for key in ('tls_leaf_sha256', 'tls_root_sha256', 'host_caddyfile_sha256'):
        if before[key] != restored[key] or before[key] != cold[key]:
            raise ValueError('cold_boot_tls_proxy_mismatch')
    output = {
        'schema': 1, 'owner': 'host-php', 'machine_id': cold['machine_id'],
        'boot_id_before': preboot['boot_id'], 'boot_id_after': cold['boot_id'],
        'owner_proof': {
            'docker_absent_after_cold_boot': True,
            'php_fpm_postgres_redis_caddy_after_cold_boot': True,
        },
        'restore': {'handoff_sha256': handoff['handoff_sha256'],
                    'handoff_files_verified': handoff['handoff_files_verified'],
                    'archive_sha256': backup['archive_sha256'],
                    'ordinary_completed': True, 'release_identity_verified': True,
                    'erasure_reapplied': True, 'original_tls_proxy_match': True,
                    'signed_https_status': cold['signed_https_status'],
                    'runtime_services_verified': True, 'private_wss_verified': None},
        'stage': project_stage(cold, 'erased'),
    }
    destination = PUBLIC / 'restore.json'
    if destination.exists():
        raise ValueError('restore_receipt_exists')
    destination.write_text(json.dumps(output, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['source']:
            source()
        elif sys.argv[1:] == ['restore-preboot']:
            restore_preboot()
        elif sys.argv[1:] == ['restore-final']:
            restore_final()
        else:
            raise ValueError('usage')
        print(json.dumps({'action': sys.argv[1], 'verified': True}))
    except Exception as error:
        print(json.dumps({'verified': False, 'reason': str(error) if isinstance(error, ValueError)
                          else 'receipt_projection_unavailable'}), file=sys.stderr)
        raise SystemExit(1)
