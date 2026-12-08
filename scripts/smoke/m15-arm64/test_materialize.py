#!/usr/bin/env python3
"""Safety checks for the ARM64-only M15 harness projection."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


MODULE = Path(__file__).with_name("materialize.py")
SPEC = importlib.util.spec_from_file_location("m15_arm64_materialize", MODULE)
materialize = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(materialize)
REPO = Path(__file__).resolve().parents[3]


class MaterializeTest(unittest.TestCase):
    def fixture(self, root):
        m01 = root / "scripts/smoke/m01-amd64"
        m15 = root / "scripts/smoke/m15-amd64"
        m13 = root / "scripts/smoke/m13-amd64"
        m01.mkdir(parents=True, exist_ok=True)
        m15.mkdir(parents=True, exist_ok=True)
        m13.mkdir(parents=True, exist_ok=True)
        files = {
            m01 / "run-source.sh": (
                "m15_old_journal_before m15_helper_provenance /root/m15-amd64/journal.py /root/m15-amd64/helper-proof.py\n"
                "if [[ $release_span == network || $release_span == m15 ]]; then\n"
                '  run_step updated_wss bash "$harness/verify-restored-wss.sh" updated_source\nfi\n'),
            m01 / "run-two-vms.sh": (
                "--span m15\nsource_receipts=(native-before.json)\n"
                "elif [[ $span == m15 ]]; then\n"
                "  source_receipts+=(m15-old-journal-before.json updated-source-wss.json)\n"
                "elif [[ $span == migration ]]; then\n"),
            m01 / "build-schema2-patch.py": (
                "old_app_new_helper m15-helper-provenance.json linux/amd64 "
                "verified_target_wss "
                "bind_m15_target_wss(root, scenario, scenario_receipts, sha_many)\n"),
            m01 / "release-config.sh": "release_span == m15 target_amd64_manifest target_amd64_config\n",
            m01 / "upgrade-helper-skipped.sh": "m15-upgrade-complete.json\n",
            m01 / "download-s3.sh": "linux_amd64.tar.gz " + materialize.SEAWEED_AMD64 + "\n",
            m01 / "setup-source-patch.sh": (
                "linux/amd64 source_amd64_manifest\n"
                "if [[ $version == source && $release_span == long ]]; then\n"),
            m01 / "run-restore.sh": "x86_64 seaweedfs-4.55-linux-amd64.tar.gz\n",
            m15 / "journal.py": "old_journal_readable\n",
            m15 / "helper-proof.py": "published_helper_binding_verified\n",
            m13 / "plan_failure.py": "STORE = '/root/m01-amd64/store'\n",
        }
        for path, value in files.items():
            path.write_text(value)
        (m01 / "release-pairs.json").write_text(json.dumps({
            "minor": {
                "source_index": materialize.SOURCE_INDEX,
                "target_index": materialize.TARGET_INDEX,
                "target_amd64_manifest": "sha256:" + "a" * 64,
                "target_amd64_config": "sha256:" + "b" * 64,
            }
        }))
        return m01

    def test_pins_match_previously_accepted_native_arm64_images(self):
        reports = (
            REPO / "docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-minor-arm64-classic-schema2.json",
            REPO / "docs/self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json",
        )
        for report_path in reports:
            source, target = json.loads(report_path.read_text())["artifacts"]
            self.assertEqual((source["index_digest"], source["platform_manifest_digest"],
                              source["config_digest"]),
                             (materialize.SOURCE_INDEX, materialize.SOURCE_MANIFEST,
                              materialize.SOURCE_CONFIG))
            self.assertEqual((target["index_digest"], target["platform_manifest_digest"],
                              target["config_digest"]),
                             (materialize.TARGET_INDEX, materialize.TARGET_MANIFEST,
                              materialize.TARGET_CONFIG))

    def test_projected_containerd_operator_loads_its_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "guest"
            materialize.materialize(REPO, output)
            m01 = output / "m01-arm64"
            m15 = output / "m15-arm64"
            (m01 / "span").write_text("m15\n")
            (m01 / "store").write_text("containerd\n")
            operator = m01 / "m01-patch-operator.py"
            operator.write_text(operator.read_text().replace(
                "/root/m01-arm64", str(m01)).replace("/root/m15-arm64", str(m15)))
            # The operator imports its M15 diagnostic before argparse exits
            # for --help, without invoking any actual guest or operator action.
            result = subprocess.run([sys.executable, "-I", "-S", str(operator), "--help"],
                                    text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("usage:", result.stdout)

    def test_projection_is_arch_bound_and_does_not_rewrite_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.fixture(root)
            before = (source / "setup-source-patch.sh").read_text()
            output = root / "output"
            materialize.materialize(root, output)
            self.assertEqual((source / "setup-source-patch.sh").read_text(), before)
            projected = (output / "m01-arm64/setup-source-patch.sh").read_text()
            self.assertIn("source_arm64_manifest", projected)
            self.assertIn("$release_span == m15", projected)
            self.assertNotIn("linux/amd64", projected)
            self.assertIn(materialize.SEAWEED_ARM64,
                          (output / "m01-arm64/download-s3.sh").read_text())
            self.assertIn("|| $release_span == m15 ]]; then",
                          (output / "m01-arm64/run-source.sh").read_text())
            self.assertIn("bind_m15_target_wss",
                          (output / "m01-arm64/build-schema2-patch.py").read_text())
            self.assertIn("/root/m01-arm64/store",
                          (output / "m15-arm64/plan_failure_custody.py").read_text())
            pair = json.loads((output / "m01-arm64/release-pairs.json").read_text())["minor"]
            self.assertEqual(pair["target_arm64_manifest"], materialize.TARGET_MANIFEST)
            self.assertEqual(pair["source_arm64_config"], materialize.SOURCE_CONFIG)

    def test_missing_predecessor_and_digest_drift_fail_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.fixture(root)
            (source / "run-source.sh").unlink()
            with self.assertRaisesRegex(ValueError, "M15 predecessor not merged"):
                materialize.materialize(root, root / "output")
            self.assertFalse((root / "output").exists())
            self.fixture(root)
            pairs = source / "release-pairs.json"
            pairs.write_text(pairs.read_text().replace(materialize.SOURCE_INDEX, "sha256:" + "0" * 64))
            with self.assertRaisesRegex(ValueError, "index drift"):
                materialize.materialize(root, root / "output")
            self.assertFalse((root / "output").exists())

    def test_missing_updated_target_wss_predecessor_fails_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.fixture(root)
            run_source = source / "run-source.sh"
            run_source.write_text(run_source.read_text().replace(
                "|| $release_span == m15", ""))
            with self.assertRaisesRegex(ValueError, "M15 predecessor not merged"):
                materialize.materialize(root, root / "output")
            self.assertFalse((root / "output").exists())
            self.fixture(root)
            runner = source / "run-two-vms.sh"
            runner.write_text(runner.read_text().replace("updated-source-wss.json", ""))
            with self.assertRaisesRegex(ValueError, "updated target WSS receipt"):
                materialize.materialize(root, root / "output")
            self.assertFalse((root / "output").exists())
            self.fixture(root)
            builder = source / "build-schema2-patch.py"
            builder.write_text(builder.read_text().replace("bind_m15_target_wss", ""))
            with self.assertRaisesRegex(ValueError, "M15 predecessor not merged"):
                materialize.materialize(root, root / "output")
            self.assertFalse((root / "output").exists())

    def test_runner_is_shell_valid(self):
        path = Path(__file__).with_name("run-two-vms.sh")
        subprocess.run(["bash", "-n", str(path)], check=True)
        text = path.read_text()
        self.assertIn("--vm-type=vz", text)
        self.assertIn("--arch=aarch64", text)
        self.assertIn("lima.yaml", text)
        self.assertIn("stop_guest\n\nstart_guest restore", text)
        receipts = text[text.index('source_receipts=('):].split('for name in', 1)[0]
        self.assertIn('updated-source-wss.json', receipts)
        self.assertNotIn("qemu-system-x86_64", text)

    def test_guest_wrapper_executes_shell_program_with_stdin(self):
        runner = Path(__file__).with_name("run-two-vms.sh")
        wrapper = next(line for line in runner.read_text().splitlines()
                       if line.startswith("guest_ssh()"))
        result = subprocess.run([
            "bash", "-c", "\n".join((
                "instance=test-vm",
                'limactl() { [[ $1 == shell && $4 == test-vm ]] || return 10; shift 4; "$@"; }',
                wrapper,
                'guest_ssh \'printf one && read -r value && printf %s "$value"\'',
            )),
        ], input="two\n", text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "onetwo")


if __name__ == "__main__":
    unittest.main()
