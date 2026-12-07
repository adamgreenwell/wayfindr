"""Import only bounded, root-custodied queue receipts from shared /run."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


FAULT = Path(__file__).with_name('fault.py')
OPERATION = '23d57ecd-7841-4aca-bec4-cc9afd1db2af'
SOURCE = 'b' * 64
QUEUE = 'c' * 64
TARGET = 'sha256:' + 'a' * 64
WHEN = '2026-12-07T09:41:13Z'


class GateImportTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('m13_fault_import', FAULT)
        self.fault = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.fault)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        runtime = root / 'runtime'
        runtime.mkdir(mode=0o700)
        runtime.chmod(0o700)
        self.fault.GATE = runtime / 'm13-queue-gate'
        self.fault.GATE.mkdir(mode=0o700)
        self.fault.GATE.chmod(0o700)
        self.fault.PROOF = root / 'proof'
        self.fault.PROOF.mkdir(mode=0o700)
        self.write_gate('operation', OPERATION + '\n')
        self.write_gate('source-queue', SOURCE + '\n')
        self.write_gate('target-image', TARGET + '\n')
        (self.fault.PROOF / 'm13-source-roles.json').write_text(
            json.dumps({'roles': {'queue': SOURCE}}))
        (self.fault.PROOF / 'target-image.json').write_text(
            json.dumps({'local_image_id': TARGET}))
        self.intent = {'schema': 1, 'container_id': QUEUE,
                       'target_image_verified': True, 'observed_at': WHEN}
        self.stopped = {'schema': 1, 'container_id': QUEUE, 'running': False,
                        'oom_killed': False, 'exit_code': 0,
                        'gate_synchronous': True, 'stopped_at': WHEN}
        self.write_receipts()

    def write_gate(self, name, text):
        path = self.fault.GATE / name
        path.write_text(text)
        path.chmod(0o600)

    def write_receipts(self):
        for name, value in (('m13-queue-stop-intent.json', self.intent),
                            ('m13-queue-stopped.json', self.stopped)):
            path = self.fault.GATE / name
            path.write_text(json.dumps(value, sort_keys=True) + '\n')
            path.chmod(0o600)

    def test_imports_exact_receipts_after_held_observation(self):
        intent, stopped = self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertEqual(intent, self.intent)
        self.assertEqual(stopped, self.stopped)
        for name in ('m13-queue-stop-intent.json', 'm13-queue-stopped.json'):
            imported = json.loads((self.fault.PROOF / name).read_text())
            self.assertEqual(imported, json.loads((self.fault.GATE / name).read_text()))
            self.assertEqual((self.fault.PROOF / name).stat().st_mode & 0o777, 0o600)

    def test_missing_or_invalid_receipt_cannot_enter_proof(self):
        stopped = self.fault.GATE / 'm13-queue-stopped.json'
        stopped.unlink()
        with self.assertRaises(FileNotFoundError):
            self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertFalse((self.fault.PROOF / 'm13-queue-stop-intent.json').exists())
        self.write_receipts()
        self.stopped['private_value'] = 'must not leave the guest'
        self.write_receipts()
        with self.assertRaises(AssertionError):
            self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertFalse((self.fault.PROOF / 'm13-queue-stop-intent.json').exists())

    def test_symlink_and_loose_permissions_are_refused(self):
        stopped = self.fault.GATE / 'm13-queue-stopped.json'
        outside = self.fault.PROOF / 'outside'
        outside.write_text(stopped.read_text())
        stopped.unlink()
        stopped.symlink_to(outside)
        with self.assertRaises(OSError):
            self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertFalse((self.fault.PROOF / 'm13-queue-stop-intent.json').exists())
        stopped.unlink()
        self.write_receipts()
        stopped.chmod(0o644)
        with self.assertRaises(AssertionError):
            self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertFalse((self.fault.PROOF / 'm13-queue-stop-intent.json').exists())

    def test_gate_must_be_private_and_owned_by_current_root_context(self):
        self.fault.GATE.chmod(0o755)
        with self.assertRaises(AssertionError):
            self.fault.import_queue_gate_receipts(OPERATION, QUEUE)
        self.assertFalse((self.fault.PROOF / 'm13-queue-stop-intent.json').exists())


if __name__ == '__main__':
    unittest.main()
