#!/usr/bin/env python3
"""M05 failure probe classifies source roles without printing private values."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


MODULE = Path(__file__).resolve().parents[1] / 'm05-amd64' / 'diagnose-source-roles.py'
SPEC = importlib.util.spec_from_file_location('m05_source_role_diagnostic', MODULE)
DIAG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DIAG)
IMAGE = 'sha256:' + 'f' * 64
IDS = {role: str(index + 1) * 64 for index, role in enumerate(DIAG.ROLES)}


class M05RoleDiagnosticsTest(unittest.TestCase):
    def proof(self, root):
        (root / 'source-image.json').write_text(json.dumps({'local_image_id': IMAGE}))
        (root / 'source-roles-before.json').write_text(json.dumps({
            'source_local_image_id': IMAGE, 'roles': IDS,
        }))

    def test_distinguishes_disabled_live_restore_changed_id_and_stopped_role(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.proof(root)

            def call(*command):
                if command[:2] == ('docker', 'info'):
                    return 'false'
                if command[:2] == ('docker', 'compose'):
                    role = command[-1]
                    return '9' * 64 if role == 'web' else IDS[role]
                if command[:2] == ('docker', 'inspect'):
                    running = 'false' if command[-1] == IDS['queue'] else 'true'
                    return f'{IMAGE} {running} 42'
                raise AssertionError('unexpected read-only command')

            lines = DIAG.diagnose(root, call, lambda _pid: 'php')
            self.assertEqual(lines[0], 'M05_DOCKER_LIVE_RESTORE disabled')
            self.assertIn('M05_ROLE_DIAG role=web reason=id_changed', lines)
            self.assertIn('M05_ROLE_DIAG role=queue reason=stopped', lines)
            self.assertEqual(len(lines), 6)

    def test_untrusted_docker_output_and_missing_reference_stay_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.proof(root)

            def call(*command):
                if command[:2] == ('docker', 'info'):
                    return 'private daemon configuration'
                if command[:2] == ('docker', 'compose'):
                    return 'private session cookie'
                raise AssertionError('inspect must not receive an invalid ID')

            lines = DIAG.diagnose(root, call)
            self.assertEqual(lines[0], 'M05_DOCKER_LIVE_RESTORE invalid')
            self.assertEqual(lines[1], 'M05_ROLE_DIAG role=web reason=id_malformed')
            self.assertNotIn('private', '\n'.join(lines))
            (root / 'source-roles-before.json').unlink()
            self.assertEqual(DIAG.diagnose(root, call), [
                'M05_DOCKER_LIVE_RESTORE invalid',
                'M05_ROLE_DIAG role=all reason=reference_unavailable',
            ])


if __name__ == '__main__':
    unittest.main()
