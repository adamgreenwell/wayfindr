#!/usr/bin/env python3
"""Verify the actual skipped public release with scoped API authentication."""
import importlib.util
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

root = Path('/root/m01-amd64')
proof = Path('/var/tmp/wayfindr-m01-proof')
pair = json.loads((root / 'release-pairs.json').read_text())['skipped']
distribution = Path('/root/wayfindr-target-distribution')
fetch_path = root / 'scoped-public-fetch.py'
preflight_path = distribution / 'scripts/self-host/update_vm_preflight.py'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

fetch = load('m02_scoped_fetch', fetch_path)
preflight = load('m02_published_preflight', preflight_path)
token = (root / 'github-api-token').read_text(encoding='ascii')
report = preflight.assess(pair['source_tag'], pair['skipped_tag'],
                          fetch=lambda url: fetch.public_fetch(url, api_token=token))
path = proof / 'skipped-preflight-private.json'
if path.exists():
    raise SystemExit('Refusing to overwrite the skipped-release preflight.')
path.write_text(json.dumps(report, sort_keys=True) + '\n')
path.chmod(0o600)
if (report['status'] != 'ready' or report['reasons']
        or report['source']['tag'] != pair['source_tag']
        or report['source']['commit'] != pair['source_commit']
        or report['source']['image_digest'] != pair['source_index']
        or report['target']['tag'] != pair['skipped_tag']
        or report['target']['commit'] != pair['skipped_commit']
        or report['target']['image_digest'] != pair['skipped_index']):
    raise SystemExit('Published skipped release identity was not verified.')
public = {
    'schema': 1, 'status': 'ready',
    'observed_at_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    'source_tag': pair['source_tag'], 'source_commit': pair['source_commit'],
    'source_index': pair['source_index'],
    'skipped_tag': pair['skipped_tag'], 'skipped_commit': pair['skipped_commit'],
    'skipped_index': pair['skipped_index'],
    'skipped_manifest_sha256': report['target']['manifest_sha256'],
    'public_release_metadata': report['verification']['public_release_metadata'],
    'source_tree_declarations': report['verification']['source_tree_declarations'],
    'private_preflight_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
}
public_path = proof / 'skipped-published.json'
if public_path.exists():
    raise SystemExit('Refusing to overwrite the skipped-release receipt.')
public_path.write_text(json.dumps(public, sort_keys=True) + '\n')
public_path.chmod(0o600)
print('Published source and skipped intermediate release identities verified.')
