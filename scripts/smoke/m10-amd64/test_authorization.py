#!/usr/bin/env python3
"""Synthetic M10 proof reuse and private session handoff checks."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


MODULE = Path(__file__).resolve().parent / 'authorization.py'
spec = importlib.util.spec_from_file_location('m10_authorization', MODULE)
authorization = importlib.util.module_from_spec(spec)
spec.loader.exec_module(authorization)


class M10AuthorizationTest(unittest.TestCase):
    def test_restarts_reuse_one_proof_across_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / authorization.MARKER
            admitted = 0

            def admit(limit):
                nonlocal admitted
                if admitted >= limit:
                    raise RuntimeError('synthetic shared operator throttle returned 429')
                admitted += 1

            def authenticate():
                admit(5)
                return 1300

            self.assertTrue(authorization.ensure_recent(marker, authenticate, now=1000))
            for _ in ('preparation_plan', 'pre_migration_plan', 'pre_migration_start',
                      'final_plan', 'final_start'):
                self.assertFalse(authorization.ensure_recent(marker, authenticate, now=1001))
                admit(10)
            self.assertEqual(admitted, 6)
            self.assertEqual(marker.stat().st_mode & 0o777, 0o600)

    def test_near_expiry_renews_and_bad_marker_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / authorization.MARKER
            authorization.ensure_recent(marker, lambda: 1300, now=1000)
            self.assertTrue(authorization.ensure_recent(marker, lambda: 1585, now=1285))
            self.assertFalse(authorization.ensure_recent(marker, lambda: None, now=1286))
            marker.write_text('{"schema":1,"expires_at":"1585"}')
            marker.chmod(0o600)
            with self.assertRaises(ValueError):
                authorization.ensure_recent(marker, lambda: 1600, now=1300)

    def test_slow_reauthentication_uses_post_call_clock_and_keeps_expiry_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / authorization.MARKER
            # The server issues a five-minute expiry after a three-second
            # round trip. The old pre-call bound rejected this valid proof.
            with patch.object(authorization.time, 'time', side_effect=[1000.1, 1003.2]):
                self.assertTrue(authorization.ensure_recent(marker, lambda: 1303))
            self.assertEqual(marker.read_text(), '{"schema": 1, "expires_at": 1303}\n')

            marker.unlink()
            with patch.object(authorization.time, 'time', side_effect=[2000.1, 2003.2]):
                with self.assertRaisesRegex(ValueError, 'proof expiry is invalid'):
                    authorization.ensure_recent(marker, lambda: 2305)
            self.assertFalse(marker.exists())

            with patch.object(authorization.time, 'time', side_effect=[3000.1, 3003.2]):
                with self.assertRaisesRegex(ValueError, 'proof expiry is invalid'):
                    authorization.ensure_recent(marker, lambda: 3003)
            self.assertFalse(marker.exists())

    def test_handoff_carries_only_private_cookie_and_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, destination = root / 'source', root / 'destination'
            source.mkdir()
            destination.mkdir()
            (source / 'cookies.txt').write_bytes(b'private-cookie')
            (source / 'cookies.txt').chmod(0o600)
            authorization.ensure_recent(source / authorization.MARKER,
                                        lambda: 1300, now=1000)
            authorization.handoff(source, destination)
            for name in authorization.FILES:
                self.assertEqual((destination / name).read_bytes(), (source / name).read_bytes())
                self.assertEqual((destination / name).stat().st_mode & 0o777, 0o600)
            (source / 'cookies.txt').chmod(0o644)
            with self.assertRaises(ValueError):
                authorization.handoff(source, destination)


if __name__ == '__main__':
    unittest.main()
