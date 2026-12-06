#!/usr/bin/env python3
"""Validate a private ordinary-backup handoff before the fresh VM uses it."""

import base64
import gzip
import hashlib
import hmac
import importlib.util
import json
from pathlib import Path
import re
import sys
import tarfile
import uuid

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location(
    'm01_private_checks', '/root/m01-amd64/m01-patch-handoff-check.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)

assert len(sys.argv) == 3 and str(uuid.UUID(sys.argv[2])) == sys.argv[2]
base = Path(sys.argv[1])
operation_id = sys.argv[2]
read = lambda name: shared.read_json(base / name)
sha = lambda name: shared.sha(base / name)
require = shared.require
expected_files = {
    'archive.tar.gz', 'manual-backup-public.json', 'offsite-backup-verified.json',
    'source-image.json', 'target-image.json', 'source-projection.json',
    'identity-guidance.json', 'release-state-conflict.json',
    'source-roles-before.json', 'source-roles-after.json',
    'refused-source-wss.json',
    'native-before.json', 'native-after.json', 'native-post_erasure.json',
    'source-caddy-private-before.tar.gz', 'seaweedfs-4.55-linux-amd64.tar.gz',
    'identity-refusal-receipt.json', 'operator-password.txt',
    'source-Caddyfile', 'source-host-root.crt', 'm01-private.json',
    'erasure-ledger.json', 'keys.json',
}
manifest = read('handoff-files.json')
require(manifest.get('schema') == 1 and set(manifest.get('files', {})) == expected_files,
        'handoff_manifest_invalid')
require({p.name for p in base.iterdir()} == expected_files | {'handoff-files.json'}
        and all(p.is_file() and not p.is_symlink() for p in base.iterdir()),
        'handoff_file_set_invalid')
for name, expected in manifest['files'].items():
    require(shared.HEX.fullmatch(expected) and sha(name) == expected,
            'handoff_file_hash_mismatch')

pair = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())['identity']
source = read('source-image.json')
target = read('target-image.json')
store = Path('/root/m01-amd64/store').read_text().strip()
store_label = 'classic overlay2' if store == 'classic' else 'containerd'
require(store in {'classic', 'containerd'} and source['index_digest'] == pair['source_index']
        and source['revision'] == pair['source_commit']
        and target['index_digest'] == pair['target_index']
        and target['revision'] == pair['target_commit']
        and source['store'] == target['store'] == store_label
        and source['platform'] == target['platform'] == 'linux/amd64',
        'published_image_mismatch')
