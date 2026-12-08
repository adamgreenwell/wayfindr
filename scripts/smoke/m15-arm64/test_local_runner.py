"""Exercise both invocation modes before any VM is started."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
RUNNER = ROOT / "scripts/smoke/m15-arm64/run-two-vms.sh"


class LocalRunnerTest(unittest.TestCase):
    def invoke(self, *arguments, actions=False, dirty=False, off_main=False, token=""):
        with tempfile.TemporaryDirectory() as directory:
            scratch = Path(directory)
            commands = {
                "uname": """
case "$1" in
  -s) echo Darwin ;;
  -m) echo arm64 ;;
  *) exit 2 ;;
esac
""",
                "git": """
case "$1" in
  rev-parse) printf '%040d\n' 1 ;;
  status) if [ "$TEST_DIRTY" = true ]; then echo '?? scripts/unreviewed.sh'; fi ;;
  ls-remote) printf '%040d\trefs/heads/main\n' "$TEST_MAIN" ;;
  *) exit 2 ;;
esac
""",
                "limactl": """
case "$1" in
  stop|delete) exit 0 ;;
  start) ;;
  *) exit 2 ;;
esac
token_file="$WAYFINDR_M15_ARM64_DIR/github-api-token"
test -f "$token_file" || exit 3
if [ -s "$token_file" ]; then
  echo 'VM start reached with a token' >&2
else
  echo 'VM start reached without a token' >&2
fi
exit 72
""",
            }
            for name, program in commands.items():
                path = scratch / name
                path.write_text("#!/bin/sh\n" + program)
                path.chmod(0o700)
            env = {
                **os.environ,
                "PATH": f"{scratch}:{os.environ['PATH']}",
                "GITHUB_ACTIONS": str(actions).lower(),
                "RUNNER_OS": "macOS",
                "RUNNER_ARCH": "ARM64",
                "TEST_DIRTY": str(dirty).lower(),
                "TEST_MAIN": "2" if off_main else "1",
                "WAYFINDR_M15_ARM64_DIR": str(scratch / "evidence"),
                "WAYFINDR_M15_ARM64_STORE": "classic",
                "WAYFINDR_M01_GITHUB_API_TOKEN": token,
            }
            result = subprocess.run(
                ["bash", RUNNER, *arguments], cwd=ROOT, env=env, capture_output=True,
                text=True, timeout=10,
            )
            self.assertFalse((scratch / "evidence/github-api-token").exists())
            return result

    def test_local_checks_the_checkout_before_starting(self):
        for changes, message in (
            ({"dirty": True}, "requires a clean checkout"),
            ({"off_main": True}, "requires the current published main commit"),
        ):
            with self.subTest(changes=changes):
                result = self.invoke("--local", **changes)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)
                self.assertNotIn("VM start reached", result.stderr)

    def test_local_discards_an_ambient_token(self):
        result = self.invoke("--local", token="stub-token")
        self.assertEqual(result.returncode, 72, result.stderr)
        self.assertIn("VM start reached without a token", result.stderr)

    def test_actions_still_require_the_scoped_token(self):
        missing = self.invoke(actions=True)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("Scoped GitHub API token unavailable", missing.stderr)
        result = self.invoke(actions=True, token="stub-token")
        self.assertEqual(result.returncode, 72, result.stderr)
        self.assertIn("VM start reached with a token", result.stderr)
