#!/usr/bin/env python3
"""Synthetic M07 timeout diagnostics with no raw helper data in output."""

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock


MODULE = Path(__file__).resolve().parent / 'diagnose-pull-gate.py'
spec = importlib.util.spec_from_file_location('m07_pull_gate_diagnostic', MODULE)
diagnostic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostic)


class PullGateDiagnosticTest(unittest.TestCase):
    def test_docker_digest_classification_is_bounded(self):
        wrapper, original, unknown = ('a' * 64, 'b' * 64, 'c' * 64)
        self.assertEqual(diagnostic.classify_docker(wrapper, wrapper, original), 'wrapper')
        self.assertEqual(diagnostic.classify_docker(original, wrapper, original), 'original')
        self.assertEqual(diagnostic.classify_docker(unknown, wrapper, original), 'other')
        self.assertEqual(diagnostic.classify_docker(unknown, wrapper, original,
                                                    mounted=False), 'unmounted')
        self.assertEqual(diagnostic.classify_docker('secret', wrapper, original), 'unavailable')

    def test_status_and_marker_reject_unbounded_values(self):
        self.assertEqual(diagnostic.bounded_status({'operation': {
            'phase': 'downloading', 'checkpoint': 'target_download_intent', 'error': None,
            'operation_id': 'private-id', 'target': 'private-reference'}}),
            ('downloading', 'target_download_intent', 'none'))
        self.assertEqual(diagnostic.bounded_status({'operation': {
            'phase': ['private'], 'checkpoint': 'private-checkpoint',
            'error': {'secret': 'private-value'}}}), ('other', 'other', 'other'))
        with self.assertRaises(ValueError):
            diagnostic.marker(observed='private-reference', host_docker='wrapper',
                              helper_docker='original', helper_gate='hidden',
                              phase='downloading', checkpoint='target_download_intent',
                              error='none')

    def test_timeout_reports_only_fixed_helper_and_mount_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gate = root / 'gate'
            gate.mkdir()
            original = root / 'docker-original'
            original.write_bytes(b'original-docker')
            wrapper = root / 'wrapper'
            wrapper.write_bytes(b'wrapper-docker')
            docker = root / 'docker'
            docker.write_bytes(wrapper.read_bytes())
            operation = root / 'operation-id.txt'
            private_id = '12345678-1234-1234-1234-123456789abc'
            operation.write_text(private_id)
            original_sha = hashlib.sha256(original.read_bytes()).hexdigest()

            def command(argv):
                if argv[0] == 'mountpoint':
                    return subprocess.CompletedProcess(argv, 0, b'')
                if argv[0] == diagnostic.HELPER:
                    value = {'operation': {'phase': 'failed_safe',
                                           'checkpoint': 'target_download_intent',
                                           'error': 'download_failed',
                                           'operation_id': private_id,
                                           'image_reference': 'private-image-reference'}}
                    return subprocess.CompletedProcess(argv, 0, json.dumps(value).encode())
                raise AssertionError(argv)

            def helper_probe(_, argv):
                if argv[0] == 'sha256sum':
                    return subprocess.CompletedProcess(argv, 0,
                        (original_sha + '  ' + str(docker) + '\n').encode())
                if argv[0] == 'test':
                    return subprocess.CompletedProcess(argv, 1, b'')
                raise AssertionError(argv)

            with (mock.patch.object(diagnostic, 'GATE', gate),
                  mock.patch.object(diagnostic, 'ORIGINAL', original),
                  mock.patch.object(diagnostic, 'DOCKER', docker),
                  mock.patch.object(diagnostic, 'WRAPPER', wrapper),
                  mock.patch.object(diagnostic, 'OPERATION', operation),
                  mock.patch.object(diagnostic, 'helper_pid', return_value='123'),
                  mock.patch.object(diagnostic, 'helper_probe', side_effect=helper_probe),
                  mock.patch.object(diagnostic, 'command', side_effect=command)):
                result = diagnostic.collect()

            self.assertEqual(result,
                'M07_PULL_GATE_DIAG observed=absent host_docker=wrapper '
                'helper_docker=original helper_gate=hidden phase=failed_safe '
                'checkpoint=target_download_intent error=download_failed')
            self.assertNotIn(private_id, result)
            self.assertNotIn(str(root), result)
            self.assertNotIn('private-image-reference', result)


if __name__ == '__main__':
    unittest.main()
