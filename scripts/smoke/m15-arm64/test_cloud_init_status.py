"""Keep the Lima boot exception limited to the observed deprecations."""

import unittest

from cloud_init_status import LIMA_DEPRECATIONS, boot_complete


class CloudInitStatusTest(unittest.TestCase):
    def test_clean_and_known_degraded_boots_complete(self):
        status = {
            "status": "done", "extended_status": "done", "datasource": "nocloud",
            "errors": [], "recoverable_errors": {},
        }
        self.assertTrue(boot_complete(0, status))
        status.update(extended_status="degraded done", recoverable_errors=LIMA_DEPRECATIONS)
        self.assertTrue(boot_complete(2, status))
        self.assertFalse(boot_complete(0, status))
        self.assertFalse(boot_complete(1, status))

    def test_other_errors_and_unfinished_boots_refuse(self):
        status = {
            "status": "done", "extended_status": "degraded done", "datasource": "nocloud",
            "errors": [], "recoverable_errors": LIMA_DEPRECATIONS,
        }
        for changes in (
            {"errors": ["boot failed"]},
            {"recoverable_errors": {**LIMA_DEPRECATIONS, "WARNING": ["unexpected"]}},
            {"recoverable_errors": {"DEPRECATED": ["another deprecated key"]}},
            {"status": "running"},
            {"datasource": None},
        ):
            with self.subTest(changes=changes):
                self.assertFalse(boot_complete(2, {**status, **changes}))
        self.assertFalse(boot_complete(2, None))
