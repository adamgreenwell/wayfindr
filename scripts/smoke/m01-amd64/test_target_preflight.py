#!/usr/bin/env python3
"""Exercise the target cache gate and bounded preflight failure marker."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


DIRECTORY = Path(__file__).parent
GATE = DIRECTORY / 'check-target-preflight.sh'
SOURCE = (DIRECTORY / 'run-source.sh').read_text()
PREFLIGHT = (DIRECTORY / 'verify-preflight-patch.sh').read_text()
IMAGE_ID = 'sha256:' + 'a' * 64


class TargetPreflight(unittest.TestCase):
    def run_gate(self, span, *, receipt_present=False, cached=False, image_id=IMAGE_ID):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = root / 'target-image.json'
            if receipt_present:
                receipt.write_text(json.dumps({'local_image_id': IMAGE_ID}) + '\n')
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            docker = bin_dir / 'docker'
            docker.write_text(
                '#!/bin/sh\n'
                'printf "%s\\n" "$*" >>"$CALL_LOG"\n'
                '[ "$1" = image ] && [ "$2" = inspect ] || exit 70\n'
                '[ "$MOCK_IMAGE_CACHED" = true ] || exit 1\n'
                'if [ "${4:-}" = --format ]; then printf "%s\\n" "$MOCK_IMAGE_ID"; fi\n'
            )
            docker.chmod(0o755)
            env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
                       CALL_LOG=str(root / 'calls'),
                       MOCK_IMAGE_CACHED='true' if cached else 'false',
                       MOCK_IMAGE_ID=image_id)
            result = subprocess.run(['bash', str(GATE), span, str(receipt),
                                     'ghcr.io/adamgreenwell/wayfindr:1.7.1@sha256:target'],
                                    capture_output=True, text=True, env=env, check=False)
            calls = (root / 'calls').read_text().splitlines() if (root / 'calls').exists() else []
            return result, calls

    def test_failure_span_requires_missing_receipt_and_uncached_image(self):
        result, calls = self.run_gate('failures')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'deferred\n')
        self.assertEqual(len(calls), 1)
        self.assertNotIn('--format', calls[0])

    def test_failure_span_refuses_premature_receipt(self):
        result, calls = self.run_gate('failures', receipt_present=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')
        self.assertEqual(calls, [])

    def test_failure_span_refuses_cached_target(self):
        result, calls = self.run_gate('failures', cached=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')
        self.assertEqual(len(calls), 1)

    def test_normal_span_requires_matching_local_image(self):
        result, calls = self.run_gate('patch', receipt_present=True, cached=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'ready\n')
        self.assertEqual(len(calls), 1)
        self.assertIn('--format', calls[0])

        result, _ = self.run_gate('patch', receipt_present=True, cached=True,
                                  image_id='sha256:' + 'b' * 64)
        self.assertNotEqual(result.returncode, 0)
        result, calls = self.run_gate('patch', cached=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, [])

    def test_preflight_receipt_defers_only_uncached_target(self):
        final_command = PREFLIGHT[PREFLIGHT.index('jq -n --arg app_url "$app_url"'):]
        for span in ('failures', 'patch'):
            with self.subTest(span=span), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                fixtures = {
                    'guest-https.json': {'guest_https': {'status': 200}},
                    'runtime.json': {'store': 'classic overlay2'},
                    'source-image.json': {'local_image_id': IMAGE_ID},
                    'source-php-https.json': {'php_https': {'status': 200}},
                    'source-wss.json': {'configured_wss': {'peer_verification': True}},
                    'source-services.json': {'web': 'running'},
                }
                if span == 'patch':
                    fixtures['target-image.json'] = {'local_image_id': IMAGE_ID}
                    fixtures['target-php-https.json'] = {'php_https': {'status': 200}}
                for name, value in fixtures.items():
                    (root / name).write_text(json.dumps(value) + '\n')
                args = ("target_receipt_args=(--argjson target '[]' --argjson target_php '[]')"
                        if span == 'failures' else
                        'target_receipt_args=(--slurpfile target "$proof_dir/target-image.json" '
                        '--slurpfile target_php "$proof_dir/target-php-https.json")')
                commands = ('set -euo pipefail\n' + f'proof_dir={root}\n'
                            + 'app_url=https://127.0.0.1:8443\n'
                            + f'release_span={span}\n{args}\n{final_command}')
                result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                        text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = json.loads((root / 'preflight.json').read_text())
                self.assertTrue(receipt['wss']['peer_verification'])
                self.assertEqual(receipt['source_php']['status'], 200)
                self.assertIs(receipt['target_probe_deferred'], span == 'failures')
                if span == 'failures':
                    self.assertIsNone(receipt['target_image'])
                    self.assertIsNone(receipt['target_php'])
                else:
                    self.assertEqual(receipt['target_image']['local_image_id'], IMAGE_ID)
                    self.assertEqual(receipt['target_php']['status'], 200)

    def test_rejected_target_cache_state_emits_fixed_stage(self):
        trap = next(line for line in PREFLIGHT.splitlines() if line.startswith("trap 'status=$?;"))
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'target-image.json'
            receipt.write_text(json.dumps({'local_image_id': IMAGE_ID}) + '\n')
            commands = ('set -euo pipefail\nstage=target_cache_state\n' + trap + '\n'
                        + f'target_probe=$(bash {GATE} failures {receipt} '
                        'ghcr.io/adamgreenwell/wayfindr:1.7.1@sha256:target)\n')
            result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                    text=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr.strip(),
                             'M01_PREFLIGHT_STAGE target_cache_state exit=1')

    def test_only_fixed_stage_marker_leaves_private_log(self):
        start = SOURCE.index('run_step() {')
        end = SOURCE.index('\nif [[ ${1:-} == resume ]]', start)
        wrapper = SOURCE[start:end]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'logs').mkdir()
            probe = root / 'probe.sh'
            probe.write_text(
                '#!/bin/sh\n'
                'printf "%s\\n" "private certificate detail" >&2\n'
                'printf "%s\\n" "M01_PREFLIGHT_STAGE host_tls exit=60" >&2\n'
                'printf "%s\\n" "M01_PREFLIGHT_STAGE secret_detail exit=60" >&2\n'
                'exit 60\n'
            )
            probe.chmod(0o755)
            commands = f'set -euo pipefail\nproof={root}\n{wrapper}\nrun_step origin_preflight {probe}\n'
            result = subprocess.run(['bash', '-c', commands], capture_output=True,
                                    text=True, check=False)
            self.assertEqual(result.returncode, 60)
            self.assertIn('M01_PREFLIGHT_STAGE host_tls exit=60', result.stderr)
            self.assertNotIn('private certificate detail', result.stderr)
            self.assertNotIn('secret_detail', result.stderr)
            self.assertIn('private certificate detail',
                          (root / 'logs' / 'origin_preflight.log').read_text())


if __name__ == '__main__':
    unittest.main()
