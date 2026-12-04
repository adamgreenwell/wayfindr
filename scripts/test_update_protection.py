#!/usr/bin/env python3
"""Exercise the host protection state machine with real private archive custody.

Docker interactions are fixtures; no host enrollment or provider writes occur.
"""

import copy
import hashlib
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import types
import unittest
import uuid
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).absolute().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


UP = module("protection_updater", "scripts/self-host/updater.py")
PROTECT = module("protection_engine", "scripts/self-host/update_protection.py")
FIXTURE = module("protection_fixture", "scripts/test_protection_archive.py")
HELPER = module("protection_helper_fixture", "scripts/test_host_updater.py")
API = types.SimpleNamespace(**{name: getattr(UP, name) for name in ("Refusal", "capture", "trusted", "strict_json", "atomic_write", "read_object", "encoded")})
SOURCE = {"version": "1.1.1", "commit": FIXTURE.COMMIT}
IMAGE = "sha256:" + "b" * 64
KEY = "k" * 32
KEY_FINGERPRINTS = [hashlib.sha256(KEY.encode()).hexdigest()]


class Config:
    installation_id = HELPER.INSTALLATION
    token = HELPER.TOKEN

    def __init__(self, directory):
        self.value = {"client_uid": 1000, "compose_project": "wayfindr-self-hosting", "install_dir": str(directory),
                      "image_reference": "ghcr.io/adamgreenwell/wayfindr:1.1.1", "overlay_sha256": "c" * 64}
        for name in (".env", "compose.yml", "compose.updater.yml", "install.sh"):
            (directory / name).write_text("fixture-private-value-" + name)

    def verify_files(self):
        pass


