#!/usr/bin/env python3
"""Run and observe a real PostgreSQL transaction across the updater drain."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid


PROOF = Path('/var/tmp/wayfindr-m01-proof')
BRANCHES = {'timeout': 200, 'settled': 70}
TABLE = 'wayfindr_m08_writer_probe'
POSTGRES = 'wayfindr-self-hosting-postgres-1'


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def psql(sql):
    result = subprocess.run(
        ['docker', 'exec', POSTGRES, 'psql', '-X', '-A', '-t', '-v', 'ON_ERROR_STOP=1',
         '-U', 'wayfindr', '-d', 'wayfindr', '-c', sql], check=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, timeout=15)
    return result.stdout.strip()


def sessions(branch):
    name = 'wayfindr_m08_' + branch
    sql = ("SELECT COALESCE(json_agg(json_build_object('pid',pid,'state',state,"
           "'backend_type',backend_type,'wait_event',wait_event,"
           "'wait_event_type',wait_event_type,'transaction_open',xact_start IS NOT NULL)),"
           "'[]'::json) FROM pg_stat_activity WHERE datname=current_database() "
           f"AND application_name='{name}'")
    return json.loads(psql(sql))


def save(name, value):
    path = PROOF / name
    with path.open('x') as output:
        json.dump(value, output, sort_keys=True)
        output.write('\n')
    path.chmod(0o600)


def one_active(branch):
    rows = sessions(branch)
    if len(rows) != 1:
        raise RuntimeError('writer_session_not_unique')
    row = rows[0]
    if (row['state'] != 'active' or row['backend_type'] != 'client backend'
            or row['wait_event_type'] != 'Timeout' or row['wait_event'] != 'PgSleep'
            or row['transaction_open'] is not True or type(row['pid']) is not int):
        raise RuntimeError('writer_transaction_not_active')
    return row


def init():
    assert psql(f"SELECT to_regclass('public.{TABLE}') IS NULL") == 't'
    psql(f'CREATE TABLE public.{TABLE} (branch text PRIMARY KEY, committed_value integer NOT NULL)')
    assert psql(f'SELECT COUNT(*) FROM public.{TABLE}') == '0'
    save('m08-writer-init.json', {'schema': 1, 'table_initialized': True,
                                  'observed_at': now()})


def run(branch):
    sql = (f"BEGIN; INSERT INTO public.{TABLE} (branch, committed_value) "
           f"VALUES ('{branch}', 1); SELECT pg_sleep({BRANCHES[branch]}); COMMIT;")
    with (PROOF / f'm08-writer-{branch}.log').open('x') as output:
        code = subprocess.run(
            ['docker', 'exec', '-e', 'PGAPPNAME=wayfindr_m08_' + branch,
             POSTGRES, 'psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-U', 'wayfindr',
             '-d', 'wayfindr', '-c', sql], stdin=subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT, check=False,
            timeout=BRANCHES[branch] + 45).returncode
    save(f'm08-writer-{branch}-exit.json', {'exit_code': code, 'finished_at': now()})


def start(branch):
    assert (PROOF / 'm08-writer-init.json').is_file()
    assert not (PROOF / f'm08-writer-{branch}-start.json').exists()
    assert sessions(branch) == []
    with (PROOF / f'm08-writer-{branch}-runner.log').open('x') as output:
        process = subprocess.Popen([sys.executable, __file__, 'run', branch],
                                   stdin=subprocess.DEVNULL, stdout=output,
                                   stderr=subprocess.STDOUT, start_new_session=True)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError('writer_runner_exited_early')
        try:
            row = one_active(branch)
        except RuntimeError:
            time.sleep(0.5)
            continue
        save(f'm08-writer-{branch}-start.json', {
            'schema': 1, 'branch': branch, 'backend_pid': row['pid'],
            'transaction_active': True, 'sleep_seconds': BRANCHES[branch],
            'observed_at': now()})
        return
    raise RuntimeError('writer_never_became_active')


def active(branch):
    initial = json.loads((PROOF / f'm08-writer-{branch}-start.json').read_text())
    row = one_active(branch)
    assert row['pid'] == initial['backend_pid']
    save(f'm08-writer-{branch}-held.json', {
        'schema': 1, 'branch': branch, 'backend_pid': row['pid'],
        'transaction_active': True, 'observed_at': now()})


def wait(branch):
    result_path = PROOF / f'm08-writer-{branch}-exit.json'
    work = 'operator-timeout' if branch == 'timeout' else 'operator'
    operation = (PROOF / work / 'operation-id.txt').read_text().strip()
    assert str(uuid.UUID(operation)) == operation
    protection = Path('/var/lib/wayfindr-updater/protection') / operation
    deadline = time.monotonic() + BRANCHES[branch] + 40
    active_samples = 0
    while not result_path.exists() and time.monotonic() < deadline:
        if any(row['transaction_open'] for row in sessions(branch)):
            active_samples += 1
            assert not (protection / 'archive.tar.gz').exists(), 'archive_created_during_writer'
            assert not (protection / 'receipt.json').exists(), 'snapshot_recorded_during_writer'
        time.sleep(0.5)
    assert result_path.exists(), 'writer_completion_unknown'
    assert active_samples > 0, 'writer_not_monitored'
    result = json.loads(result_path.read_text())
    assert result['exit_code'] == 0, 'writer_failed'
    assert sessions(branch) == [], 'writer_backend_not_settled'
    assert psql(f"SELECT COUNT(*) FROM public.{TABLE} WHERE branch='{branch}' AND committed_value=1") == '1'
    save(f'm08-writer-{branch}-commit.json', {
        'schema': 1, 'branch': branch, 'backend_settled': True,
        'committed_row_verified': True, 'client_exit_code': 0,
        'archive_absent_during_active_writer': True,
        'active_samples': active_samples,
        'commit_observed_at': now()})


def both_committed():
    assert psql(f'SELECT COUNT(*) FROM public.{TABLE}') == '2'
    for branch in BRANCHES:
        assert psql(f"SELECT COUNT(*) FROM public.{TABLE} WHERE branch='{branch}' AND committed_value=1") == '1'
    save('m08-writers-both-committed.json', {'schema': 1, 'committed_rows': 2,
                                            'observed_at': now()})


def restored(stage):
    assert stage in {'restored', 'restored-after-boot'}
    assert psql(f'SELECT COUNT(*) FROM public.{TABLE}') == '2'
    for branch in BRANCHES:
        assert psql(f"SELECT COUNT(*) FROM public.{TABLE} WHERE branch='{branch}' AND committed_value=1") == '1'
    save('m08-' + stage + '-writers.json', {
        'schema': 1, 'stage': stage, 'committed_rows': 2,
        'machine_id': Path('/etc/machine-id').read_text().strip(),
        'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'observed_at': now()})


if __name__ == '__main__':
    assert os.geteuid() == 0 and len(sys.argv) in {2, 3}
    action = sys.argv[1]
    assert action in {'init', 'run', 'start', 'active', 'wait', 'both-committed',
                      'restored', 'restored-after-boot'}
    assert (len(sys.argv) == 3 and sys.argv[2] in BRANCHES) == (action in {'run', 'start', 'active', 'wait'})
    if action == 'init': init()
    elif action == 'both-committed': both_committed()
    elif action in {'restored', 'restored-after-boot'}: restored(action)
    else: globals()[action](sys.argv[2])
    print(json.dumps({'action': action, 'branch': sys.argv[2] if len(sys.argv) == 3 else None,
                      'passed': True}, sort_keys=True))
