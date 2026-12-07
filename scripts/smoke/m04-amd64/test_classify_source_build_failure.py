#!/usr/bin/env python3
"""Exercise the fixed public categories for private source-build failures."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name('classify_source_build_failure.py')
SPEC = importlib.util.spec_from_file_location('m04_source_build_failure', MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SourceBuildFailureTests(unittest.TestCase):
    def test_categories_do_not_echo_private_details(self):
        self.assertEqual(
            MODULE.classify('OCI runtime: exec: wayfindr-entrypoint: permission denied'),
            'exec_permission',
        )
        self.assertEqual(
            MODULE.classify('APP_KEY=private-value; /storage/logs: Permission denied'),
            'storage_permission',
        )
        self.assertEqual(
            MODULE.classify('SQLSTATE connection refused; password=private-value'),
            'dependency',
        )
        self.assertEqual(MODULE.classify(''), 'empty')
        self.assertEqual(
            MODULE.permission_target(
                'secret-token; exec wayfindr-entrypoint: permission denied'
            ), 'entrypoint',
        )
        self.assertEqual(
            MODULE.permission_target('private; env: bash: Permission denied'),
            'bash_interpreter',
        )
        self.assertEqual(
            MODULE.permission_target('private; php artisan: Permission denied'),
            'artisan',
        )
        self.assertEqual(
            MODULE.permission_target(
                'private path: Permission denied\n'
                'exec wayfindr-entrypoint: Permission denied'
            ), 'entrypoint',
        )
        self.assertEqual(
            MODULE.permission_target(
                'wayfindr-entrypoint: line 42: exec: php: Permission denied'
            ), 'php_binary',
        )
        real_bash = (
            'wayfindr-entrypoint: line 42: exec: php: '
            'cannot execute: Permission denied'
        )
        self.assertEqual(MODULE.permission_target(real_bash), 'php_binary')
        self.assertEqual(MODULE.classify(real_bash), 'exec_permission')
        self.assertEqual(
            MODULE.permission_target(
                'wayfindr-entrypoint: line 12: '
                '/app/apps/server/storage/framework/cache: Permission denied'
            ), 'storage',
        )
        self.assertEqual(
            MODULE.classify(
                'wayfindr-entrypoint: line 12: '
                '/app/apps/server/storage/framework/cache: Permission denied'
            ), 'storage_permission',
        )
        self.assertEqual(MODULE.permission_target('private-value'), 'none')

    def test_report_binds_image_command_and_php_probe_without_raw_logs(self):
        container_id = 'a' * 64
        web_id = 'c' * 64
        image_id = 'sha256:' + 'b' * 64
        image = [{'Id': image_id, 'Architecture': 'amd64'}]
        container = [{
            'Image': image_id,
            'Config': {
                'Entrypoint': ['wayfindr-entrypoint'],
                'Cmd': MODULE.EXPECTED_COMMAND,
            },
            'State': {'Error': 'OCI runtime exec: secret-path: permission denied'},
        }]

        commands = []

        def fake_run(*args, timeout=10):
            commands.append(args)
            if args[1] == 'ps':
                value = (web_id if args[-1].endswith('service=web')
                         else container_id) + '\n'
            elif args[1] == 'inspect':
                value = json.dumps(image if args[2] == MODULE.IMAGE else container)
            elif args[1] == 'run':
                value = 'PHP 8.4'
            elif args[1] == 'compose':
                value = json.dumps({
                    'storage_root': True,
                    'framework_cache': True,
                    'bootstrap_cache': True,
                })
            elif args[1] == 'logs':
                return SimpleNamespace(
                    returncode=0,
                    stdout=('APP_KEY=private-value; exec: wayfindr-entrypoint: '
                            'permission denied' if args[-1] == web_id
                            else 'APP_KEY=private-value; fatal error'),
                    stderr='',
                )
            else:
                self.fail(f'unexpected Docker command: {args}')
            return SimpleNamespace(returncode=0, stdout=value, stderr='')

        with patch.object(MODULE, 'run', side_effect=fake_run):
            receipt = MODULE.report()
        self.assertEqual(receipt['container'], 'found')
        self.assertEqual(receipt['image_architecture'], 'amd64')
        self.assertTrue(receipt['container_image_matches_built'])
        self.assertTrue(receipt['entrypoint_matches'])
        self.assertTrue(receipt['command_matches'])
        self.assertEqual(receipt['php_probe'], 'passed')
        self.assertEqual(receipt['entrypoint_executable'], 'yes')
        self.assertEqual(receipt['image_entrypoint_probe'], 'passed')
        self.assertEqual(receipt['image_entrypoint_exit'], 'zero')
        self.assertEqual(receipt['env_interpreter_probe'], 'passed')
        self.assertEqual(receipt['bash_entrypoint_probe'], 'passed')
        self.assertEqual(receipt['bash_probe'], 'passed')
        self.assertEqual(receipt['mounted_storage_probe'], 'passed')
        self.assertEqual(receipt['mounted_storage_exit'], 'zero')
        self.assertEqual(receipt['mounted_storage_checks'], {
            'storage_root': 'writable',
            'framework_cache': 'writable',
            'bootstrap_cache': 'writable',
        })
        compose_calls = [args for args in commands if args[:2] == ('docker', 'compose')]
        self.assertEqual(len(compose_calls), 1)
        for args in compose_calls:
            self.assertIn('/opt/wayfindr/.env', args)
            self.assertIn('/opt/wayfindr/compose.yml', args)
            self.assertIn('--no-deps', args)
            self.assertIn('-T', args)
            self.assertIn('reverb', args)
        self.assertIn('--entrypoint', compose_calls[0])
        self.assertIn('php', compose_calls[0])
        self.assertIn('storage/framework/cache', compose_calls[0][-1])
        self.assertIn('is_writable', compose_calls[0][-1])
        self.assertNotIn('mkdir', compose_calls[0][-1])
        self.assertNotIn('wayfindr-entrypoint', compose_calls[0])
        image_entrypoint_calls = [
            args for args in commands
            if args[:2] == ('docker', 'run') and args[-1] == '/usr/bin/true'
            and '--entrypoint' not in args
        ]
        self.assertEqual(len(image_entrypoint_calls), 1)
        self.assertIn('WAYFINDR_AUTO_MIGRATE=0', image_entrypoint_calls[0])
        self.assertNotIn('--mount', image_entrypoint_calls[0])
        self.assertNotIn('--volume', image_entrypoint_calls[0])
        self.assertNotIn('--volumes-from', image_entrypoint_calls[0])
        bash_entrypoint_calls = [
            args for args in commands
            if args[:2] == ('docker', 'run')
            and '/usr/local/bin/wayfindr-entrypoint' in args
        ]
        self.assertEqual(len(bash_entrypoint_calls), 1)
        self.assertIn('WAYFINDR_AUTO_MIGRATE=0', bash_entrypoint_calls[0])
        self.assertNotIn('--mount', bash_entrypoint_calls[0])
        env_calls = [
            args for args in commands
            if args[:2] == ('docker', 'run') and '/usr/bin/env' in args
        ]
        self.assertEqual(len(env_calls), 1)
        self.assertNotIn('--mount', env_calls[0])
        self.assertEqual(receipt['state_error_class'], 'exec_permission')
        self.assertEqual(receipt['reverb_log_class'], 'application_error')
        self.assertEqual(receipt['reverb_permission_target'], 'none')
        self.assertEqual(receipt['web_log_class'], 'exec_permission')
        self.assertEqual(receipt['web_permission_target'], 'entrypoint')
        text = json.dumps(receipt)
        self.assertNotIn('private-value', text)
        self.assertNotIn('secret-path', text)

    def test_unexpected_docker_data_cannot_escape(self):
        with patch.object(MODULE, 'report', side_effect=ValueError('private-value')):
            receipt = MODULE.bounded_report()
        self.assertEqual(receipt, {'schema': 1, 'diagnostic': 'unavailable'})
        self.assertNotIn('private-value', json.dumps(receipt))

    def test_missing_container_stays_bounded(self):
        with patch.object(
            MODULE, 'run',
            return_value=SimpleNamespace(returncode=0, stdout='', stderr=''),
        ):
            receipt = MODULE.report()
        self.assertEqual(receipt['container'], 'missing')
        self.assertEqual(receipt['php_probe'], 'unavailable')
        self.assertEqual(receipt['reverb_log_class'], 'unavailable')
        self.assertEqual(receipt['image_entrypoint_probe'], 'unavailable')
        self.assertEqual(receipt['env_interpreter_probe'], 'unavailable')
        self.assertEqual(receipt['bash_entrypoint_probe'], 'unavailable')
        self.assertEqual(receipt['mounted_storage_probe'], 'unavailable')
        self.assertEqual(receipt['mounted_storage_checks'], {
            'storage_root': 'unavailable',
            'framework_cache': 'unavailable',
            'bootstrap_cache': 'unavailable',
        })

    def test_failed_probes_only_report_fixed_categories(self):
        container_id = 'a' * 64
        image_id = 'sha256:' + 'b' * 64
        image = [{'Id': image_id, 'Architecture': 'amd64'}]
        container = [{
            'Image': image_id,
            'Config': {'Entrypoint': ['wayfindr-entrypoint'],
                       'Cmd': MODULE.EXPECTED_COMMAND},
            'State': {'Error': ''},
        }]

        def fake_run(*args, timeout=10):
            if args[1] == 'ps':
                value = '' if args[-1].endswith('service=web') else container_id
                return SimpleNamespace(returncode=0, stdout=value, stderr='')
            if args[1] == 'inspect':
                value = image if args[2] == MODULE.IMAGE else container
                return SimpleNamespace(returncode=0, stdout=json.dumps(value), stderr='')
            if args[1] == 'run':
                if '-v' in args:
                    return SimpleNamespace(returncode=0, stdout='PHP 8.4', stderr='')
                return SimpleNamespace(
                    returncode=126, stdout='',
                    stderr='password=private-value; permission denied',
                )
            if args[1] == 'compose':
                return SimpleNamespace(
                    returncode=126, stdout='',
                    stderr='password=private-value; permission denied',
                )
            if args[1] == 'logs':
                return SimpleNamespace(
                    returncode=0, stdout='',
                    stderr='APP_KEY=private-value; exec wayfindr-entrypoint: '
                           'permission denied',
                )
            self.fail(f'unexpected Docker command: {args}')

        with patch.object(MODULE, 'run', side_effect=fake_run):
            receipt = MODULE.report()
        self.assertEqual(receipt['entrypoint_executable'], 'unavailable')
        self.assertEqual(receipt['image_entrypoint_probe'], 'failed')
        self.assertEqual(receipt['image_entrypoint_exit'], 'exec_denied')
        self.assertEqual(receipt['image_entrypoint_error_class'], 'permission')
        self.assertEqual(receipt['env_interpreter_probe'], 'failed')
        self.assertEqual(receipt['bash_entrypoint_probe'], 'failed')
        self.assertEqual(receipt['bash_probe'], 'failed')
        self.assertEqual(receipt['mounted_storage_probe'], 'failed')
        self.assertEqual(receipt['mounted_storage_exit'], 'exec_denied')
        self.assertEqual(receipt['mounted_storage_error_class'], 'permission')
        self.assertEqual(receipt['mounted_storage_checks']['storage_root'], 'unavailable')
        self.assertEqual(receipt['reverb_permission_target'], 'entrypoint')
        self.assertEqual(receipt['web_log_class'], 'unavailable')
        self.assertNotIn('private-value', json.dumps(receipt))

    def test_storage_check_output_is_bounded_to_fixed_booleans(self):
        result = lambda value, code=1: SimpleNamespace(
            stdout=value, stderr='secret=private-value', returncode=code,
        )
        self.assertEqual(MODULE.storage_checks(result(json.dumps({
            'storage_root': True,
            'framework_cache': False,
            'bootstrap_cache': True,
        })))['framework_cache'], 'not_writable')
        for private in (
            '{"storage_root": true, "framework_cache": true, "bootstrap_cache": true, '
            '"secret": "private-value"}',
            'private-value',
            json.dumps({'storage_root': 1, 'framework_cache': True,
                        'bootstrap_cache': True}),
        ):
            self.assertEqual(set(MODULE.storage_checks(result(private)).values()),
                             {'unavailable'})
        self.assertEqual(MODULE.probe_exit(result('', 127)), 'missing_command')
        self.assertEqual(MODULE.probe_exit(result('', 99)), 'other')


if __name__ == '__main__':
    unittest.main()
