"""The ARM64 runner applies the shared receipt gate before upload staging."""

from pathlib import Path
import unittest


RUNNER = Path(__file__).with_name("run-two-vms.sh")


class Arm64PublicReceiptStagingTest(unittest.TestCase):
    def test_runner_stages_only_after_private_validation(self):
        text = RUNNER.read_text()
        body = text.split("public_receipt() {", 1)[1].split("\n}\n", 1)[0]
        self.assertIn('>"$scratch"', body)
        self.assertIn('stage-public-receipt.py "$scratch" "$workdir/public/$name"', body)
        self.assertNotIn('>"$workdir/public/$name"', body)


if __name__ == "__main__":
    unittest.main()