class Engine:
    def __init__(self):
        self.ids = {service: str(index + 1) * 64 for index, service in enumerate(PROTECT.SERVICES)}
        self.running = True
        self.held = False
        self.calls = []
        self.fault = None
        self.active = False
        self.pause = False
        self.extra_writer = False
        self.crash_after_stop = False
        self.ledger = False
        self.pending_window = None

    def service_ids(self):
        return self.ids.copy()

    def inspect(self, container):
        service = next(service for service, identifier in self.ids.items() if identifier == container)
        return {"id": container, "image": IMAGE, "project": "wayfindr-self-hosting", "service": service, "restarts": 0,
                "state": {"Running": self.running, "Paused": self.pause, "Restarting": False, "Dead": False,
                          "OOMKilled": False, "Error": "", "ExitCode": 0}}

    def image_source(self, image):
        return SOURCE.copy()

    def check_selected_image(self, image):
        self.calls.append("image_verified")

    def effective_keys(self, container):
        return {"schema": 1, "current": KEY, "previous": [], "cipher": "AES-256-CBC", "fingerprints": KEY_FINGERPRINTS, "capture_binding_sha256": "d" * 64}

    def environment_binding(self, container):
        return {"sha256": "e" * 64, "keys": ["APP_KEY", "DB_DATABASE"]}

    def require_source(self, ids, image):
        pass

    def dependencies(self):
        return {"6" * 64, "7" * 64}

    def writers(self, allowed):
        if self.extra_writer:
            raise UP.Refusal("writer_unverified")

    def commands_settled(self, container):
        if self.pending_window is not None:
            raise UP.Refusal("recovery_required")

    def settled(self, ids, operation):
        self.calls.append("settled")
        for container in ids.values():
            self.commands_settled(container)

    def complete_pending_window(self):
        assert self.pending_window in {"enter", "release", "fence"}
        self.held = self.pending_window != "release"
        self.pending_window = None
        self.fault = None

    def window(self, container, operation, action):
        self.commands_settled(container)
        self.calls.append(action)
        if (action == "enter" and self.fault == "delayed_enter") or (action == "release" and self.fault == "delayed_release"):
            self.pending_window = action
            raise UP.Refusal("protection_timeout")
        if action == "enter":
            self.held = True
        if action == "release":
            self.held = False
            if self.fault == "release_not_settled":
                self.pending_window = "release"
        return {"schema": 1, "operation_id": operation if self.held else None, "held": self.held,
                "ordinary_maintenance": self.fault == "ordinary", "source": {**SOURCE, "profile": "image"}, "ledger_supported": True}

    def ensure_window(self, ids, operation, image):
        self.calls.append("ensure_fence")
        self.settled(ids, operation)
        if self.fault == "delayed_oneoff" and not self.running:
            self.pending_window = "fence"
            raise UP.Refusal("protection_timeout")
        return self.window(ids["web"], operation, "enter")

    def drain(self, ids, timeout):
        self.calls.append("drain")
        assert self.held and ids == self.ids
        if self.fault == "drain":
            raise UP.Refusal("drain_timeout")
        self.running = False
        if self.crash_after_stop:
            raise KeyboardInterrupt()

    def stop_supported(self):
        pass

    def backup_name(self, operation):
        return "wayfindr-updater-backup-" + operation

    def backup_active(self, operation):
        return self.active

    def database_quiescent(self, operation, context):
        self.calls.append("database_quiescent")
        if self.fault == "writer_active":
            raise UP.Refusal("recovery_required")

    def backup(self, operation, image, context):
        self.calls.append("backup")
        assert self.held and not self.running and image == IMAGE
        if self.fault == "backup":
            raise UP.Refusal("backup_failed")
        if self.fault == "writer_timeout":
            raise UP.Refusal("writer_unverified")
        if self.fault == "backup_active":
            self.active = True
            raise UP.Refusal("backup_failed")
        files = {"database.sql": b"SQL recovery fixture\n", "attachments/attachments/key.bin": b"local binary"}
        manifest = FIXTURE.manifest(files)
        manifest["app_key_fingerprints"] = KEY_FINGERPRINTS if self.fault != "keys" else ["1" * 64]
        manifest["protective_operation"] = operation
        raw = json.dumps(manifest, indent=4).encode() + b"\n"
        self.archive = gzip.compress(FIXTURE.tar_bytes(files, raw), mtime=0)
        receipt = FIXTURE.receipt(self.archive, raw)
        receipt["operation_id"] = operation
        receipt["coverage"]["erasure_ledger_present"] = self.ledger
        if self.fault == "receipt":
            receipt["archive_bytes"] = True
        return receipt

    def copy_tar(self, container, source, destination, maximum):
        self.calls.append("copy_ledger" if source.endswith("erasure-ledger") else "copy_archive")
        with tarfile.open(destination, "w", format=tarfile.USTAR_FORMAT) as archive:
            if source.endswith("erasure-ledger"):
                member = tarfile.TarInfo("erasure-ledger")
                member.type = tarfile.DIRTYPE
                archive.addfile(member)
                member = tarfile.TarInfo("erasure-ledger/fixture.json")
                if self.fault == "ledger_link":
                    member.type, member.linkname = tarfile.SYMTYPE, "/outside"
                    archive.addfile(member)
                else:
                    content = b"separate erasure fixture"
                    member.size = len(content)
                    archive.addfile(member, io.BytesIO(content))
            else:
                content = self.archive if self.fault != "archive" else b"corrupted archive"
                member = tarfile.TarInfo("archive.tar.gz")
                member.size = len(content)
                archive.addfile(member, io.BytesIO(content))
        destination.chmod(0o600)

    def start(self, ids):
        self.calls.append("start")
        assert self.held and ids and all(self.ids[service] == container for service, container in ids.items())
        self.running = True

    def web_status(self, container):
        if self.fault == "post_release" and "release" in self.calls and not self.held:
            return 500
        return 503 if self.held else 200

    def reverb_ready(self, container):
        pass


class ProtectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        install = self.root / "install"
        install.mkdir()
        self.config, self.engine = Config(install), Engine()
        self.path = self.root / "journal.json"
        UP.atomic_write(self.path, UP.initial_journal(self.config.installation_id))
        self.journal = UP.Journal(self.path, self.config.installation_id, secure=False)
        self.generation = str(uuid.uuid4())
        self.journal.begin_generation(self.generation)
        self.operation = self.journal.accept(str(uuid.uuid4()), "v1.1.2", self.generation)[0]
        self.journal.preparing(self.operation)
        self.journal.finish(self.operation, "execution_not_available", {"source": SOURCE.copy(), "plan_id": "d" * 64,
            "target": {"tag": "v1.1.2", "version": "1.1.2", "commit": "e" * 40, "image_digest": "sha256:" + "f" * 64}})
        self.protector = PROTECT.Protector(self.config, self.journal, self.root, API, self.engine, secure=False)

    def status(self):
        return self.journal.status(self.operation)

    def protect(self):
        self.assertTrue(self.journal.claim_protection(self.operation, self.generation))
        self.protector(self.operation)

    def test_verified_custody_then_original_services_and_owned_release(self):
        self.engine.ledger = True
        self.protect()
        result = self.status()
        self.assertIsNone(result["active_operation"])
        self.assertEqual("protection_verified", result["operation"]["error"])
        evidence = result["operation"]["protection"]
        self.assertEqual("verified", evidence["phase"])
        self.assertTrue(evidence["custody_verified"])
        self.assertTrue(evidence["services_recovered"])
        self.assertFalse(evidence["hold_owned"])
        self.assertEqual(1, evidence["external_attachment_disks"])
        self.assertEqual("not-configured", evidence["offsite_verification"])
        calls = self.engine.calls
        for before, after in (("enter", "drain"), ("drain", "backup"), ("backup", "copy_archive"), ("copy_ledger", "start"), ("ensure_fence", "start"), ("start", "release")):
            self.assertLess(calls.index(before), calls.index(after))
        custody = self.root / "protection" / self.operation
        self.assertEqual(0o700, custody.stat().st_mode & 0o777)
        for name in ("archive.tar.gz", "config-env", "installation.json", "keys.json", "erasure-ledger.tar", "receipt.json", "custody.json"):
            self.assertEqual(0o600, (custody / name).stat().st_mode & 0o777)
        serialized = json.dumps(result)
        for secret in ("fixture-private-value", "key.bin", "fixture.json", "/install", "app_key_fingerprints", KEY):
            self.assertNotIn(secret, serialized)
        self.assertFalse(result["operation"]["mutation_started"])
        self.assertFalse(self.journal.claim_protection(self.operation, self.generation))
        self.assertEqual(1, calls.count("backup"))

    def test_drain_timeout_retains_hold_and_never_snapshots_or_restarts(self):
        self.engine.fault = "drain"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertEqual("drain_timeout", self.status()["operation"]["protection"]["error"])
        self.assertTrue(self.engine.held)
        self.assertNotIn("backup", self.engine.calls)
        self.assertNotIn("start", self.engine.calls)

    def test_failed_or_invalid_backup_recovers_checked_old_release(self):
        for fault in ("backup", "receipt", "archive", "ledger_link", "keys"):
            with self.subTest(fault=fault):
                self.setUp()
                self.engine.fault, self.engine.ledger = fault, fault == "ledger_link"
                self.protect()
                self.assertIsNone(self.status()["active_operation"])
                self.assertEqual("blocked", self.status()["operation"]["phase"])
                self.assertFalse(self.status()["operation"]["protection"]["custody_verified"])
                self.assertTrue(self.engine.running)
                self.assertFalse(self.engine.held)
                self.assertEqual(1, self.engine.calls.count("backup"))

    def test_active_backup_after_client_failure_keeps_writers_stopped(self):
        self.engine.fault = "backup_active"
        self.protect()
        self.assertTrue(self.engine.held)
        self.assertFalse(self.engine.running)
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertNotIn("start", self.engine.calls)

    def test_database_writer_timeout_keeps_hold_until_explicit_settled_recovery(self):
        self.engine.fault = "writer_timeout"
        self.protect()
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertEqual("writer_unverified", self.status()["operation"]["protection"]["error"])
        self.assertTrue(self.engine.held)
        self.assertFalse(self.engine.running)
        self.assertNotIn("start", self.engine.calls)
        self.engine.fault = "writer_active"
        self.assertTrue(self.journal.claim_protection(self.operation, self.generation, recover=True))
        self.protector(self.operation, recovery=True)
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertTrue(self.engine.held)
        self.assertFalse(self.engine.running)
        self.engine.fault = None
        self.assertTrue(self.journal.claim_protection(self.operation, self.generation, recover=True))
        self.protector(self.operation, recovery=True)
        self.assertEqual("blocked", self.status()["operation"]["phase"])
        self.assertTrue(self.engine.running)
        self.assertFalse(self.engine.held)
        self.assertEqual(1, self.engine.calls.count("backup"))

    def test_baseline_refusal_preserves_ordinary_maintenance_and_no_side_effects(self):
        for fault in ("ordinary", "paused", "extra"):
            with self.subTest(fault=fault):
                self.setUp()
                self.engine.fault = "ordinary" if fault == "ordinary" else None
                self.engine.pause, self.engine.extra_writer = fault == "paused", fault == "extra"
                self.protect()
                self.assertIsNone(self.status()["active_operation"])
                for action in ("enter", "drain", "backup", "start", "release"):
                    self.assertNotIn(action, self.engine.calls)

    def test_crash_after_stop_requires_explicit_recovery_and_reestablishes_fence(self):
        self.engine.crash_after_stop = True
        self.journal.claim_protection(self.operation, self.generation)
        with self.assertRaises(KeyboardInterrupt):
            self.protector(self.operation)
        self.engine.held = False  # Missing marker cannot authorize a normal bootstrap.
        reloaded = UP.Journal(self.path, self.config.installation_id, secure=False)
        reloaded.begin_generation(str(uuid.uuid4()))
        self.assertEqual("recovery_required", reloaded.status()["operation"]["phase"])
        with self.assertRaises(UP.Refusal):
            reloaded.reconcile(self.operation)
        reloaded.claim_protection(self.operation, str(uuid.uuid4()), recover=True)
        self.protector.journal, self.journal = reloaded, reloaded
        self.protector(self.operation, recovery=True)
        self.assertIsNone(self.status()["active_operation"])
        self.assertNotIn("backup", self.engine.calls)
        self.assertLess(self.engine.calls.index("ensure_fence"), self.engine.calls.index("start"))
        self.assertFalse(self.engine.held)

    def test_post_release_failure_reestablishes_owned_hold(self):
        self.engine.fault = "post_release"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertTrue(self.engine.held)
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertTrue(self.status()["operation"]["protection"]["hold_owned"])
        self.assertFalse(self.status()["operation"]["protection"]["services_recovered"])

    def test_timed_out_enter_never_retries_or_releases_until_explicit_settled_recovery(self):
        self.engine.fault = "delayed_enter"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertEqual("enter", self.engine.pending_window)
        self.assertEqual(1, self.engine.calls.count("enter"))
        for action in ("drain", "backup", "start", "release"):
            self.assertNotIn(action, self.engine.calls)
        self.engine.complete_pending_window()
        self.assertTrue(self.engine.held)
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.journal.claim_protection(self.operation, self.generation, recover=True)
        self.protector(self.operation, recovery=True)
        self.assertIsNone(self.status()["active_operation"])
        self.assertFalse(self.engine.held)
        self.assertNotIn("backup", self.engine.calls)
        self.assertEqual(1, self.engine.calls.count("release"))

    def test_timed_out_release_keeps_host_ownership_and_prevents_a_second_window_mutation(self):
        self.engine.fault = "delayed_release"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertEqual("release", self.engine.pending_window)
        self.assertTrue(self.engine.held)
        self.assertEqual(1, self.engine.calls.count("release"))
        enter_count = self.engine.calls.count("enter")
        self.journal.claim_protection(self.operation, self.generation, recover=True)
        self.protector(self.operation, recovery=True)
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual(enter_count, self.engine.calls.count("enter"))
        self.assertEqual(1, self.engine.calls.count("release"))
        self.engine.complete_pending_window()
        self.assertFalse(self.engine.held)
        self.journal.claim_protection(self.operation, self.generation, recover=True)
        self.protector(self.operation, recovery=True)
        self.assertIsNone(self.status()["active_operation"])
        self.assertEqual("protection_verified", self.status()["operation"]["error"])
        self.assertFalse(self.engine.held)
        self.assertEqual(1, self.engine.calls.count("backup"))

    def test_pending_fence_oneoff_keeps_originals_stopped_until_it_settles(self):
        self.engine.fault = "delayed_oneoff"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual("fence", self.engine.pending_window)
        self.assertFalse(self.engine.running)
        self.assertTrue(self.engine.held)
        self.assertNotIn("start", self.engine.calls)
        self.assertNotIn("release", self.engine.calls)
        self.engine.complete_pending_window()
        self.journal.claim_protection(self.operation, self.generation, recover=True)
        self.protector(self.operation, recovery=True)
        self.assertIsNone(self.status()["active_operation"])
        self.assertTrue(self.engine.running)
        self.assertFalse(self.engine.held)
        self.assertEqual(1, self.engine.calls.count("backup"))
        self.assertEqual(1, self.engine.calls.count("start"))

    def test_release_receipt_cannot_clear_host_ownership_while_its_exec_remains_unsettled(self):
        self.engine.fault = "release_not_settled"
        self.protect()
        self.assertEqual(self.operation, self.status()["active_operation"])
        self.assertEqual("recovery_required", self.status()["operation"]["phase"])
        self.assertEqual("release", self.engine.pending_window)
        self.assertFalse(self.engine.held)
        self.assertEqual(1, self.engine.calls.count("release"))
        self.assertEqual("recovery_required", self.status()["operation"]["protection"]["phase"])
        self.engine.complete_pending_window()
        self.journal.claim_protection(self.operation, self.generation, recover=True)
        self.protector(self.operation, recovery=True)
        self.assertIsNone(self.status()["active_operation"])
        self.assertEqual("protection_verified", self.status()["operation"]["error"])
        self.assertFalse(self.engine.held)

    def test_root_action_only_and_accepted_intent_precedes_async_worker(self):
        entered, resume = threading.Event(), threading.Event()
        observed = []
        def protector(operation, recovery):
            observed.append(json.loads(self.path.read_bytes())["operations"][operation]["checkpoint"])
            entered.set()
            resume.wait(5)
        controller = UP.Controller(self.config, self.journal, protector=protector)
        self.addCleanup(controller.workers.shutdown, wait=True)
        request = HELPER.request("protect", operation_id=self.operation)
        with self.assertRaises(UP.Refusal) as refusal:
            controller.dispatch(request, 1000)
        self.assertEqual("authentication_failed", refusal.exception.reason)
        result = controller.dispatch(request, 0)
        self.assertTrue(entered.wait(2))
        self.assertEqual("protection_started", result["operation"]["checkpoint"])
        self.assertEqual(["protection_started"], observed)
        resume.set()

    def test_protection_schema_unknown_fields_types_and_overclaims_refuse(self):
        self.protect()
        valid = self.journal.value
        mutations = {"phase": [], "archive_bytes": True, "archive_sha256": "bad", "source_image_id": "mutable-tag",
                     "local_attachment_disks": -1, "offsite_uploaded": None, "hold_owned": True,
                     "custody_verified": False, "error": "configuration_changed", "customer_secret": "private"}
        for key, bad in mutations.items():
            value = copy.deepcopy(valid)
            value["operations"][self.operation]["protection"][key] = bad
            with self.subTest(key=key), self.assertRaises(UP.Refusal) as refusal:
                UP.validate_journal(value, self.config.installation_id)
            self.assertEqual("journal_corrupt", refusal.exception.reason)

    def test_legacy_version_journal_stays_readable(self):
        value = copy.deepcopy(self.journal.value)
        value["operations"][self.operation]["executor_version"] = "0.1.0"
        UP.validate_journal(value, self.config.installation_id)

    def test_missing_overlay_hash_blocks_before_fence(self):
        del self.config.value["overlay_sha256"]
        self.protect()
        self.assertEqual("protection_unavailable", self.status()["operation"]["error"])
        self.assertNotIn("enter", self.engine.calls)

    def test_runtime_key_mismatch_or_invalid_cipher_blocks_before_fence(self):
        original = self.engine.effective_keys
        def different(container):
            value = original(container)
            if container == self.engine.ids["queue"]:
                value = {**value, "current": "p" * 32, "fingerprints": [hashlib.sha256(b"p" * 32).hexdigest()]}
            return value
        self.engine.effective_keys = different
        self.protect()
        self.assertEqual("custody_failed", self.status()["operation"]["error"])
        self.assertNotIn("enter", self.engine.calls)

    def test_partial_resume_can_finish_but_partial_drain_remains_held(self):
        self.journal.claim_protection(self.operation, self.generation)
        context, keys = self.protector.baseline(self.operation)
        directory = self.root / "protection" / self.operation
        directory.mkdir(parents=True)
        UP.atomic_write(directory / "keys.json", keys)
        stopped = {self.engine.ids["queue"]}
        original_inspect = self.engine.inspect
        def inspect(container):
            value = original_inspect(container)
            value["state"]["Running"] = container not in stopped
            return value
        self.engine.inspect = inspect
        context["stage"] = "drain_intent"
        with self.assertRaises(UP.Refusal):
            self.protector.recover(directory, self.operation, context)
        self.assertNotIn("start", self.engine.calls)
        context["stage"] = "resume_intent"
        resumed = []
        def start(ids):
            self.assertTrue(self.engine.held)
            resumed.append(ids)
            stopped.clear()
        self.engine.start = start
        self.protector.recover(directory, self.operation, context)
        self.assertEqual([{"queue": self.engine.ids["queue"]}], resumed)
        self.assertFalse(self.engine.held)

    def test_manual_start_reset_of_historical_restart_counts_is_expected(self):
        restarts = {service: 2 for service in PROTECT.SERVICES}
        original_inspect = self.engine.inspect
        def inspect(container):
            value = original_inspect(container)
            value["restarts"] = restarts[value["service"]]
            return value
        original_start = self.engine.start
        def start(ids):
            original_start(ids)
            for service in ids:
                restarts[service] = 0
        self.engine.inspect, self.engine.start = inspect, start
        self.protect()
        self.assertEqual("protection_verified", self.status()["operation"]["error"])

    def test_fixed_docker_commands_pin_old_image_and_never_force_kill(self):
        default = PROTECT.Protector(self.config, self.journal, self.root, API, secure=False)
        self.assertIsInstance(default.engine, PROTECT.DockerEngine)
        self.assertEqual(self.root, default.engine.state_dir)
        engine = PROTECT.DockerEngine(self.config, API, self.root)
        directory = self.root / "protection" / self.operation
        directory.mkdir(parents=True)
        UP.atomic_write(directory / "image.yml", {"services": {"web": {"image": IMAGE}}})
        commands = []
        def capture(command, **kwargs):
            commands.append(command)
            return 0, b"{}"
        fake_api = types.SimpleNamespace(**API.__dict__)
        fake_api.capture, fake_api.trusted = capture, lambda *_args, **_kwargs: None
        engine.api = fake_api
        engine.drain(self.engine.ids, 120)
        self.assertIn("--timeout=-1", commands[0])
        self.assertIn("--signal=TERM", commands[0])
        engine.inspect = lambda _: {"state": {"Running": False}}
        engine.require_source = lambda *_: None
        engine.settled = lambda *_: None
        engine.commands_settled = lambda *_: None
        engine.ensure_window(self.engine.ids, self.operation, IMAGE)
        command = commands[-1]
        for option in ("--entrypoint", "--no-deps", "--pull=never", str(directory / "image.yml")):
            self.assertIn(option, command)
        self.assertEqual("php", command[command.index("--entrypoint") + 1])
        for forbidden in ("kill", "up", "migrate", "pull", "restart"):
            self.assertNotIn(forbidden, command)


