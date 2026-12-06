"""Check the M08 diagnostic classifies Docker output without exposing it."""

import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'm08_service_diagnostic', Path(__file__).with_name('diagnose-service-identity.py'))
diagnostic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostic)

IDENTIFIER = 'a' * 64
IMAGE = 'sha256:' + 'b' * 64


def inspect(**changes):
    record = {'id': IDENTIFIER, 'image': IMAGE, 'running': True,
              'project': 'wayfindr-self-hosting', 'service': 'web'}
    record.update(changes)
    return json.dumps(record)


class ServiceDiagnosticTest(unittest.TestCase):
    def test_compose_id_count_and_shape(self):
        for output, expected in ((None, 'compose_unavailable'), ('', 'missing'),
                                 (IDENTIFIER + '\n' + 'c' * 64, 'multiple'),
                                 ('private-data', 'id_malformed')):
            with self.subTest(expected=expected), patch.object(diagnostic, 'capture', return_value=output):
                self.assertEqual(diagnostic.classify('web'), expected)

    def test_inspect_checks_remain_strict(self):
        for record, expected in ((None, 'inspect_unavailable'),
                                 ('not-json', 'inspect_invalid'),
                                 (inspect(id='c' * 64), 'id_mismatch'),
                                 (inspect(project='other'), 'project_mismatch'),
                                 (inspect(service='queue'), 'service_mismatch'),
                                 (inspect(running='yes'), 'running_invalid'),
                                 (inspect(image='private-image'), 'image_invalid'),
                                 (inspect(running=False), 'valid_stopped'),
                                 (inspect(), 'valid_running')):
            with self.subTest(expected=expected), patch.object(
                    diagnostic, 'capture', side_effect=[IDENTIFIER, record]):
                self.assertEqual(diagnostic.classify('web'), expected)


if __name__ == '__main__':
    unittest.main()
