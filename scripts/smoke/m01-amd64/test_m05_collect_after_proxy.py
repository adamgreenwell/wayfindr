#!/usr/bin/env python3
"""M05 retries a transient Docker visibility miss without changing role proof."""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


MODULE = Path(__file__).resolve().parents[1] / 'm05-amd64' / 'collect-after-proxy.py'
SPEC = importlib.util.spec_from_file_location('m05_collect_after_proxy', MODULE)
COLLECT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COLLECT)


class M05CollectAfterProxyTest(unittest.TestCase):
    def test_transient_visibility_miss_then_exact_role_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'source-roles-after_proxy.json'
            calls, pauses = [], []

            def run(command, *, check, timeout):
                calls.append((command, check, timeout))
                if len(calls) == 2:
                    roles = {role: str(index + 1) * 64 for index, role in enumerate(
                        ('web', 'queue', 'backup-queue', 'scheduler', 'reverb'))}
                    receipt.write_text(json.dumps({'stage': 'after_proxy', 'roles': roles}) + '\n')
                    return subprocess.CompletedProcess(command, 0)
                return subprocess.CompletedProcess(command, 1)

            self.assertTrue(COLLECT.collect(run, pauses.append, receipt))
            self.assertEqual(len(calls), 2)
            self.assertTrue(all(command[-1] == 'after_proxy' and not check and timeout == 15
                                for command, check, timeout in calls))
            self.assertEqual(pauses, [COLLECT.DELAY_SECONDS])

    def test_post_clear_visibility_miss_then_exact_role_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'source-roles-after_pull.json'
            calls, pauses = [], []

            def run(command, *, check, timeout):
                calls.append((command, check, timeout))
                if len(calls) == 2:
                    roles = {role: str(index + 1) * 64 for index, role in enumerate(
                        ('web', 'queue', 'backup-queue', 'scheduler', 'reverb'))}
                    receipt.write_text(json.dumps({'stage': 'after_pull', 'roles': roles}) + '\n')
                    return subprocess.CompletedProcess(command, 0)
                return subprocess.CompletedProcess(command, 1)

            self.assertTrue(COLLECT.collect(run, pauses.append, receipt, 'after_pull'))
            self.assertEqual(len(calls), 2)
            self.assertTrue(all(command[-1] == 'after_pull' and not check and timeout == 15
                                for command, check, timeout in calls))
            self.assertEqual(pauses, [COLLECT.DELAY_SECONDS])

    def test_permanent_failure_never_creates_or_accepts_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'source-roles-after_proxy.json'
            attempts = []

            def run(command, *, check, timeout):
                attempts.append(command)
                return subprocess.CompletedProcess(command, 1)

            self.assertFalse(COLLECT.collect(run, lambda _seconds: None, receipt))
            self.assertEqual(len(attempts), COLLECT.ATTEMPTS)
            self.assertFalse(receipt.exists())

    def test_partial_or_preexisting_receipt_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'source-roles-after_proxy.json'
            calls = []

            def run(command, *, check, timeout):
                calls.append(command)
                receipt.write_text('partial')
                return subprocess.CompletedProcess(command, 1)

            self.assertFalse(COLLECT.collect(run, lambda _seconds: None, receipt))
            self.assertEqual(len(calls), 1)
            self.assertFalse(COLLECT.collect(run, lambda _seconds: None, receipt))
            self.assertEqual(len(calls), 1)

    def test_zero_exit_without_receipt_does_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / 'source-roles-after_proxy.json'
            run = lambda command, **_kwargs: subprocess.CompletedProcess(command, 0)
            self.assertFalse(COLLECT.collect(run, lambda _seconds: None, receipt))


if __name__ == '__main__':
    unittest.main()
