#!/usr/bin/env python3
"""Check fixed public diagnostics used by the AMD64 evidence VM."""

import ast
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

    def test_enrollment_refusals_are_fully_allowlisted(self):
        source = Path(__file__).resolve().parent / "self-host/enroll-updater.py"
        tree = ast.parse(source.read_text())
        messages = {node.exc.args[0].value for node in ast.walk(tree)
                    if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)
                    and isinstance(node.exc.func, ast.Name) and node.exc.func.id == "EnrollmentError"
                    and node.exc.args and isinstance(node.exc.args[0], ast.Constant)
                    and isinstance(node.exc.args[0].value, str)}
        self.assertEqual(set(driver.ENROLLMENT_REFUSALS), messages)

    def test_enrollment_error_uses_only_a_fixed_code(self):
        safe = "Enrollment refused: The installed controller must match the reviewed guarded install.sh; enrollment never silently replaces it.\n"
        secret = "sensitive command output"
        self.assertEqual(driver.enrollment_failure_code(safe.encode()), "controller_mismatch")
        self.assertEqual(driver.enrollment_failure_code((safe + secret).encode()), "unknown")
        with patch.object(driver, "run", side_effect=subprocess.CalledProcessError(
                1, ["enroll"], output=secret.encode(), stderr=safe.encode())):
            with self.assertRaises(driver.Blocked) as observed:
                driver.enroll_source(Path("/tmp/source"))
        self.assertEqual(str(observed.exception), "source_setup_enroll_updater_controller_mismatch_failed")
        self.assertNotIn(secret, str(observed.exception))


class PublicationFallbackTest(unittest.TestCase):
    def test_shared_anonymous_limit_uses_scoped_token_without_recording_it(self):
        class FakePreflight:
            def __init__(self):
                self.fetches = []

            def public_fetch(self, url, *, api_token=None):
                self.fetches.append((url, api_token))
                return b"{}"

            def assess(self, source, target, fetch=None, *, helper_tag=None):
                if fetch is None:
                    return {"status": "blocked", "reasons": [{"role": "source", "code": "public_rate_limited"}]}
                fetch("https://api.github.com/repos/adamgreenwell/wayfindr/releases/tags/v1.7.0")
                return {"status": "ready", "source": driver.SOURCE, "target": driver.TARGET,
                        "helpers": {"source": {"commit": driver.SOURCE["commit"],
                                               "helper_version": driver.HELPER, "protocol": 1}}}

        preflight = FakePreflight()
        receipt = {}
        with patch.object(driver, "module_at", return_value=preflight), patch.dict(
                driver.os.environ, {"GITHUB_TOKEN": "ghs_private_test_token"}):
            self.assertEqual(driver.verify_publications(receipt)["status"], "ready")
        self.assertEqual(receipt["public_metadata_access"], "github_actions_read_only_fallback")
        self.assertEqual(len(preflight.fetches), 1)
        self.assertEqual(preflight.fetches[0][1], "ghs_private_test_token")
        self.assertNotIn("ghs_private_test_token", str(receipt))

    def test_other_publication_refusals_do_not_use_the_token(self):
        class FakePreflight:
            REASONS = {"public_artifact_not_found"}

            def assess(self, source, target, fetch=None, *, helper_tag=None):
                if fetch is not None:
                    raise AssertionError("unexpected authenticated retry")
                return {"status": "blocked", "reasons": [{"role": "source", "code": "public_artifact_not_found"}]}

        receipt = {}
        with patch.object(driver, "module_at", return_value=FakePreflight()), patch.dict(
                driver.os.environ, {"GITHUB_TOKEN": "ghs_private_test_token"}):
            with self.assertRaises(driver.Blocked) as observed:
                driver.verify_publications(receipt)
        self.assertEqual(str(observed.exception), "public_release_gate_blocked_source_public_artifact_not_found")
        self.assertEqual(receipt["public_metadata_access"], "unauthenticated")


if __name__ == "__main__":
    unittest.main()
