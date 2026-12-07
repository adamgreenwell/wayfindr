"""A failed host-PHP cold-boot observation exports only a fixed reason."""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
HOST = ROOT / 'host-php'
EMITTER = HOST / 'emit-observe-reason.sh'
POSTBOOT = HOST / 'postboot-backup-readback.sh'
SPEC = importlib.util.spec_from_file_location('m04_host_observe', HOST / 'observe.py')
observe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(observe)


class HostPostbootObserveReasonTests(unittest.TestCase):
    def fixture_failure(self, failed):
        checks = {name: name not in failed for name in
                  observe.NAMES - {'tls_certificates', 'proxy_configuration'}}
        raw = json.dumps({'stage': 'restored', 'checks': checks, 'passed': False}).encode()
        return subprocess.CalledProcessError(1, ('runuser', 'php8.4'), output=raw,
                                             stderr=b'private /archive/path secret-value')

    def test_failed_fixture_check_projects_only_an_allowlisted_name(self):
        observe.COLD_BOOT_PHASE = 'fixture_verify'
        reason = observe.cold_boot_reason(self.fixture_failure({'remote_attachments'}))
        self.assertEqual(reason, 'fixture_verify_remote_attachments')
        self.assertNotIn('private', reason)
        self.assertEqual(observe.cold_boot_reason(
            self.fixture_failure({'remote_attachments', 'conversations'})),
            'fixture_verify_multiple')

    def test_malformed_or_private_fixture_reply_fails_closed(self):
        observe.COLD_BOOT_PHASE = 'fixture_verify'
        invalid = (b'{"stage":"restored","stage":"restored","checks":{},"passed":false}',
                   b'{"stage":"restored","checks":{"private_key":false},"passed":false}',
                   b'{"stage":"restored","checks":{},"passed":true}',
                   b'private /archive/path secret-value', b'\x00', b'x' * 8193)
        for raw in invalid:
            with self.subTest(raw=raw[:30]):
                error = subprocess.CalledProcessError(1, 'private-command', output=raw)
                self.assertEqual(observe.cold_boot_reason(error),
                                 'fixture_verify_unavailable')
        observe.COLD_BOOT_PHASE = 'fixture_snapshot'
        self.assertEqual(observe.cold_boot_reason(self.fixture_failure({'conversations'})),
                         'fixture_snapshot_unavailable')

    def emit(self, private_log):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'private.log'
            path.write_bytes(private_log)
            result = subprocess.run(['bash', str(EMITTER), str(path)],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stderr, '')
            return result.stdout

    def test_emitter_rejects_unknown_duplicate_binary_and_oversized_markers(self):
        private = b'private /archive/path secret-value\n'
        marker = b'M04_HOST_OBSERVE_REASON fixture_verify_remote_attachments\n'
        self.assertEqual(self.emit(private + marker), marker.decode())
        self.assertEqual(self.emit(private + b'M04_HOST_OBSERVE_REASON private-secret\n'),
                         'M04_HOST_OBSERVE_REASON unknown\n')
        self.assertEqual(self.emit(marker + marker),
                         'M04_HOST_OBSERVE_REASON unknown\n')
        self.assertEqual(self.emit(private + b'\x00' + marker),
                         'M04_HOST_OBSERVE_REASON unknown\n')
        self.assertEqual(self.emit(b'x' * 65537 + marker),
                         'M04_HOST_OBSERVE_REASON unknown\n')

    def test_postboot_failure_keeps_original_exit_and_private_log_private(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory) / 'proof'
            (proof / 'logs').mkdir(parents=True)
            (proof / 'logs/cold-boot-observe.log').write_text(
                'private /archive/path secret-value\n'
                'M04_HOST_OBSERVE_REASON fixture_verify_remote_attachments\n')
            script = '''set -euo pipefail
HOST_PROOF=$1
HOST_HARNESS=$2
stage=restored_data
source "$HOST_HARNESS/postboot-backup-readback.sh"
trap m04_host_postboot_on_exit EXIT
fail() { return 37; }
fail
'''
            result = subprocess.run(['bash', '-c', script, 'bash', str(proof), str(HOST)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 37)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr,
                             'M04_HOST_OBSERVE_REASON fixture_verify_remote_attachments\n'
                             'M04 host cold boot failed: restored_data (exit 37).\n')
            self.assertNotIn('/archive/path', result.stderr)
            self.assertNotIn('secret-value', result.stderr)
            runner = (HOST / 'verify-after-boot.sh').read_text()
            self.assertEqual(runner.count('observe.py" cold_boot'), 1)

if __name__ == '__main__':
    unittest.main()