roles_before, roles_after = read('source-roles-before.json'), read('source-roles-after.json')
require(roles_before['roles'] == roles_after['roles']
        and set(roles_before['roles']) == {'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
        and roles_before['source_local_image_id'] == source['local_image_id'],
        'source_roles_changed')

fault = read('release-state-conflict.json')
guidance = read('identity-guidance.json')
refusal = read('identity-refusal-receipt.json')
source_wss = read('refused-source-wss.json')
projection = read('source-projection.json')
require(fault['kind'] == 'recorded_source_commit_conflict'
        and fault['running_commit'] == pair['source_commit']
        and fault['recorded_commit'] == pair['recorded_conflict_commit']
        and fault['semantic_fields_unchanged'] is True
        and guidance['plan_status'] == 'identity_conflict'
        and guidance['manual_prerequisites_clear'] is False
        and {'source_state_identity_mismatch', 'release_identity_conflict'}
            <= set(guidance['blockers']), 'identity_fault_invalid')
require(refusal['operation_id'] == operation_id
        and refusal['phase'] == 'blocked'
        and refusal['checkpoint'] == 'plan_reported'
        and refusal['error'] == 'identity_unverified'
        and refusal['mutation_started'] is False
        and refusal['review_and_start_refused'] == {
            'review': {'status': 409, 'reason': 'plan_not_ready'},
            'start': {'status': 409, 'reason': 'plan_not_ready'}}
        and projection['managed_protection_created'] is False
        and projection['managed_apply_created'] is False
        and projection['operator_refusal'] == refusal,
        'refusal_invalid')
require(source_wss['stage'] == 'refused_source'
        and all(source_wss[key] is True for key in
                ('configured_wss', 'private_subscription_authenticated',
                 'published_nonce_received', 'peer_verification')),
        'source_wss_invalid')

backup = read('manual-backup-public.json')
offsite = read('offsite-backup-verified.json')
require(backup['kind'] == 'ordinary_manual_backup'
        and backup['managed_protection_archive'] is False
        and backup['offsite_exact_bytes_verified'] is True
        and offsite == {'offsite_exists': True, 'size_and_sha256_match': True}
        and backup['archive_bytes'] == (base / 'archive.tar.gz').stat().st_size
        and backup['archive_sha256'] == sha('archive.tar.gz'),
        'ordinary_backup_invalid')
keys = read('keys.json')
require(keys.get('schema') == 1 and keys.get('cipher') == 'AES-256-CBC'
        and isinstance(keys.get('current'), str)
        and isinstance(keys.get('previous'), list) and len(keys['previous']) == 1,
        'keys_invalid')
key_fingerprints = []
for encoded in (keys['current'], *keys['previous']):
    require(encoded.startswith('base64:'), 'keys_invalid')
    raw = base64.b64decode(encoded[7:], validate=True)
    require(len(raw) == 32, 'keys_invalid')
    key_fingerprints.append(hashlib.sha256(raw).hexdigest())
require(keys['fingerprints'] == sorted(key_fingerprints), 'keys_invalid')
with tarfile.open(base / 'archive.tar.gz', 'r:gz') as archive:
    names = {member.name for member in archive.getmembers()}
    require({'./database.sql', './manifest.json'} <= names, 'archive_incomplete')
    manifest_bytes = archive.extractfile('./manifest.json').read()
    archive_manifest = json.loads(manifest_bytes)
require(backup['manifest_sha256'] == hashlib.sha256(manifest_bytes).hexdigest()
        and archive_manifest['wayfindr_version'] == pair['source_tag']
        and archive_manifest['wayfindr_commit'] == pair['source_commit']
        and archive_manifest['app_key_fingerprints'] == keys['fingerprints']
        and archive_manifest['local_attachment_disks'] == ['attachments']
        and archive_manifest['external_attachment_disks'] == ['attachments-s3'],
        'archive_manifest_invalid')

stages = [shared.check_stage(base, stage) for stage in ('before', 'after', 'post_erasure')]
before, after, erased = stages
require(len({stage['machine_id'] for stage in stages}) == 1
        and len({stage['boot_id'] for stage in stages}) == 1
        and [stage['app_snapshot']['erasure_state'] for stage in stages]
            == ['not_yet_erased', 'not_yet_erased', 'erased'],
        'source_stage_invalid')
for name in shared.INVARIANTS:
    values = [stage['app_snapshot']['invariants'][name]['run_hmac'] for stage in stages]
    require(values[0] == values[1]
            and ((values[1] != values[2]) == (name == 'erasure_tombstones')),
            'source_invariant_drift')
for name in ('host_leaf_der_sha256', 'host_root_pem_sha256', 'host_proxy_caddyfile_sha256'):
    require(len({stage[name] for stage in stages}) == 1, 'source_host_drift')
require(sha('source-Caddyfile') == before['host_proxy_caddyfile_sha256']
        and sha('source-host-root.crt') == before['host_root_pem_sha256'],
        'host_custody_invalid')
root, file_count = shared.caddy_root_from_tar(base / 'source-caddy-private-before.tar.gz')
require(file_count > 0 and hashlib.sha256(root).hexdigest() == sha('source-host-root.crt')
        and shared.certificate_der_sha(root)
            == before['app_snapshot']['tls_public_host_ca_sha256'],
        'host_ca_custody_invalid')
# The shared check validates member names and the CA. Consume the full gzip
# stream too, including its trailer, before handing it to the restore VM.
with gzip.open(base / 'source-caddy-private-before.tar.gz', 'rb') as stream:
    while stream.read(1024 * 1024):
        pass
require(sha('seaweedfs-4.55-linux-amd64.tar.gz')
        == 'f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c',
        's3_server_artifact_invalid')
fixture = read('m01-private.json')
receipt = fixture.get('erasure_receipt')
ledger = read('erasure-ledger.json')
require(fixture['schema'] == 1 and str(uuid.UUID(receipt)) == receipt
        and ledger['receipt'] == receipt and
        ledger['erased_visitor_id'] == fixture['people']['victim']['visitor_id'],
        'erasure_ledger_invalid')
run_key = base64.b64decode(fixture['run_key_b64'], validate=True)
require(len(run_key) == 32 and hmac.compare_digest(
    hmac.new(run_key, ledger['site_public_key'].encode(), hashlib.sha256).hexdigest(),
    fixture['site_public_key_hmac']), 'erasure_ledger_invalid')
password = (base / 'operator-password.txt').read_bytes()
require(20 <= len(password) <= 128 and b'\n' not in password,
        'operator_credential_invalid')
print(json.dumps({'handoff_valid': True, 'ordinary_backup': True,
                  'offsite_exact_bytes_verified': True, 'source_stages': 3,
                  'five_source_roles_unchanged': True, 'nine_invariants': True},
                 sort_keys=True))
