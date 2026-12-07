"""The disposable queue gate must stop only the bound target before Start resumes."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


WRAPPER = Path(__file__).with_name('docker-queue-wrapper.py')
SERVICE = Path(__file__).resolve().parents[3] / 'docker/self-hosting/wayfindr-updater.service'
OPERATION = '23d57ecd-7841-4aca-bec4-cc9afd1db2af'
TARGET = 'sha256:' + 'a' * 64
SOURCE = 'b' * 64
QUEUE = 'c' * 64
OTHER = 'sha256:' + 'd' * 64
PREFIX = ['--host', 'unix:///var/run/docker.sock', '--config',
          '/etc/wayfindr-updater/docker']
VERIFY = ['exec', QUEUE, 'php', 'artisan', 'wayfindr:managed-apply',
          OPERATION, '--action=verify', '--plan-id=' + 'e' * 64,
          '--target-version=1.7.2', '--commit=' + 'f' * 40,
          '--binding=' + '0' * 64, '--json']


FAKE_DOCKER = r'''#!/usr/bin/env python3
import json
from pathlib import Path
import sys

root = Path(__file__).parent
args = sys.argv[1:]
with (root / 'calls').open('a') as output:
    output.write(json.dumps(args) + '\n')
if args[:4] == ['--host', 'unix:///var/run/docker.sock', '--config',
                '/etc/wayfindr-updater/docker']:
    args = args[4:]
if args[0] == 'inspect':
    record = json.loads((root / 'record.json').read_text())
    assert args[1] == record['Id']
    print(json.dumps([record]))
elif args[0] == 'start':
    record = json.loads((root / 'record.json').read_text())
    assert args[1] == record['Id']
    record['State']['Running'] = True
    (root / 'record.json').write_text(json.dumps(record))
    print(args[1])
elif args[0] == 'stop':
    assert args[1:3] == ['--time', '10']
    if (root / 'fail-stop').exists():
        raise SystemExit(1)
    record = json.loads((root / 'record.json').read_text())
    record['State']['Running'] = False
    record['State']['ExitCode'] = 0
    (root / 'record.json').write_text(json.dumps(record))
    print(args[3])
elif args[0] == 'exec':
    record = json.loads((root / 'record.json').read_text())
    if not record['State']['Running']:
        raise SystemExit(1)
    print('verified')
else:
    print('passthrough')
'''


class QueueGateTests(unittest.TestCase):
    def test_private_tmp_service_uses_shared_runtime_gate(self):
        service = SERVICE.read_text()
        self.assertIn('PrivateTmp=true', service)
        self.assertIn('RuntimeDirectory=wayfindr-updater', service)
        self.assertNotIn('/var/tmp', WRAPPER.read_text())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gate = self.root / 'gate'
        self.gate.mkdir()
        self.gate.chmod(0o700)
        self.real = self.root / 'docker-original'
        self.real.write_text(FAKE_DOCKER)
        self.real.chmod(0o700)
        self.wrapper = self.root / 'wrapper.py'
        self.wrapper.write_text(WRAPPER.read_text()
                                .replace('/run/wayfindr-updater/m13-queue-gate',
                                         str(self.gate))
                                .replace('/usr/local/bin/wayfindr-m13-docker-original',
                                         str(self.real)))
        self.wrapper.chmod(0o700)
        (self.gate / 'operation').write_text(OPERATION + '\n')
        (self.gate / 'source-queue').write_text(SOURCE + '\n')
        (self.gate / 'target-image').write_text(TARGET + '\n')
        self.record = {
            'Id': QUEUE, 'Image': TARGET,
            'Config': {'Labels': {
                'io.wayfindr.managed-operation': OPERATION,
                'com.docker.compose.project': 'wayfindr-self-hosting',
                'com.docker.compose.service': 'queue',
                'com.docker.compose.oneoff': 'False',
            }},
            'State': {'Running': True, 'OOMKilled': False, 'ExitCode': 0},
        }
        self.write_record()

    def write_record(self):
        (self.root / 'record.json').write_text(json.dumps(self.record))

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(self.wrapper), *args],
                              text=True, capture_output=True, check=False,
                              timeout=5)

    def calls(self):
        return [json.loads(line) for line in (self.root / 'calls').read_text().splitlines()]

    def test_target_queue_is_stopped_before_real_verification_exec(self):
        result = self.invoke(*PREFIX, *VERIFY)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertEqual([call[4] for call in self.calls()],
                         ['inspect', 'stop', 'inspect', 'exec'])
        self.assertEqual(json.loads((self.root / 'record.json').read_text())
                         ['State']['Running'], False)
        intent = json.loads((self.gate / 'm13-queue-stop-intent.json').read_text())
        stopped = json.loads((self.gate / 'm13-queue-stopped.json').read_text())
        self.assertEqual(intent['container_id'], QUEUE)
        self.assertEqual(stopped['container_id'], QUEUE)
        self.assertTrue(stopped['gate_synchronous'])
        self.assertEqual(stopped['exit_code'], 0)

    def test_other_role_verification_passes_through_without_receipts(self):
        self.record['Config']['Labels']['com.docker.compose.service'] = 'web'
        self.write_record()
        result = self.invoke(*PREFIX, *VERIFY)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[4] for call in self.calls()], ['inspect', 'exec'])
        self.assertFalse((self.gate / 'm13-queue-stop-intent.json').exists())

    def test_start_passes_through_without_receipts(self):
        result = self.invoke(*PREFIX, 'start', QUEUE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[4] for call in self.calls()], ['start'])
        self.assertFalse((self.gate / 'm13-queue-stop-intent.json').exists())

    def test_wrong_target_image_fails_closed_before_verification(self):
        self.record['Image'] = OTHER
        self.write_record()
        result = self.invoke(*PREFIX, *VERIFY)
        self.assertEqual(result.returncode, 70)
        self.assertEqual([call[4] for call in self.calls()], ['inspect'])
        self.assertFalse((self.gate / 'm13-queue-stop-intent.json').exists())

    def test_stop_failure_cannot_emit_stopped_receipt_or_success(self):
        (self.root / 'fail-stop').touch()
        result = self.invoke(*PREFIX, *VERIFY)
        self.assertEqual(result.returncode, 70)
        self.assertTrue((self.gate / 'm13-queue-stop-intent.json').is_file())
        self.assertFalse((self.gate / 'm13-queue-stopped.json').exists())
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
