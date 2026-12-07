#!/usr/bin/env python3
"""Only fixed M10 early-restart reasons may leave the guest log."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


MODULE = Path(__file__).resolve().parent / 'diagnostics.py'
spec = importlib.util.spec_from_file_location('m10_diagnostics', MODULE)
diagnostics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostics)


class M10DiagnosticsTest(unittest.TestCase):
    def test_known_failure_is_bounded(self):
        self.assertEqual(diagnostics.marker('preparation_interrupt',
            RuntimeError('interruption_not_observed')),
            'M10_EARLY_DIAG stage=preparation_interrupt reason=interruption_not_observed')
        self.assertEqual(diagnostics.marker('pre_migration_plan',
            RuntimeError('operation-id=private')),
            'M10_EARLY_DIAG stage=pre_migration_plan reason=unclassified_runtime')

    def test_filter_ignores_private_and_unrecognized_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private.log'
            log.write_text('operation_id=private-uuid\n'
                           'M10_EARLY_DIAG stage=bad_stage reason=interruption_not_observed\n'
                           'M10_EARLY_DIAG stage=preparation_interrupt reason=private_secret\n'
                           'M10_EARLY_DIAG stage=preparation_interrupt reason=interruption_binding\n'
                           'traceback with private data\n')
            self.assertEqual(diagnostics.filter_log(log),
                'M10_EARLY_DIAG stage=preparation_interrupt reason=interruption_binding')
            self.assertNotIn('private', diagnostics.filter_log(log))

    def test_unexpected_exception_has_only_class_code(self):
        result = diagnostics.marker('not-a-stage', KeyError('secret-token'))
        self.assertEqual(result,
            'M10_EARLY_DIAG stage=setup reason=invalid_observation')

    def test_nested_plan_projects_only_fixed_fields_from_private_output(self):
        stdout = ('M01_PLAN_STEP csrf\n'
                  '/operator/updates/plan 429 private-response-cookie\n'
                  'M01_PLAN_STEP submit\n'
                  'M01_PLAN_HTTP submit/429/metadata_rate_limited\n'
                  'M01_PLAN_HTTP submit/429/private-response-cookie\n'
                  'M01_PLAN_STATE blocked/plan_reported/prepare_failed\n')
        self.assertEqual(diagnostics.nested_plan_markers(stdout, 'secret traceback\n'), [
            'M10_PLAN_STEP submit',
            'M10_PLAN_HTTP submit/429/metadata_rate_limited',
            'M10_PLAN_STATE blocked/plan_reported/prepare_failed',
        ])
        self.assertEqual(diagnostics.nested_plan_markers('password=private\n', ''), [])

    def test_nested_plan_filter_never_emits_private_log_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'private.log'
            log.write_text('private operation-id and cookie\n'
                           'M10_PLAN_STEP submit\n'
                           'M10_PLAN_HTTP submit/429/metadata_rate_limited\n'
                           'M10_PLAN_HTTP submit/429/private-cookie\n'
                           'M10_PLAN_STATE blocked/plan_reported/prepare_failed\n'
                           'Traceback: private body\n')
            self.assertEqual(diagnostics.filter_nested_plan(log), [
                'M10_PLAN_STEP submit',
                'M10_PLAN_HTTP submit/429/metadata_rate_limited',
                'M10_PLAN_STATE blocked/plan_reported/prepare_failed',
            ])
            self.assertNotIn('private', '\n'.join(diagnostics.filter_nested_plan(log)))


if __name__ == '__main__':
    unittest.main()
