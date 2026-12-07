#!/usr/bin/env python3
"""Remove only the exited backup one-off bound to a proved M06 fault.

This runs after fault capture and source verification, before a separate clean
Plan. All Docker identities and custody bytes stay in the disposable guest.
"""

import hashlib
import json
from pathlib import Path
import sys

import service_identity as identity


RECEIPT = 'fault-oneoff-cleanup.json'
CUSTODY_FILES = ('fault-injection.json', 'fault-refusal.json',
                 'source-roles-before.json', 'source-roles-after_fault.json',
                 'source-roles-after.json', 'source-caddy-private-before.tar.gz')


def file_digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('custody_unavailable')
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return path.stat().st_size, digest.hexdigest()


def custody(proof, kind, operation, protection_root):
    names = list(CUSTODY_FILES)
    if kind == 'backup':
        for stage in ('before', 'after_fault'):
            names.extend((f'ordinary-backup-{stage}.json',
                          f'ordinary-backup-{stage}.tar.gz'))
            receipt = identity.read(proof, f'ordinary-backup-{stage}.json')
            size, digest = file_digest(proof / f'ordinary-backup-{stage}.tar.gz')
            if (receipt.get('schema') != 1
                    or receipt.get('kind') != 'ordinary_source_backup'
                    or receipt.get('stage') != stage
                    or receipt.get('archive_bytes') != size
                    or receipt.get('archive_sha256') != digest
                    or receipt.get('offsite_exact_bytes_verified') is not True
                    or receipt.get('managed_protection_archive') is not False):
                raise ValueError('custody_unavailable')
    archive = protection_root / operation / 'archive.tar.gz'
    if archive.exists() or archive.is_symlink():
        raise ValueError('unexpected_protective_archive')
    return {name: file_digest(proof / name) for name in names}


def scan_roles(operation, image, source_ids, expect_oneoff, call, kind=None):
    observed = set()
    backup = None
    for role in identity.ROLES:
        records = identity.role_records(role, call)
        regular = [item for item in records if item['oneoff'] == 'False']
        oneoffs = [item for item in records if item['oneoff'] == 'True']
        if (len(regular) != 1 or regular[0]['id'] != source_ids[role]
                or regular[0]['image'] != image
                or regular[0]['running'] is not True
                or regular[0]['status'] != 'running'
                or any(regular[0][key] is not False for key in
                       ('paused', 'restarting', 'dead', 'oom_killed'))
                or regular[0]['error'] != ''):
            raise ValueError('source_role_changed')
        observed.add(regular[0]['id'])
        if role == 'web' and expect_oneoff:
            if len(oneoffs) != 1:
                raise ValueError('unexpected_oneoff_set')
            backup = oneoffs[0]
            if (backup['id'] in source_ids.values()
                    or backup['name'] != '/wayfindr-updater-backup-' + operation
                    or backup['image'] != image
                    or backup['running'] is not False
                    or backup['status'] != 'exited'
                    or backup['exit_code'] < 0
                    or (backup['exit_code'] == 0) != (kind == 'disk')
                    or any(backup[key] is not False for key in
                           ('paused', 'restarting', 'dead', 'oom_killed'))
                    or backup['error'] != ''):
                raise ValueError('unexpected_oneoff_identity')
            observed.add(backup['id'])
        elif oneoffs:
            raise ValueError('unexpected_oneoff_set')
    if len(observed) != len(identity.ROLES) + int(expect_oneoff):
        raise ValueError('duplicate_role_identity')
    return backup


def cleanup(kind, proof=identity.PROOF, call=identity.command,
            protection_root=Path('/var/lib/wayfindr-updater/protection')):
    operation, image, roles = identity.context(kind, proof)
    path = proof / RECEIPT
    if path.exists() or path.is_symlink():
        raise ValueError('receipt_exists')
    for stage in ('after_fault', 'after'):
        record = identity.read(proof, f'source-roles-{stage}.json')
        if record.get('roles') != roles or record.get('source_local_image_id') != image:
            raise ValueError('source_role_proof_changed')
    before_custody = custody(proof, kind, operation, protection_root)
    backup = scan_roles(operation, image, roles, True, call, kind)
    # Reinspect the exact ID immediately before removal. Docker rm has no
    # force or volume flag, so a running container or changed ID is refused.
    if identity.inspect(backup['id'], 'web', call) != backup:
        raise ValueError('oneoff_changed')
    removed = call(*(identity.DOCKER + ('rm', backup['id'])))
    if removed is None:
        raise ValueError('remove_unverified')
    scan_roles(operation, image, roles, False, call)
    if custody(proof, kind, operation, protection_root) != before_custody:
        raise ValueError('custody_changed')
    receipt = {'schema': 1, 'kind': 'fault_oneoff_cleanup',
               'fault_kind': kind + '_failure', 'fault_operation_id': operation,
               'expected_exited_backup_oneoff_removed': True,
               'five_source_roles_preserved': True,
               'no_other_oneoffs': True, 'custody_files_unchanged': True}
    if path.exists() or path.is_symlink():
        raise ValueError('receipt_exists')
    with path.open('x') as output:
        output.write(json.dumps(receipt, sort_keys=True) + '\n')
    return receipt


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in {'disk', 'backup'}:
        raise SystemExit(2)
    print(json.dumps(cleanup(sys.argv[1]), sort_keys=True))
