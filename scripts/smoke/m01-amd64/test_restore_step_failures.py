#!/usr/bin/env python3
"""Exercise real restore callbacks under the wrapper's Bash `if` context."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name('run-restore.sh').read_text()
PRIVATE_DETAIL = 'guest-private-detail'
OPERATION = '11111111-1111-4111-8111-111111111111'


def function(name, following):
    start = SCRIPT.index(f'{name}() {{')
    end = SCRIPT.index(f'{following}() {{', start)
    return SCRIPT[start:end]


class RestoreStepFailures(unittest.TestCase):
    def run_callback(self, name, definition, stubs):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proof = root / 'proof'
            (proof / 'logs').mkdir(parents=True)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            for command, source in stubs.items():
                path = bin_dir / command
                path.write_text('#!/bin/sh\n' + source)
                path.chmod(0o755)
            callback = {'handoff_check': 'check_bundle',
                        'caddy_custody': 'restore_caddy_custody',
                        'archive_restore': 'restore_archive'}[name]
            commands = (
                'set -euo pipefail\n'
                f'proof={proof}\n'
                f'bundle={root / "handoff.tar.gz"}\n'
                f'harness={root / "harness"}\n'
                + function('run_step', 'check_bundle')
                + definition
                + f'run_step {name} {callback}\n'
            )
            environment = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
                               OPERATION=OPERATION,
                               CALL_LOG=str(root / 'calls'))
            result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                    text=True, env=environment, check=False)
            log = (proof / 'logs' / f'{name}.log').read_text()
            self.assertIn(PRIVATE_DETAIL, log)
            self.assertNotIn(PRIVATE_DETAIL, result.stdout + result.stderr)
            self.assertNotIn('stage passed', result.stdout)
            self.assertIn(f'restore stage failed: {name}', result.stderr)
            if name == 'handoff_check':
                self.assertFalse((proof / 'operation-id.txt').exists())
            return result.returncode, (root / 'calls').read_text() if (root / 'calls').exists() else ''

    def test_failed_bundle_extraction_stops_handoff(self):
        python = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'exit 41\n'
        )
        code, _ = self.run_callback('handoff_check',
                                    function('check_bundle', 'restore_caddy_custody'),
                                    {'python3': python})
        self.assertEqual(code, 41)

    def test_failed_private_handoff_validator_stops_handoff(self):
        python = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'case "$1" in\n'
            '  *m01-patch-handoff-check.py) exit 42 ;;\n'
            'esac\n'
            'case "${2:-}" in\n'
            '  */receipt.json) printf "%s\\n" "$OPERATION" ;;\n'
            'esac\n'
            'exit 0\n'
        )
        code, _ = self.run_callback('handoff_check',
                                    function('check_bundle', 'restore_caddy_custody'),
                                    {'python3': python})
        self.assertEqual(code, 42)

    def test_failed_caddy_archive_extraction_stops_before_mutation(self):
        stub = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "${0##*/}" >>"$CALL_LOG"\n'
            'case "${0##*/}" in\n'
            '  tar) exit 23 ;;\n'
            '  jq|cut) printf "digest\\n" ;;\n'
            '  cat) printf "127.0.0.1\\n" ;;\n'
            '  sha256sum) printf "digest  -\\n" ;;\n'
            '  openssl) printf "body\\n" ;;\n'
            'esac\n'
            'exit 0\n'
        )
        commands = ('systemctl', 'rm', 'tar', 'chown', 'install',
                    'update-ca-certificates', 'caddy', 'jq', 'cat',
                    'openssl', 'sha256sum', 'cut')
        code, calls = self.run_callback('caddy_custody',
                                        function('restore_caddy_custody', 'restore_keys'),
                                        dict.fromkeys(commands, stub))
        self.assertEqual(code, 23)
        self.assertEqual(calls.splitlines(), ['systemctl', 'rm', 'tar'])

    def test_failed_s3_seed_stops_before_archive_restore(self):
        docker = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in\n'
            '  *m01-seed-restore-s3.php*) exit 57 ;;\n'
            'esac\n'
            'exit 0\n'
        )
        start = SCRIPT.index('restore_archive() {')
        definition = SCRIPT[start:SCRIPT.index('\nrun_step handoff_check', start)]
        code, calls = self.run_callback('archive_restore', definition, {'docker': docker})
        self.assertEqual(code, 57)
        self.assertEqual(len(calls.splitlines()), 1)
        self.assertIn('m01-seed-restore-s3.php', calls)
        self.assertNotIn('wayfindr:restore', calls)


if __name__ == '__main__':
    unittest.main()
