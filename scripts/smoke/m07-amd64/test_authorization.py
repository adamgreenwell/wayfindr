#!/usr/bin/env python3
"""Synthetic M07 session reuse checks; no operator credentials leave a VM."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


MODULE = Path(__file__).resolve().parent / 'authorization.py'
spec = importlib.util.spec_from_file_location('m07_authorization', MODULE)
authorization = importlib.util.module_from_spec(spec)
spec.loader.exec_module(authorization)


class M07AuthorizationTest(unittest.TestCase):
    def test_replay_keeps_one_password_proof_inside_shared_throttle_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'm07-authorization.json'
            admitted = 0

            def authenticate():
                admit(5)
                return 1300

            def admit(limit):
                nonlocal admitted
                if admitted >= limit:
                    raise RuntimeError('synthetic shared operator throttle returned 429')
                admitted += 1

            self.assertTrue(authorization.ensure_recent(marker, authenticate, now=1000))
            # Two Plan, one Start and two Cancel requests for the cancelled
            # operation; then two Plan and two Start requests for the update.
            writes = ('cancel_plan', 'cancel_plan_replay', 'cancel_start',
                      'cancel', 'cancel_replay', 'update_plan',
                      'update_plan_replay', 'update_start', 'update_start_replay')
            for _ in writes:
                self.assertFalse(authorization.ensure_recent(marker, authenticate, now=1001))
                admit(10)
            self.assertEqual(admitted, 10)
            self.assertEqual(marker.stat().st_mode & 0o777, 0o600)

    def test_renews_only_when_proof_nears_expiry(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'm07-authorization.json'
            authorization.record(marker, 1300, now=1000)
            calls = []
            self.assertFalse(authorization.ensure_recent(marker, lambda: calls.append(1), now=1284))
            self.assertTrue(authorization.ensure_recent(marker, lambda: 1585, now=1285))
            self.assertEqual(calls, [])
            self.assertTrue(authorization.reusable(marker, now=1286))

    def test_malformed_or_exposed_marker_cannot_skip_password_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'm07-authorization.json'
            marker.write_text('{"schema":1,"expires_at":"1300"}')
            marker.chmod(0o600)
            with self.assertRaises(ValueError):
                authorization.ensure_recent(marker, lambda: 1300, now=1000)
            marker.write_text('{"schema":1,"expires_at":1300}')
            marker.chmod(0o644)
            with self.assertRaises(ValueError):
                authorization.ensure_recent(marker, lambda: 1300, now=1000)

    def test_handoff_keeps_session_cookie_private(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'cancel.cookies'
            destination = Path(directory) / 'primary.cookies'
            source.write_bytes(b'# Netscape HTTP Cookie File\nlocal-session\n')
            source.chmod(0o600)
            destination.write_bytes(b'old-session')
            destination.chmod(0o600)
            authorization.handoff_cookie(source, destination)
            self.assertEqual(destination.read_bytes(), source.read_bytes())
            self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
            source.chmod(0o644)
            with self.assertRaises(ValueError):
                authorization.handoff_cookie(source, destination)


if __name__ == '__main__':
    unittest.main()
