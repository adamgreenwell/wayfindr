#!/usr/bin/env python3
"""Project the observer's private published-helper binding to bounded evidence."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path


PROOF = Path('/var/tmp/wayfindr-m01-proof')
MARKER = Path('/var/lib/wayfindr-updater/qualification/disposable.json')
SOURCE_TAG = 'v1.6.0'
SOURCE_COMMIT = '93903d38702a60a8ccde979030c8417982cbcfdd'
TARGET_TAG = 'v1.7.0'
TARGET_COMMIT = '4b9c621da22c8528173fb585d324ba4afd958f19'
HELPER_TAG = 'v1.7.2'
HELPER_COMMIT = '91d020ec85091bf3269a70feea65f0bd0b625897'
BUNDLE = '78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c'


def project(marker, upgrade, completion):
    assert marker['schema'] == 2 and marker['purpose'] == 'disposable-update-qualification'
    assert (marker['source']['tag'], marker['source']['commit']) == (SOURCE_TAG, SOURCE_COMMIT)
    assert (marker['target']['tag'], marker['target']['commit']) == (TARGET_TAG, TARGET_COMMIT)
    binding = marker['helper']
    source, selected = binding['source'], binding['selected']
    assert (source['tag'], source['commit'], source['helper_version'], source['protocol']) == (
        SOURCE_TAG, SOURCE_COMMIT, '0.11.0', 1)
    assert (selected['tag'], selected['commit'], selected['helper_version'],
            selected['protocol'], selected['bundle_sha256']) == (
                HELPER_TAG, HELPER_COMMIT, '0.11.1', 1, BUNDLE)
    assert upgrade['schema'] == 1 and upgrade['from_helper_version'] == '0.11.0'
    assert upgrade['helper_version'] == '0.11.1' and upgrade['protocol'] == 1
    assert upgrade['bundle_sha256'] == BUNDLE
    assert upgrade['transaction_id'] == binding['transaction_id']
    assert upgrade['preserved'] is True and upgrade['application_changed'] is False
    assert isinstance(binding['receipt_sha256'], str) and len(binding['receipt_sha256']) == 64
    assert completion['transaction_id'] == binding['transaction_id']
    assert completion['helper_version'] == '0.11.1'
    completed = completion['observed_at']
    assert isinstance(completed, str) and len(completed) == 20
    assert datetime.strptime(completed, '%Y-%m-%dT%H:%M:%SZ').replace(
        tzinfo=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') == completed
    return {
        'source_release_tag': SOURCE_TAG,
        'source_release_commit': SOURCE_COMMIT,
        'helper_release_tag': HELPER_TAG,
        'helper_release_commit': HELPER_COMMIT,
        'from_helper_version': '0.11.0',
        'to_helper_version': '0.11.1',
        'helper_bundle_sha256': BUNDLE,
        'publication_verified': True,
        'upgrade_transaction_id': binding['transaction_id'],
        'upgrade_receipt_sha256': binding['receipt_sha256'],
        'installed_bundle_sha256': selected['bundle_sha256'],
        'preserved': True,
        'application_changed': False,
        'upgrade_completed_at': completed,
    }


def main():
    os.umask(0o077)
    assert not MARKER.is_symlink() and MARKER.is_file() and MARKER.stat().st_mode & 0o077 == 0
    marker = json.loads(MARKER.read_text())
    upgrade = json.loads((PROOF / 'helper-upgrade.json').read_text())
    completion = json.loads((PROOF / 'm15-upgrade-complete.json').read_text())
    output = project(marker, upgrade, completion)
    path = PROOF / 'm15-helper-provenance.json'
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as target:
        target.write(json.dumps(output, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'published_helper_binding_verified': True}, sort_keys=True))


if __name__ == '__main__':
    main()
