"""Exercise the common handoff gate across source reboot boundaries."""

import importlib.util
import json
from pathlib import Path
from unittest import TestCase, mock


CHECKER = Path(__file__).resolve().parent.parent / "m01-amd64" / "m01-patch-handoff-check.py"
PAIRS = {
    "patch": {"name": "patch", "source_tag": "v1.7.1", "source_commit": "patch",
              "source_index": "patch-index"},
    "identity": {"name": "identity", "source_tag": "v1.7.1", "source_commit": "identity",
                 "source_index": "identity-index"},
}
BOOT_BEFORE = "11111111-1111-4111-8111-111111111111"
BOOT_AFTER = "22222222-2222-4222-8222-222222222222"
BOOT_OTHER = "33333333-3333-4333-8333-333333333333"


def load_checker(span):
    read_text = Path.read_text

    def configured_read(path, *args, **kwargs):
        if str(path) == "/root/m01-amd64/span":
            return span
        if str(path) == "/root/m01-amd64/release-pairs.json":
            return json.dumps(PAIRS)
        return read_text(path, *args, **kwargs)

    spec = importlib.util.spec_from_file_location("m01_patch_handoff_check", CHECKER)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.object(Path, "read_text", configured_read):
        spec.loader.exec_module(module)
    return module


def source_stages(before_boot=BOOT_BEFORE, after_boot=BOOT_AFTER,
                  erased_boot=BOOT_AFTER, machine="a" * 32):
    return [
        {"machine_id": machine, "boot_id": before_boot,
         "app_snapshot": {"run_id": "fixture", "erasure_state": "not_yet_erased"}},
        {"machine_id": machine, "boot_id": after_boot,
         "app_snapshot": {"run_id": "fixture", "erasure_state": "not_yet_erased"}},
        {"machine_id": machine, "boot_id": erased_boot,
         "app_snapshot": {"run_id": "fixture", "erasure_state": "erased"}},
    ]


class HandoffStageIdentityTest(TestCase):
    def test_reboot_binds_preboot_and_postboot_snapshots_to_one_machine(self):
        checker = load_checker("reboot")
        checker.check_source_stage_identity(source_stages(), "reboot")

    def test_reboot_rejects_unchanged_or_unbound_boots(self):
        checker = load_checker("reboot")
        for stages in (
            source_stages(after_boot=BOOT_BEFORE, erased_boot=BOOT_BEFORE),
            source_stages(erased_boot=BOOT_OTHER),
            source_stages(before_boot=""),
        ):
            with self.subTest(stages=stages):
                with self.assertRaisesRegex(checker.Invalid, "stage_identity_mismatch"):
                    checker.check_source_stage_identity(stages, "reboot")

    def test_reboot_rejects_machine_or_fixture_changes(self):
        checker = load_checker("reboot")
        for field, value in (("machine_id", "b" * 32), ("app_snapshot", {
                "run_id": "other", "erasure_state": "erased"})):
            stages = source_stages()
            stages[2][field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(checker.Invalid, "stage_identity_mismatch"):
                    checker.check_source_stage_identity(stages, "reboot")

    def test_non_reboot_spans_still_require_one_source_boot(self):
        for span in ("patch", "restart", "long", "network", "duplicate", "conflict", "m14"):
            checker = load_checker(span)
            with self.subTest(span=span):
                checker.check_source_stage_identity(
                    source_stages(after_boot=BOOT_BEFORE, erased_boot=BOOT_BEFORE), span)
                with self.assertRaisesRegex(checker.Invalid, "stage_identity_mismatch"):
                    checker.check_source_stage_identity(source_stages(), span)

    def test_shared_handoff_span_uses_the_matching_release_pair(self):
        for span, pair in (("restart", "identity"), ("duplicate", "patch"),
                           ("conflict", "patch"), ("reboot", "identity"),
                           ("m14", "identity")):
            with self.subTest(span=span):
                self.assertEqual(load_checker(span).PAIR["name"], pair)