class EffectiveBindingCaptureTests(unittest.TestCase):
    """Execute the fixed PHP with a local stub; no Laravel/provider/Docker writes."""

    def test_operator_overrides_are_applied_before_private_capture_and_backup_binding(self):
        php = shutil.which("php")
        if not php:
            self.skipTest("PHP unavailable for the generated-command boundary")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "vendor").mkdir()
            (root / "bootstrap").mkdir()
            (root / "vendor/autoload.php").write_text(r'''<?php
namespace Illuminate\Contracts\Console {
    class Kernel {
        public function bootstrap() {}
        public function handle($input, $output) { echo '{"schema":1}'; return 0; }
        public function terminate($input, $status) {}
    }
}
namespace App\Support\Settings {
    class OperatorSettings {
        public function applyOverrides() { $GLOBALS['fixture_config']->set('wayfindr.backup', ['disk'=>'operator']); }
    }
}
namespace App\Support\Backup {
    class BackupService { public static function appKeyFingerprints() { return [str_repeat('a',64)]; } }
}
namespace Illuminate\Support\Facades {
    class DB {
        public static function connection() { return new class { public function getDriverName() { return 'pgsql'; } }; }
        public static function selectOne($sql) { return (object)['writers'=>0]; }
    }
}
namespace Symfony\Component\Console\Input { class ArrayInput { public function __construct($args) {} } }
namespace Symfony\Component\Console\Output { class ConsoleOutput {} }
namespace {
    class FixtureConfig {
        private array $values = ['database'=>['connection'=>'fixture'], 'filesystems'=>[], 'wayfindr.attachments'=>[],
            'wayfindr.backup'=>['disk'=>'baseline'], 'wayfindr.erasure'=>[], 'app.key'=>'fixture-key', 'app.previous_keys'=>[], 'app.cipher'=>'AES-256-CBC'];
        public function get($key) { return $this->values[$key] ?? null; }
        public function set($key, $value) { $this->values[$key] = $value; }
    }
    class FixtureApp extends \ArrayObject { public function make($class) { return new $class; } }
    function config($key, $default=null) { return $GLOBALS['fixture_config']->get($key) ?? $default; }
}
''')
            (root / "bootstrap/app.php").write_text("<?php $GLOBALS['fixture_config']=new FixtureConfig; return new FixtureApp(['config'=>$GLOBALS['fixture_config']]);")
            commands = []
            def capture(command, **_kwargs):
                commands.append(command)
                position = command.index("-r")
                result = subprocess.run([php, *command[position:]], cwd=root, env={**os.environ, "FIXTURE_ENV": "fixture"},
                                        capture_output=True, timeout=10)
                return result.returncode, result.stdout
            api = types.SimpleNamespace(**API.__dict__)
            api.capture = capture
            config = types.SimpleNamespace(value={"install_dir": str(root), "compose_project": "fixture"})
            engine = PROTECT.DockerEngine(config, api, root)
            engine.require_source = lambda *_args: None
            engine.pinned_compose = lambda *_args: ["docker", "compose"]
            engine.inspect = lambda *_args: {"image": IMAGE, "state": {"Running": False, "ExitCode": 0}}
            captured = engine.effective_keys("b" * 64)
            def binding(disk):
                code = r'''echo hash('sha256',serialize([['connection'=>'fixture'],[],[],['disk'=>$argv[1]],[],[str_repeat('a',64)]]));'''
                return subprocess.check_output([php, "-r", code, disk], timeout=10).decode()
            self.assertEqual(binding("operator"), captured["capture_binding_sha256"])
            self.assertNotEqual(binding("baseline"), captured["capture_binding_sha256"])
            environment = hashlib.sha256(b'{"FIXTURE_ENV":"fixture"}').hexdigest()
            context = {"containers": {}, "environment_binding": {"keys": ["FIXTURE_ENV"], "sha256": environment},
                       "capture_binding_sha256": binding("baseline")}
            operation = str(uuid.uuid4())
            with self.assertRaisesRegex(UP.Refusal, "backup_failed"):
                engine.backup(operation, IMAGE, context)
            context["capture_binding_sha256"] = captured["capture_binding_sha256"]
            self.assertEqual({"schema": 1}, engine.backup(operation, IMAGE, context))
            self.assertEqual(3, len(commands))


