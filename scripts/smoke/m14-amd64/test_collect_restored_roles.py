"""Run the shared M14 restore-role collector against bounded guest observations."""

import contextlib
import io
import json
from pathlib import Path
import runpy
from unittest import TestCase, mock


COLLECTOR = Path(__file__).resolve().parent.parent / "m01-amd64" / "collect-restored-roles.py"
ROLES = ("web", "queue", "backup-queue", "scheduler", "reverb")
PROCESSES = ("frankenphp", "php", "php", "php", "php")
IMAGE = "sha256:source-image"


class CollectRestoredRolesTest(TestCase):
    def test_m14_restore_uses_identity_pair_and_verifies_all_roles(self):
        written = {}

        def read_text(path, *args, **kwargs):
            name = str(path)
            if name == "/var/tmp/wayfindr-m01-proof/handoff/source-image.json":
                return json.dumps({"local_image_id": IMAGE, "index_digest": "sha256:source-index",
                                   "source_role_ids": {role: "f" * 64 for role in ROLES}})
            if name == "/root/m01-amd64/span":
                return "m14"
            if name == "/root/m01-amd64/release-pairs.json":
                return json.dumps({"identity": {"source_tag": "v1.7.1"}})
            for index, process in enumerate(PROCESSES, start=101):
                if name == f"/proc/{index}/comm":
                    return process + "\n"
            raise AssertionError(name)

        def command(args, text=False):
            if args[:2] == ("docker", "compose") and args[-2:] == ("-q", args[-1]):
                role = args[-1]
                if role in ROLES:
                    return f"{ROLES.index(role) + 1:064x}\n"
            if args[:2] == ("docker", "inspect"):
                index = int(args[2], 16)
                return json.dumps([{"Image": IMAGE, "State": {
                    "Running": True, "Status": "running", "Pid": 100 + index,
                    "Health": {"Status": "healthy"}}}])
            raise AssertionError(args)

        def exists(path):
            self.assertEqual(str(path), "/var/tmp/wayfindr-m01-proof/restored-roles.json")
            return False

        def write_text(path, value, *args, **kwargs):
            self.assertEqual(str(path), "/var/tmp/wayfindr-m01-proof/restored-roles.json")
            written["receipt"] = json.loads(value)
            return len(value)

        with mock.patch.object(Path, "read_text", read_text), \
             mock.patch.object(Path, "exists", exists), \
             mock.patch.object(Path, "write_text", write_text), \
             mock.patch("subprocess.check_output", side_effect=command), \
             contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(COLLECTOR), run_name="m14_restore_collector_test")

        receipt = written["receipt"]
        self.assertEqual(receipt["stage"], "independent_restore")
        self.assertEqual(receipt["source_release"], "v1.7.1")
        self.assertEqual(set(receipt["roles"]), set(ROLES))
        self.assertTrue(all(value["process_verified"] for value in receipt["roles"].values()))
