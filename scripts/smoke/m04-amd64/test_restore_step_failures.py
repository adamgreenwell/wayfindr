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
COMMON_SCRIPT = Path(__file__).with_name('host-php').joinpath('common.sh').read_text()
DOCKER_FUNCTIONS = 'run_step() {' + DOCKER_SCRIPT.split('run_step() {', 1)[1].split(
    '\nrun_step handoff_check check_bundle', 1
)[0]
HOST_FUNCTIONS = 'step() {' + HOST_SCRIPT.split('step() {', 1)[1].split(
    '\nhost_preflight\n', 1
)[0]
COMMON_FUNCTIONS = 'host_preflight() {' + COMMON_SCRIPT.split('host_preflight() {', 1)[1]
PRIVATE_DETAIL = 'private-handoff-path-and-payload'


class RestoreStepFailureTests(unittest.TestCase):
    def run_case(self, *, host, label, callback, stubs, expected_status,
                 extra_shell='', common_functions=COMMON_FUNCTIONS,
                 require_private_detail=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proof = root / 'proof'
            (proof / 'logs').mkdir(parents=True)
            (proof / 'handoff').mkdir()
            app = root / 'host-app'
            app.mkdir()
            (app / '.env').write_text(
                'DB_PASSWORD=' + 'a' * 48 + '\n'
                'WAYFINDR_ATTACHMENT_S3_SECRET=' + 'b' * 48 + '\n'
                'WAYFINDR_BACKUP_S3_SECRET=' + 'c' * 48 + '\n'
            )
            (root / 'test-root').mkdir()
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
                f'HOST_TEST_ROOT={shlex.quote(str(root / "test-root"))}\n'
                'HOST_COMMIT=abc123\n'
                'HOST_ORIGIN=https://example.test\n'
                'HOST_TAG=v1.7.1\n'
                'WEED_SHA=digest\n'
            )
            functions = common_functions + HOST_FUNCTIONS if host else DOCKER_FUNCTIONS
            wrapper = 'step' if host else 'run_step'
            script = ('set -euo pipefail\n' + declarations + functions + extra_shell +
                      f'\n{wrapper} {label} {callback}\n')
            env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
                       CALL_LOG=str(root / 'calls'))
            result = subprocess.run(['bash', '-c', script], capture_output=True,
                                    text=True, env=env, check=False)
            self.assertEqual(expected_status, result.returncode,
                             result.stdout + result.stderr)
            if expected_status == 0:
                passed = 'host restore' if host else 'restore stage'
                self.assertEqual(f'M04 {passed} passed: {label}\n', result.stdout)
                self.assertEqual('', result.stderr)
            else:
                self.assertEqual('', result.stdout)
                self.assertNotIn(PRIVATE_DETAIL, result.stderr)
                if require_private_detail:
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

    def test_host_packages_stops_when_first_apt_update_fails(self):
        apt = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in *update*) exit 61 ;; esac\n'
            'exit 0\n'
        )
        stubs = dict.fromkeys(('add-apt-repository', 'update-alternatives',
                               'php8.4', 'systemctl'), 'exit 0\n')
        stubs['apt-get'] = apt
        calls = self.run_case(host=True, label='packages', callback='host_packages',
                              stubs=stubs, expected_status=1)
        self.assertEqual(['-qq update'], calls)

    def test_host_postgres_query_error_cannot_be_read_as_absent_role(self):
        runuser = (
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in\n'
            f'  *pg_roles*) printf "%s\\n" {PRIVATE_DETAIL} >&2; exit 62 ;;\n'
            '  *pg_database*) printf "1\\n" ;;\n'
            'esac\n'
            'exit 0\n'
        )
        calls = self.run_case(host=True, label='postgres', callback='host_postgres',
                              stubs={'runuser': runuser}, expected_status=1)
        self.assertEqual(1, len(calls))
        self.assertIn('pg_roles', calls[0])

    def test_host_composer_failure_stops_before_caches(self):
        php = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in */usr/bin/composer*) exit 63 ;; esac\n'
            'exit 0\n'
        )
        stubs = dict.fromkeys(('install', 'chown', 'chmod', 'runuser'), 'exit 0\n')
        stubs['git'] = 'printf "abc123\\n"\n'
        stubs['php8.4'] = php
        calls = self.run_case(host=True, label='app_install', callback='host_app_install',
                              stubs=stubs, expected_status=1,
                              extra_shell='\nbash() { return 0; }\n')
        self.assertEqual(1, len(calls))
        self.assertIn('/usr/bin/composer install', calls[0])

    def test_host_first_s3_port_failure_cannot_be_hidden_by_second_port(self):
        common = COMMON_FUNCTIONS.replace(
            '"/etc/wayfindr-m04-s3-$name.json"',
            '"$HOST_TEST_ROOT/$name.json"',
        ).replace(
            '"/etc/systemd/system/wayfindr-m04-s3-$name.service"',
            '"$HOST_TEST_ROOT/$name.service"',
        )
        systemctl = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nexit 0\n'
        shell = (
            '\nbash() { printf "%s\\n" "$*" >>"$CALL_LOG"; '
            '[[ $* == *8334* ]]; }\n'
            'sleep() { :; }\n'
        )
        calls = self.run_case(host=True, label='s3_services', callback='host_s3_services',
                              stubs={'install': 'exit 0\n', 'python3': 'exit 0\n',
                                     'systemctl': systemctl}, expected_status=1,
                              extra_shell=shell, common_functions=common)
        self.assertEqual(40, len(calls))
        self.assertTrue(all('8333' in call for call in calls))

    def test_host_curl_error_cannot_pass_even_with_success_writeout(self):
        curl = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nprintf "200 0"\nexit 64\n'
        self.run_case(host=True, label='origin_health', callback='host_health',
                      stubs={'systemctl': 'exit 0\n', 'curl': curl}, expected_status=1,
                      extra_shell='\nhost_docker_absent() { return 0; }\n')

    def test_host_docker_unit_listing_error_cannot_pass_as_absence(self):
        common = COMMON_FUNCTIONS
        for path in ('/var/lib/docker', '/etc/docker', '/etc/wayfindr-updater',
                     '/var/lib/wayfindr-updater', '/opt/wayfindr/.updater-enrolled'):
            common = common.replace(path, '$HOST_TEST_ROOT/' + path.rsplit('/', 1)[-1])
        systemctl = (
            'case "$1" in\n'
            '  list-unit-files) exit 65 ;;\n'
            '  is-active) exit 0 ;;\n'
            'esac\n'
            'exit 0\n'
        )
        command = (
            '\ncommand() {\n'
            '  if [[ $1 == -v && $2 == docker ]]; then return 1; fi\n'
            '  builtin command "$@"\n'
            '}\n'
        )
        self.run_case(host=True, label='origin_health', callback='host_health',
                      stubs={'systemctl': systemctl, 'curl': 'printf "200 0"\n'},
                      expected_status=1, common_functions=common,
                      extra_shell=command, require_private_detail=False)

    def test_host_docker_unit_listing_distinguishes_present_and_absent(self):
        common = COMMON_FUNCTIONS
        for path in ('/var/lib/docker', '/etc/docker', '/etc/wayfindr-updater',
                     '/var/lib/wayfindr-updater', '/opt/wayfindr/.updater-enrolled'):
            common = common.replace(path, '$HOST_TEST_ROOT/' + path.rsplit('/', 1)[-1])
        command = (
            '\ncommand() {\n'
            '  if [[ $1 == -v && $2 == docker ]]; then return 1; fi\n'
            '  builtin command "$@"\n'
            '}\n'
        )
        for listing, status in (('docker.service enabled enabled', 1),
                                ('ssh.service enabled enabled', 0)):
            with self.subTest(listing=listing):
                systemctl = (
                    'case "$1" in\n'
                    f'  list-unit-files) printf "%s\\n" {shlex.quote(listing)} ;;\n'
                    '  is-active) exit 0 ;;\n'
                    'esac\n'
                    'exit 0\n'
                )
                self.run_case(host=True, label='origin_health', callback='host_health',
                              stubs={'systemctl': systemctl, 'curl': 'printf "200 0"\n'},
                              expected_status=status, common_functions=common,
                              extra_shell=command, require_private_detail=False)

    def test_host_checkout_wrong_commit_stops_before_chmod(self):
        common = COMMON_FUNCTIONS.replace('/opt/wayfindr', '$HOST_TEST_ROOT/checkout')
        git = (
            f'printf "%s\\n" {PRIVATE_DETAIL} >&2\n'
            'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in\n'
            '  *"rev-parse HEAD"*) printf "wrong-commit\\n" ;;\n'
            '  *"tag --points-at HEAD"*) printf "v1.7.1\\n" ;;\n'
            'esac\n'
            'exit 0\n'
        )
        calls = self.run_case(host=True, label='public_checkout',
                              callback='host_source_checkout',
                              stubs={'git': git, 'chmod': 'exit 0\n'},
                              expected_status=1, common_functions=common)
        self.assertEqual(2, len(calls))
        self.assertIn('rev-parse HEAD', calls[-1])

    def test_host_missing_first_fixture_stops_before_later_files(self):
        common = COMMON_FUNCTIONS.replace(
            '/root/m01-amd64', '$HOST_TEST_ROOT/m01',
        ).replace('/tmp/wayfindr-m04-fixture', '$HOST_TEST_ROOT/fixture')
        install = f'printf "%s\\n" {PRIVATE_DETAIL} >&2\nexit 0\n'
        self.run_case(host=True, label='fixture_scripts',
                      callback='host_fixture_scripts',
                      stubs={'install': install, 'sed': 'exit 0\n',
                             'chmod': 'exit 0\n', 'cp': 'exit 0\n'},
                      expected_status=1, common_functions=common)

    def test_host_first_copied_fixture_chmod_failure_stops_next_copy(self):
        common = COMMON_FUNCTIONS.replace(
            '/root/m01-amd64', '$HOST_TEST_ROOT/m01',
        ).replace('/tmp/wayfindr-m04-fixture', '$HOST_TEST_ROOT/fixture')
        prepare = (
            '\nmkdir -p "$HOST_TEST_ROOT/m01"\n'
            'for name in m01-fixture.php m01-verify.php m01-snapshot.php '
            'm01-erase.php m01-seed-restore-s3.php; do\n'
            '  printf x >"$HOST_TEST_ROOT/m01/$name"\n'
            'done\n'
        )
        cp = 'printf "cp %s\\n" "$*" >>"$CALL_LOG"\nexit 0\n'
        chmod = (
            'printf "chmod %s\\n" "$*" >>"$CALL_LOG"\n'
            'case "$*" in\n'
            f'  *ensure-s3.php*) printf "%s\\n" {PRIVATE_DETAIL} >&2; exit 66 ;;\n'
            'esac\n'
            'exit 0\n'
        )
        calls = self.run_case(host=True, label='fixture_scripts',
                              callback='host_fixture_scripts',
                              stubs={'cp': cp, 'chmod': chmod}, expected_status=1,
                              common_functions=common, extra_shell=prepare)
        self.assertEqual(1, sum(call.startswith('cp ') for call in calls))
        self.assertIn('ensure-s3.php', calls[-1])
        self.assertFalse(any('verify-backup.php' in call for call in calls))

    def test_host_worker_unit_write_error_stops_before_service_enable(self):
        common = COMMON_FUNCTIONS.replace(
            '"/etc/systemd/system/wayfindr-m04-$name.service"',
            '"$HOST_TEST_ROOT/wayfindr-m04-$name.service"',
        )
        systemctl = 'printf "%s\\n" "$*" >>"$CALL_LOG"\nexit 0\n'
        calls = self.run_case(host=True, label='workers', callback='host_workers',
                              stubs={'systemctl': systemctl}, expected_status=1,
                              common_functions=common,
                              extra_shell=f'\nHOST_TEST_ROOT=$HOST_TEST_ROOT/{PRIVATE_DETAIL}\n')
        self.assertEqual([], calls)


if __name__ == '__main__':
    unittest.main()
