#!/usr/bin/env python3
"""Project only a fixed cause from the original private backup command log."""

from pathlib import Path
import re
import sys


REASONS = frozenset({'offsite_upload', 'managed_update_busy', 'database_dump',
                     'destination', 'archive', 'attachment', 'post_archive',
                     'backup_body_unclassified', 'backup_preflight', 'command_failure'})


def classify(raw):
    # Same precedence and published-command markers as M03's ordinary backup.
    if 'Offsite upload to [backups] FAILED:' in raw:
        return 'offsite_upload'
    if 'managed_update_busy' in raw:
        return 'managed_update_busy'
    if 'pg_dump failed:' in raw:
        return 'database_dump'
    if re.search(r'Backup destination is not writable:|Could not create (working directory|backup archive directory):', raw):
        return 'destination'
    if re.search(r'Archiving failed:|Could not (finalize backup archive|completely write the backup manifest)', raw):
        return 'archive'
    if re.search(r'Could not (read attachment binary|fully stage attachment binary)', raw):
        return 'attachment'
    if 'Backup archive written:' in raw:
        return 'post_archive'
    if 'Writing Wayfindr backup to ' in raw:
        return 'backup_body_unclassified'
    if 'Backup failed:' in raw:
        return 'backup_preflight'
    return 'command_failure'


def private_tail(path):
    with path.open('rb') as source:
        source.seek(0, 2)
        source.seek(max(0, source.tell() - 65536))
        return source.read(65536).decode('utf-8', errors='replace')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(2)
    try:
        reason = classify(private_tail(Path(sys.argv[1])))
    except OSError:
        reason = 'command_failure'
    assert reason in REASONS
    print(f'M06_BACKUP_REASON {reason}')
