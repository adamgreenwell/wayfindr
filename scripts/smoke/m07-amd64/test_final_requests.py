"""Final M07 evidence checks keep conflict proofs independent of browser auth."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch


HERE = Path(__file__).resolve().parent
OPERATION = '00000000-0000-4000-8000-000000000000'
PLAN = 'a' * 64
EVENT_CODES = ('operation_accepted', 'operator_started', 'backup_verified',
               'migration_intent', 'migrations_verified', 'succeeded')


def load_operator():
    spec = importlib.util.spec_from_file_location('m07_final_operator', HERE / 'operator-requests.py')
    module = importlib.util.module_from_spec(spec)
    with patch.object(Path, 'read_text', return_value='{"patch":{}}'):
        spec.loader.exec_module(module)
    return module


class FinalRequestsTest(unittest.TestCase):
    def fixture(self, root):
        work = root / 'operator'
        work.mkdir(mode=0o700)
        (root / 'native-before.json').write_text('{}')
        (work / 'operation-id.txt').write_text(OPERATION)
        (work / 'plan-id.txt').write_text(PLAN)
        archive_root = root / 'protection'
        (archive_root / OPERATION).mkdir(parents=True)
        (archive_root / OPERATION / 'archive.tar.gz').touch()
        return work, archive_root

    def test_conflict_final_uses_only_read_only_helper_commands(self):
        operator = load_operator()
        snapshot = {'active_operation': None, 'generation': 'synthetic-generation',
                    'operation': {'operation_id': OPERATION, 'plan_id': PLAN,
                                  'phase': 'succeeded', 'checkpoint': 'serving_verified',
                                  'mutation_started': True,
                                  'apply': {'migration_started': True, 'migration_verified': True},
                                  'protection': {'custody_verified': True},
                                  'events': [{'code': code} for code in EVENT_CODES]}}
        history = {'operations': [{'operation_id': OPERATION}], 'has_more': False}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, archive_root = self.fixture(root)
            argv = ['operator-requests.py', 'final', '--base', 'https://127.0.0.1:8443',
                    '--kind', 'conflict']
            with (patch.object(operator, 'PROOF', root),
                  patch.object(operator, 'ARCHIVE_ROOT', archive_root),
                  patch.object(sys, 'argv', argv),
                  patch.object(operator.os, 'umask'),
                  patch.object(operator.http.cookiejar, 'MozillaCookieJar',
                               side_effect=AssertionError('opened a user cookie jar')),
                  patch.object(operator, 'build_opener',
                               side_effect=AssertionError('opened an HTTP session')),
                  patch.object(operator.subprocess, 'check_output',
                               side_effect=map(json.dumps, (snapshot, snapshot, history))) as read,
                  redirect_stdout(io.StringIO())):
                operator.main()
            self.assertEqual(read.call_args_list, [
                call(['/usr/local/bin/wayfindr-updater', 'status', '--operation', OPERATION, '--json'],
                     text=True, stderr=subprocess.DEVNULL),
                call(['/usr/local/bin/wayfindr-updater', 'status', '--operation', OPERATION, '--json'],
                     text=True, stderr=subprocess.DEVNULL),
                call(['/usr/local/bin/wayfindr-updater', 'history', '--json'],
                     text=True, stderr=subprocess.DEVNULL),
            ])
            receipt = json.loads((root / 'operation-history.json').read_text())
            self.assertEqual(receipt['kind'], 'conflicting_operations')
            self.assertEqual(receipt['event_counts'], dict.fromkeys(EVENT_CODES, 1))
            self.assertEqual((receipt['history_count'], receipt['archive_count']), (1, 1))
            self.assertIsNone(receipt['start_replay_http'])

    def test_conflict_final_emits_fixed_failure_stage_without_a_receipt(self):
        operator = load_operator()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work, _ = self.fixture(root)
            output = io.StringIO()
            with (patch.object(operator, 'helper', side_effect=RuntimeError('private-command-output')),
                  patch.object(operator, 'PROOF', root),
                  redirect_stderr(output), self.assertRaises(RuntimeError)):
                operator.final_requests(work, 'conflict')
            self.assertFalse((root / 'operation-history.json').exists())
            self.assertEqual(output.getvalue(), 'M07_FINAL_STAGE initial_status\n')
            script = (HERE.parent / 'm01-amd64/run-source.sh').read_text()
            pattern = re.search(r"grep -aE '([^']*M07_FINAL_STAGE[^']*)'", script).group(1)
            self.assertIsNotNone(re.fullmatch(pattern, output.getvalue().strip()))
            self.assertIsNone(re.fullmatch(pattern, 'M07_FINAL_STAGE initial_status private-detail'))
            self.assertIsNone(re.fullmatch(pattern, 'M07_FINAL_STAGE private-detail'))


if __name__ == '__main__':
    unittest.main()
