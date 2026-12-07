"""Private WSS probe output must be checked before artifact staging."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
STAGER = ROOT / "scripts/smoke/m01-amd64/stage-public-receipt.py"
PROBE = ROOT / "scripts/smoke/m01-amd64/verify-restored-wss.sh"
RUNNER = ROOT / "scripts/smoke/m01-amd64/run-two-vms.sh"
WSS = {
    "stage": "updated_source",
    "configured_wss": True,
    "private_subscription_authenticated": True,
    "published_nonce_received": True,
    "peer_verification": True,
    "user_session_broadcast_authorization_covered": False,
}


class PublicReceiptStagingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "public").mkdir()

    def stage(self, raw, name="updated-source-wss.json"):
        source = self.root / "private-receipt"
        source.write_bytes(raw)
        destination = self.root / "public" / name
        result = subprocess.run(
            [sys.executable, str(STAGER), str(source), str(destination)],
            capture_output=True, text=True, check=False,
        )
        return result, source, destination

    def test_only_exact_positive_wss_receipt_moves_into_public(self):
        raw = (json.dumps(WSS) + "\n").encode()
        result, source, destination = self.stage(raw)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(source.exists())
        self.assertEqual(destination.read_bytes(), raw)

    def test_private_extra_json_and_unknown_fields_never_enter_public(self):
        valid = (json.dumps(WSS) + "\n").encode()
        variants = (
            b'{"private_token":"secret"}\n' + valid,
            valid + b'{"private_token":"secret"}\n',
            (json.dumps(WSS | {"private_token": "secret"}) + "\n").encode(),
            valid.replace(b'"stage":', b'"stage":"wrong", "stage":'),
            valid.replace(b'"configured_wss": true', b'"configured_wss": 1'),
            valid + b" " * 1024,
        )
        for raw in variants:
            with self.subTest(raw=raw[:40]):
                result, source, destination = self.stage(raw)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(source.exists())
                self.assertFalse(destination.exists())
                self.assertNotIn("secret", result.stderr)
                source.unlink()

    def test_other_receipts_also_require_one_bounded_json_document(self):
        for raw in (b'{"ok":true}\n{"unexpected":true}\n', b'{"ok":true}' + b' ' * 1048576):
            with self.subTest(size=len(raw)):
                result, source, destination = self.stage(raw, "native-before.json")
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(source.exists())
                self.assertFalse(destination.exists())
                source.unlink()

    @unittest.skipUnless(shutil.which("jq"), "jq is required for the guest probe")
    def test_guest_probe_rejects_second_document_and_unknown_keys(self):
        script = PROBE.read_text()
        match = re.search(r'jq -e -s --arg stage "\$stage" \'(.+?)\' \\\n', script, re.DOTALL)
        self.assertIsNotNone(match)
        expression = match.group(1)
        valid = json.dumps(WSS) + "\n"
        for raw, accepted in ((valid, True),
                              ('{"private_token":"secret"}\n' + valid, False),
                              (valid + '{"private_token":"secret"}\n', False),
                              (json.dumps(WSS | {"private_token": "secret"}) + "\n", False)):
            with self.subTest(accepted=accepted, size=len(raw)):
                result = subprocess.run(
                    ["jq", "-e", "-s", "--arg", "stage", "updated_source", expression],
                    input=raw, capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode == 0, accepted)

    def test_amd64_runner_stages_only_after_private_validation(self):
        text = RUNNER.read_text()
        body = text.split("public_receipt() {", 1)[1].split("\n}\n", 1)[0]
        self.assertIn('>"$scratch"', body)
        self.assertIn('stage-public-receipt.py "$scratch" "$workdir/public/$name"', body)
        self.assertNotIn('>"$workdir/public/$name"', body)


if __name__ == "__main__":
    unittest.main()
