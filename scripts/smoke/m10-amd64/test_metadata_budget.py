"""Bounded anonymous quota gate before the first M10 update operation."""

import importlib.util
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


MODULE = Path(__file__).with_name('metadata-budget.py')
SPEC = importlib.util.spec_from_file_location('m10_metadata_budget', MODULE)
budget = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(budget)
ROOT = MODULE.resolve().parents[3]
NOW = 1_800_000_000


def response(status=200, remaining=44, reset=NOW + 60, resource='core',
             limit=60, used=None, extra=''):
    return (f'HTTP/2 {status}\r\n'
            f'x-ratelimit-resource: {resource}\r\n'
            f'x-ratelimit-limit: {limit}\r\n'
            f'x-ratelimit-used: {limit - remaining if used is None else used}\r\n'
            f'x-ratelimit-remaining: {remaining}\r\n'
            f'x-ratelimit-reset: {reset}\r\n'
            f'{extra}\r\n').encode('ascii')


class MetadataBudgetTests(unittest.TestCase):
    def test_ready_at_exact_reserved_threshold_uses_one_probe_without_wait(self):
        fetched = []
        budget.verify(fetch=lambda: fetched.append(1) or response(remaining=44),
                      clock=lambda: NOW,
                      sleep=lambda _: self.fail('ready budget must not wait'))
        self.assertEqual(len(fetched), 1)

    def test_low_core_budget_waits_for_verified_reset_and_reprobes_once(self):
        replies = iter((response(remaining=43, reset=NOW + 11),
                        response(remaining=44, reset=NOW + 3611)))
        current = [NOW]
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            current[0] += seconds

        budget.verify(fetch=lambda: next(replies), clock=lambda: current[0], sleep=sleep)
        self.assertEqual(sleeps, [16])
        self.assertEqual(current[0], NOW + 16)

    def test_exhausted_core_budget_waits_but_never_takes_a_third_probe(self):
        for status in (403, 429):
            with self.subTest(status=status):
                calls = []

                def fetch():
                    calls.append(1)
                    return response(status=status, remaining=0, reset=NOW + 20)

                with self.assertRaises(budget.BudgetUnverified):
                    budget.verify(fetch=fetch, clock=lambda: NOW,
                                  sleep=lambda seconds: self.assertEqual(seconds, 25))
                self.assertEqual(len(calls), 2)

    def test_malformed_and_regional_counters_fail_closed(self):
        invalid = (
            response(resource='search'), response(limit=5000),
            response(used=15), response(extra='x-ratelimit-used: 16\r\n'),
            response(extra='x-ratelimit-remaining: 44\r\n'),
            response(extra='x-ratelimit-reset: 1800000060\r\n'),
            response(status=429, remaining=12),
            response(status=500, remaining=0),
            response(status=200, remaining=44, reset=NOW - 1),
            response(status=200, remaining=44, reset=NOW + budget.MAX_WAIT),
            response(status=200, remaining=44, extra='retry-after: 1\r\n'),
            response(status=200, remaining=43, reset=NOW - 10),
            response(status=200, remaining=43, reset=NOW + budget.MAX_WAIT),
            response(status=429, remaining=0, reset=NOW + 5,
                     extra='retry-after: 30\r\n'),
            response() + response(),
            response().replace(b'core', b'c\xffre'),
            response().replace(b'x-ratelimit-reset: 1800000060',
                               b'x-ratelimit-reset: yesterday'),
            b'HTTP/2 200\r\n\r\n',
        )
        for raw in invalid:
            with self.subTest(raw=raw[:35]):
                with self.assertRaises(budget.BudgetUnverified):
                    budget.decision(raw, NOW)

    def test_fetch_is_exact_anonymous_web_container_get_and_timeout_is_private(self):
        def run(args, **kwargs):
            self.assertEqual(args[:5], budget.DOCKER)
            self.assertEqual(args[5:10], ('exec', '-w', '/app/apps/server',
                                          budget.WEB, 'curl'))
            self.assertIn('--disable', args)
            self.assertEqual(args[-1], budget.URL)
            self.assertNotIn('--noproxy', args)
            self.assertIn(('--output', '/dev/null'), tuple(zip(args, args[1:])))
            self.assertNotIn('--location', args)
            self.assertFalse(any('Authorization' in arg or 'token' in arg.lower()
                                 for arg in args))
            self.assertEqual(kwargs['env'], {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'})
            self.assertEqual(kwargs['timeout'], 25)
            return subprocess.CompletedProcess(args, 0, response())

        self.assertEqual(budget.fetch_headers(run), response())
        with self.assertRaises(budget.BudgetUnverified):
            budget.fetch_headers(lambda args, **kwargs: (_ for _ in ()).throw(
                subprocess.TimeoutExpired(args, kwargs['timeout'], output=b'private headers')))

    def test_token_custody_and_stage_order_precede_all_m10_plans(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        observer = (ROOT / 'scripts/smoke/m01-amd64/observer-diagnostic.py').read_text()
        restarts = (ROOT / 'scripts/smoke/m10-amd64/run-restarts.py').read_text()
        self.assertIn('TOKEN_PATH.unlink()', observer)
        self.assertLess(source.index('run_step observer_adopt'),
                        source.index('run_step m10_metadata_budget'))
        self.assertLess(source.index('run_step m10_metadata_budget'),
                        source.index('run_step m10_early_restarts'))
        self.assertLess(source.index('run_step m10_early_restarts'),
                        source.index('run_step operator_plan'))
        self.assertLess(restarts.index("early_stage('preparation_plan')"),
                        restarts.index("early_stage('pre_migration_plan')"))
        with TemporaryDirectory() as directory:
            root = Path(directory)
            token, span, pairs, private = (root / 'token', root / 'span',
                                           root / 'pairs.json', root / 'private')
            span.write_text('restart\n')
            pairs.write_text(json.dumps({'identity': {
                'source_tag': 'v1.7.1', 'target_tag': 'v1.7.2'}}))
            token.write_text('private')
            with patch.object(budget, 'TOKEN', token), patch.object(budget, 'SPAN', span), \
                    patch.object(budget, 'PAIRS', pairs), patch.object(budget, 'PRIVATE', private):
                with self.assertRaises(budget.BudgetUnverified):
                    budget.context_verified()
                token.unlink()
                budget.context_verified()
                private.mkdir()
                with self.assertRaises(budget.BudgetUnverified):
                    budget.context_verified()
                private.rmdir()
                span.write_text('backup\n')
                with self.assertRaises(budget.BudgetUnverified):
                    budget.context_verified()

    def test_failure_emits_only_fixed_marker_without_a_network_probe(self):
        marker = StringIO()
        with patch.object(budget, 'context_verified', side_effect=ValueError('private token')), \
                patch.object(budget, 'verify', side_effect=AssertionError('network called')), \
                redirect_stderr(marker):
            self.assertEqual(budget.main(), 1)
        self.assertEqual(marker.getvalue(), 'M10_METADATA_BUDGET budget_unverified\n')


if __name__ == '__main__':
    unittest.main()
