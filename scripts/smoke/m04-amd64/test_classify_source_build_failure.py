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

    def test_report_binds_image_command_and_php_probe_without_raw_logs(self):
        container_id = 'a' * 64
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

        def fake_run(*args, timeout=10):
            if args[1] == 'ps':
                value = container_id + '\n'
            elif args[1] == 'inspect':
                value = json.dumps(image if args[2] == MODULE.IMAGE else container)
            elif args[1] == 'run':
                value = 'PHP 8.4'
            elif args[1] == 'logs':
                return SimpleNamespace(
                    returncode=0, stdout='APP_KEY=private-value; fatal error',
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
        self.assertEqual(receipt['state_error_class'], 'exec_permission')
        self.assertEqual(receipt['reverb_log_class'], 'application_error')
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


if __name__ == '__main__':
    unittest.main()
