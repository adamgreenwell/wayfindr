#!/usr/bin/env python3
"""Check the public Docker repository key pin used by the AMD64 evidence VM."""

import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parent / "smoke/managed-update-native-amd64.py"
spec = importlib.util.spec_from_file_location("managed_update_native_amd64", SOURCE)
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def listing(primary, *subkeys):
    rows = ["pub:-:4096:1:8D81803C0EBFCD88:0:0:::::", f"fpr:::::::::{primary}:"]
    for subkey in subkeys:
        rows.extend(("sub:-:4096:1:7EA0A9C3F273FCD8:0:0:::::", f"fpr:::::::::{subkey}:"))
    return "\n".join(rows)


class DockerSigningKeyPinTest(unittest.TestCase):
    def test_certified_subkey_does_not_change_primary_pin(self):
        self.assertTrue(driver.docker_primary_key_is_pinned(listing(
            "9DC858229FC7DD38854AE2D88D81803C0EBFCD88",
            "D3306A018370199E527AE7997EA0A9C3F273FCD8")))

    def test_wrong_or_ambiguous_primary_key_is_rejected(self):
        good = listing("9DC858229FC7DD38854AE2D88D81803C0EBFCD88")
        self.assertFalse(driver.docker_primary_key_is_pinned(listing("A" * 40)))
        self.assertFalse(driver.docker_primary_key_is_pinned(good + "\n" + listing("B" * 40)))
        self.assertFalse(driver.docker_primary_key_is_pinned(good + "\nfpr:::::::::" + "B" * 40 + ":"))


class ContainerdRestartDetailTest(unittest.TestCase):
    def test_service_logs_are_reduced_to_fixed_categories(self):
        cases = {
            "failed to load config from /private/path: invalid TOML": "config",
            "failed to write metadata: no space left on device": "disk_full",
            "failed to create root: permission denied at /private/path": "permission",
            "failed to listen: address already in use": "socket_in_use",
            "failed to load plugin io.containerd.example": "plugin",
            "loaded /etc/containerd/config.toml\nfailed to create root: permission denied": "permission",
            "private host detail with no recognized error": "unknown",
        }
        for journal, expected in cases.items():
            with self.subTest(journal=journal):
                self.assertEqual(driver.containerd_restart_detail(journal), expected)
                self.assertNotIn("/private/path", driver.containerd_restart_detail(journal))


class SourceSetupClassificationTest(unittest.TestCase):
    def test_command_failure_retains_only_the_fixed_step(self):
        secret = "sensitive command output"
        error = subprocess.CalledProcessError(1, ["docker"], output=secret.encode(), stderr=secret.encode())
        with patch.object(driver, "run", side_effect=error):
            with self.assertRaises(driver.Blocked) as observed:
                driver.source_setup_run("source_pull", ["docker", "pull"])
        self.assertEqual(str(observed.exception), "source_setup_source_pull_failed")
        self.assertNotIn(secret, str(observed.exception))

    def test_existing_refusal_is_preserved(self):
        with self.assertRaises(driver.Blocked) as observed:
            driver.source_setup_step("origin_probe", lambda: driver.require(False, "application_origin_mismatch"))
        self.assertEqual(str(observed.exception), "application_origin_mismatch")


if __name__ == "__main__":
    unittest.main()
