#!/usr/bin/env python3
"""Exercise M04 restore callbacks inside their real Bash step wrappers."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


DOCKER_SCRIPT = Path(__file__).with_name('run-restore-docker.sh').read_text()
HOST_SCRIPT = Path(__file__).with_name('host-php').joinpath('run-restore.sh').read_text()
DOCKER_FUNCTIONS = 'run_step() {' + DOCKER_SCRIPT.split('run_step() {', 1)[1].split(
    '\nrun_step handoff_check check_bundle', 1
)[0]
HOST_FUNCTIONS = 'step() {' + HOST_SCRIPT.split('step() {', 1)[1].split(
    '\nhost_preflight\n', 1
)[0]
PRIVATE_DETAIL = 'private-handoff-path-and-payload'


class RestoreStepFailureTests(unittest.TestCase):
    def run_case(self, *, host, label, callback, stubs, expected_status):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proof = root / 'proof'
            (proof / 'logs').mkdir(parents=True)
            (proof / 'handoff').mkdir()
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            for command, source in stubs.items():
                stub = bin_dir / command
                stub.write_text('#!/bin/sh\n' + source)
                stub.chmod(0o755)
            declarations = (
                f'proof={shlex.quote(str(proof))}\n'
                f'bundle={shlex.quote(str(root / "handoff.tar.gz"))}\n'
                f'harness={shlex.quote(str(root / "harness"))}\n'
                f'm01={shlex.quote(str(root / "m01"))}\n'
                'owner=external-docker\n'
                f'HOST_PROOF={shlex.quote(str(proof))}\n'
                f'HOST_HARNESS={shlex.quote(str(root / "host-harness"))}\n'
                f'HOST_APP={shlex.quote(str(root / "host-app"))}\n'
                'HOST_COMMIT=abc123\n'
                'HOST_ORIGIN=https://example.test\n'
            )
            functions = HOST_FUNCTIONS if host else DOCKER_FUNCTIONS
            wrapper = 'step' if host else 'run_step'
            script = ('set -euo pipefail\n' + declarations + functions +
                      f'\n{wrapper} {label} {callback}\n')
            env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
                       CALL_LOG=str(root / 'calls'))
            result = subprocess.run(['bash', '-c', script], capture_output=True,
                                    text=True, env=env, check=False)
            self.assertEqual(expected_status, result.returncode,
                             result.stdout + result.stderr)
            self.assertEqual('', result.stdout)
            self.assertNotIn(PRIVATE_DETAIL, result.stderr)
            self.assertIn(PRIVATE_DETAIL, (proof / 'logs' / f'{label}.log').read_text())
            expected_public = (f'M04 host restore failed: {label}\n' if host else
                               f'M04 restore stage failed: {label} (exit {expected_status}).\n')
            self.assertEqual(expected_public, result.stderr)
            calls = root / 'calls'
            return calls.read_text().splitlines() if calls.exists() else []

    def test_docker_extractor_failure_stops_before_validator(self):
        python = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "${1##*/}" >>"$CALL_LOG"\n'
            'case "$1" in *extract-handoff.py) exit 41 ;; esac\n'
            'exit 0\n'
        )
        calls = self.run_case(host=False, label='handoff_check', callback='check_bundle',
                              stubs={'python3': python}, expected_status=41)
        self.assertEqual(['extract-handoff.py'], calls)

    def test_host_handoff_validator_failure_stops_before_other_checks(self):
        python = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nexit 42\n'
        stubs = {
            'python3': python,
            'grep': 'exit 0\n',
            'jq': 'case "$2" in .machine_id) printf "source-id\\n" ;; .archive_sha256) printf "digest\\n" ;; esac\n',
            'sha256sum': 'printf "digest  -\\n"\n',
            'cat': 'printf "guest-id\\n"\n',
        }
        self.run_case(host=True, label='handoff_check', callback='check_handoff',
                      stubs=stubs, expected_status=1)

    def test_host_missing_machine_id_cannot_pass_identity_mismatch(self):
        jq = (
            'case "$2" in\n'
            '  .archive_sha256) printf "digest\\n" ;;\n'
            '  .machine_id)\n'
            '    case "$3" in\n'
            f'      */native-before.json) printf "%s\\n" {PRIVATE_DETAIL} >&2; exit 43 ;;\n'
            '      *) printf "source-id\\n" ;;\n'
            '    esac ;;\n'
            'esac\n'
            'exit 0\n'
        )
        stubs = {
            'python3': 'exit 0\n',
            'grep': 'exit 0\n',
            'jq': jq,
            'sha256sum': 'printf "digest  -\\n"\n',
            'cat': 'printf "guest-id\\n"\n',
        }
        self.run_case(host=True, label='handoff_check', callback='check_handoff',
                      stubs=stubs, expected_status=1)

    def test_docker_caddy_extract_failure_stops_before_service_start(self):
        common = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s %s\\n" "${0##*/}" "$*" >>"$CALL_LOG"\n'
            'case "${0##*/}" in tar) exit 44 ;; esac\n'
            'exit 0\n'
        )
        commands = ('systemctl', 'rm', 'tar', 'chown', 'install',
                    'update-ca-certificates', 'caddy')
        calls = self.run_case(host=False, label='caddy_custody', callback='restore_caddy',
                              stubs=dict.fromkeys(commands, common), expected_status=44)
        self.assertEqual(['systemctl', 'rm', 'tar'], [line.split(' ', 1)[0] for line in calls])
        self.assertNotIn('systemctl start caddy', calls)

    def test_host_caddy_extract_failure_stops_before_service_start(self):
        common = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s %s\\n" "${0##*/}" "$*" >>"$CALL_LOG"\n'
            'case "${0##*/}" in python3) exit 45 ;; esac\n'
            'exit 0\n'
        )
        commands = ('systemctl', 'rm', 'python3', 'chown', 'cp', 'chmod',
                    'install', 'update-ca-certificates', 'caddy')
        calls = self.run_case(host=True, label='caddy_custody',
                              callback='restore_caddy_data',
                              stubs=dict.fromkeys(commands, common), expected_status=1)
        self.assertEqual(['systemctl', 'rm', 'python3'],
                         [line.split(' ', 1)[0] for line in calls])
        self.assertNotIn('systemctl start caddy', calls)

    def test_docker_s3_seed_failure_stops_before_archive_restore(self):
        docker = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in *m01-seed-restore-s3.php*) exit 57 ;; esac\n'
            'exit 0\n'
        )
        calls = self.run_case(host=False, label='ordinary_restore', callback='restore_archive',
                              stubs={'docker': docker}, expected_status=57)
        self.assertEqual(1, len(calls))
        self.assertIn('m01-seed-restore-s3.php', calls[0])
        self.assertNotIn('wayfindr:restore', calls[0])

    def test_docker_warning_scan_error_cannot_pass_as_absence(self):
        docker = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nexit 0\n'
        grep = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nexit 2\n'
        self.run_case(host=False, label='ordinary_restore', callback='restore_archive',
                      stubs={'docker': docker, 'grep': grep}, expected_status=1)


if __name__ == '__main__':
    unittest.main()