class DockerSettlementTests(unittest.TestCase):
    """Exercise real settlement guards; every Docker response is synthetic."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = Config(self.root)
        self.ids = Engine().ids
        self.operation = str(uuid.uuid4())
        self.inspection = {"execs": [], "running": True}
        self.inspections = []
        self.processes = b"PID COMMAND\n123 php artisan reverb:start --port=8080\n"
        self.top_code = 0
        self.capture_seconds = 0
        self.capture_error = None
        self.now = 1000.0
        clock = types.SimpleNamespace(monotonic=lambda: self.now, sleep=self.advance)
        timer = patch.object(PROTECT, "time", clock)
        timer.start()
        self.addCleanup(timer.stop)
        self.present = False
        self.oneoff = "8" * 64
        self.state = {"Status": "exited", "Running": False, "Paused": False, "Restarting": False,
                      "Dead": False, "OOMKilled": False, "Error": "", "ExitCode": 0}
        self.calls = []
        self.timeouts = []
        api = types.SimpleNamespace(**API.__dict__)
        api.capture = self.capture
        self.engine = PROTECT.DockerEngine(self.config, api, self.root)

    def capture(self, command, **kwargs):
        self.calls.append(command)
        self.timeouts.append(kwargs.get("timeout"))
        self.now += self.capture_seconds
        if self.capture_error is not None:
            raise self.capture_error
        args = command[5:]
        if args[0] == "inspect":
            value = (self.inspections.pop(0) if self.inspections else self.inspection) if ".ExecIDs" in args[2] else {"state": self.state}
            return 0, json.dumps(value).encode()
        if args[0] == "top":
            # The daemon uses the PID column to select the container's tasks.
            # A command-only ps listing fails before its contents are returned.
            fields = args[3].split(",") if len(args) == 4 and args[2] == "-eo" else []
            if "pid" not in fields:
                return 1, b""
            return self.top_code, self.processes
        if args[0] == "ps":
            return 0, self.oneoff.encode() if self.present else b""
        raise AssertionError("A settlement refusal must precede every Docker side effect")

    def advance(self, seconds):
        self.assertGreater(seconds, 0)
        self.assertLessEqual(seconds, PROTECT.EXEC_SETTLE_POLL_SECONDS)
        self.now += seconds

    def refusal(self, action):
        with self.assertRaises(UP.Refusal) as failure:
            action()
        self.assertEqual("recovery_required", failure.exception.reason)
        self.assertTrue(all(command[5] in {"inspect", "top", "ps"} for command in self.calls))

    def test_empty_execs_and_normal_processes_or_stopped_container_are_settled(self):
        self.engine.commands_settled(self.ids["web"])
        self.assertEqual("top", self.calls[-1][5])
        self.calls.clear()
        self.inspection = {"execs": None, "running": False}
        self.engine.commands_settled(self.ids["web"])
        self.assertEqual(1, len(self.calls))

    def test_created_or_running_exec_id_blocks_every_window_action_before_another_exec(self):
        self.inspection["execs"] = ["9" * 64]
        for action in ("enter", "status", "release"):
            with self.subTest(action=action):
                self.refusal(lambda: self.engine.window(self.ids["web"], self.operation, action))

    def test_transient_health_check_exec_must_finish_before_process_verification(self):
        self.inspections = [{"execs": ["9" * 64], "running": True}, {"execs": [], "running": True}]
        try:
            self.engine.commands_settled(self.ids["web"])
        except UP.Refusal as failure:
            self.fail("A transient exec must be allowed to settle before refusal: " + failure.reason)
        self.assertEqual(["inspect", "inspect", "top"], [command[5] for command in self.calls])
        self.assertAlmostEqual(1000 + PROTECT.EXEC_SETTLE_POLL_SECONDS, self.now)

    def test_unknown_created_or_long_running_exec_remains_a_bounded_refusal(self):
        self.inspection = {"execs": ["9" * 64], "running": False}
        self.refusal(lambda: self.engine.commands_settled(self.ids["web"]))
        self.assertAlmostEqual(1000 + PROTECT.EXEC_SETTLE_SECONDS, self.now)
        self.assertTrue(all(command[5] == "inspect" for command in self.calls))
        self.assertTrue(all(0 < timeout <= PROTECT.EXEC_SETTLE_SECONDS for timeout in self.timeouts))

    def test_inspection_and_process_commands_share_the_remaining_settlement_budget(self):
        self.capture_seconds = 2
        self.inspections = [{"execs": ["9" * 64], "running": True}, {"execs": [], "running": True}]
        self.engine.commands_settled(self.ids["web"])
        self.assertEqual(3, len(self.timeouts))
        for observed, expected in zip(self.timeouts, [10, 7.9, 5.9]):
            self.assertAlmostEqual(expected, observed)

    def test_slow_daemon_or_process_response_cannot_extend_admission_past_deadline(self):
        for elapsed in (PROTECT.EXEC_SETTLE_SECONDS, PROTECT.EXEC_SETTLE_SECONDS / 2):
            with self.subTest(command_seconds=elapsed):
                self.calls.clear()
                self.capture_seconds = elapsed
                self.refusal(lambda: self.engine.commands_settled(self.ids["web"]))

    def test_daemon_error_is_not_retried_or_given_an_unbounded_timeout(self):
        self.capture_seconds = PROTECT.EXEC_SETTLE_SECONDS
        self.capture_error = subprocess.TimeoutExpired("fixture-docker", PROTECT.EXEC_SETTLE_SECONDS)
        self.refusal(lambda: self.engine.commands_settled(self.ids["web"]))
        self.assertEqual(1, len(self.calls))
        self.assertEqual(PROTECT.EXEC_SETTLE_SECONDS, self.timeouts[0])
        self.assertEqual(1000 + PROTECT.EXEC_SETTLE_SECONDS, self.now)

    def test_orphaned_window_process_blocks_even_after_exec_metadata_disappears(self):
        for action in ("enter", "release"):
            with self.subTest(action=action):
                self.processes = ("PID COMMAND\n123 php artisan wayfindr:upgrade-window " + self.operation + " --action=" + action + " --json\n").encode()
                self.refusal(lambda: self.engine.window(self.ids["web"], self.operation, "enter"))

    def test_malformed_exec_inspection_cannot_authorize_recovery(self):
        for value in ({}, {"execs": [], "running": True, "unexpected": True}, {"execs": [], "running": 1},
                      {"execs": "", "running": True}, {"execs": False, "running": True},
                      {"execs": [None], "running": True}, {"execs": [1], "running": True},
                      {"execs": ["invalid-exec-id"], "running": True}):
            with self.subTest(value=value):
                self.inspection = value
                self.refusal(lambda: self.engine.commands_settled(self.ids["web"]))

    def test_failed_or_empty_process_listing_cannot_authorize_recovery(self):
        for code, output in ((1, b"private failure"), (0, b""), (0, b" \n")):
            with self.subTest(code=code, output=output):
                self.top_code, self.processes = code, output
                self.refusal(lambda: self.engine.commands_settled(self.ids["web"]))

    def test_named_oneoffs_require_a_genuine_terminal_state(self):
        self.present = True
        valid = self.state.copy()
        for key, value in (("Status", "created"), ("Status", "running"), ("Running", True), ("Paused", True),
                           ("Restarting", True), ("Dead", True), ("OOMKilled", True), ("Error", "unsettled"),
                           ("ExitCode", True), ("ExitCode", -1)):
            with self.subTest(key=key, value=value):
                self.state = {**valid, key: value}
                self.assertTrue(self.engine.oneoff_active(self.engine.backup_name(self.operation)))
                self.refusal(lambda: self.engine.settled(self.ids, self.operation))
        self.state = valid
        self.assertFalse(self.engine.oneoff_active(self.engine.backup_name(self.operation)))
        self.engine.settled(self.ids, self.operation)

    def test_pending_named_fence_refuses_before_recovery_creates_another_oneoff(self):
        self.present = True
        self.state["Status"] = "created"
        self.refusal(lambda: self.engine.ensure_window(self.ids, self.operation, IMAGE))
        self.assertIn("name=^/wayfindr-updater-fence-" + self.operation + "$", self.calls[-2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
