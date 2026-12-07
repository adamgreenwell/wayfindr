"""Bounded anonymous quota gate before either M06 update operation."""

import importlib.util
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


MODULE = Path(__file__).with_name('metadata-budget.py')
SPEC = importlib.util.spec_from_file_location('m06_metadata_budget', MODULE)
budget = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(budget)
ROOT = MODULE.resolve().parents[3]
NOW = 1_800_000_000


def response(status=200, remaining=44, reset=NOW + 60, resource='core',
             limit=60, extra=''):
    return (f'HTTP/2 {status}\r\n'
            f'x-ratelimit-resource: {resource}\r\n'
            f'x-ratelimit-limit: {limit}\r\n'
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

                with self.assertRaises(budget.BudgetUnverified) as failure:
                    budget.verify(fetch=fetch, clock=lambda: NOW,
                                  sleep=lambda seconds: self.assertEqual(seconds, 25))
                self.assertEqual(failure.exception.reason, 'first_low_second_low')
                self.assertEqual(len(calls), 2)

    def test_first_probe_failure_has_fixed_reason_without_wait_or_retry(self):
        for fetch in (lambda: b'private malformed headers',
                      lambda: (_ for _ in ()).throw(OSError('private curl detail'))):
            with self.subTest(fetch=fetch):
                calls = []

                def first_only():
                    calls.append(1)
                    return fetch()

                with self.assertRaises(budget.BudgetUnverified) as failure:
                    budget.verify(fetch=first_only, clock=lambda: NOW,
                                  sleep=lambda _: self.fail('invalid first probe must not wait'))
                self.assertEqual(failure.exception.reason, 'first_probe_invalid')
                self.assertEqual(len(calls), 1)

    def test_low_first_probe_then_invalid_second_probes_once_after_reset(self):
        for second in (response(resource='search', reset=NOW + 3611),
                       OSError('private curl detail')):
            with self.subTest(second=type(second)):
                replies = iter((response(remaining=43, reset=NOW + 11), second))
                calls, sleeps = [], []
                current = [NOW]

                def fetch():
                    calls.append(1)
                    reply = next(replies)
                    if isinstance(reply, Exception):
                        raise reply
                    return reply

                def sleep(seconds):
                    sleeps.append(seconds)
                    current[0] += seconds

                with self.assertRaises(budget.BudgetUnverified) as failure:
                    budget.verify(fetch=fetch, clock=lambda: current[0], sleep=sleep)
                self.assertEqual(failure.exception.reason, 'first_low_second_invalid')
                self.assertEqual(sleeps, [16])
                self.assertEqual(len(calls), 2)

    def test_reset_wait_failure_does_not_make_a_second_probe(self):
        calls = []

        def fetch():
            calls.append(1)
            return response(remaining=43, reset=NOW + 11)

        with self.assertRaises(budget.BudgetUnverified) as failure:
            budget.verify(fetch=fetch, clock=lambda: NOW,
                          sleep=lambda _: (_ for _ in ()).throw(OSError('private wait detail')))
        self.assertEqual(failure.exception.reason, 'reset_wait_failed')
        self.assertEqual(len(calls), 1)

    def test_malformed_and_regional_counters_fail_closed(self):
        invalid = (
            response(resource='search'), response(limit=5000),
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

    def test_fetch_is_exact_anonymous_guest_get_and_timeout_is_private(self):
        def run(args, **kwargs):
            self.assertEqual(args[0:2], ('/usr/bin/curl', '--disable'))
            self.assertEqual(args[-1], budget.URL)
            self.assertIn(('--noproxy', '*'), tuple(zip(args, args[1:])))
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

    def test_token_custody_and_stage_order_precede_both_plans(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        observer = (ROOT / 'scripts/smoke/m01-amd64/observer-diagnostic.py').read_text()
        fault = (ROOT / 'scripts/smoke/m06-amd64/run-fault.sh').read_text()
        self.assertIn('TOKEN_PATH.unlink()', observer)
        self.assertLess(source.index('run_step observer_adopt'),
                        source.index('run_step m06_metadata_budget'))
        self.assertLess(source.index('run_step m06_metadata_budget'),
                        source.index('source /root/m06-amd64/run-fault.sh'))
        self.assertLess(source.index('source /root/m06-amd64/run-fault.sh'),
                        source.index('run_step operator_plan'))
        self.assertIn('run_step m06_fault_plan', fault)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            token, span, pairs = root / 'token', root / 'span', root / 'pairs.json'
            span.write_text('disk\n')
            pairs.write_text(json.dumps({'patch': {
                'source_tag': 'v1.7.0', 'target_tag': 'v1.7.1'}}))
            token.write_text('private')
            with patch.object(budget, 'TOKEN', token), patch.object(budget, 'SPAN', span), \
                    patch.object(budget, 'PAIRS', pairs):
                with self.assertRaises(budget.BudgetUnverified):
                    budget.context_verified()
                token.unlink()
                budget.context_verified()

    def test_failure_emits_only_fixed_marker_without_a_network_probe(self):
        marker = StringIO()
        with patch.object(budget, 'context_verified', side_effect=ValueError('private token')), \
                patch.object(budget, 'verify', side_effect=AssertionError('network called')), \
                redirect_stderr(marker):
            self.assertEqual(budget.main(), 1)
        self.assertEqual(marker.getvalue(), 'M06_METADATA_BUDGET context_unverified\n')

    def test_probe_failures_export_only_allowlisted_reason(self):
        for reason in (*sorted(budget.PUBLIC_FAILURES), 'private headers', None):
            with self.subTest(reason=reason):
                marker = StringIO()
                with patch.object(budget, 'context_verified'), \
                        patch.object(budget, 'verify',
                                     side_effect=budget.BudgetUnverified(reason)), \
                        redirect_stderr(marker):
                    self.assertEqual(budget.main(), 1)
                public = reason if reason in budget.PUBLIC_FAILURES else 'budget_unverified'
                self.assertEqual(marker.getvalue(), f'M06_METADATA_BUDGET {public}\n')

    def test_source_filter_accepts_only_fixed_codes(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        line = next(line for line in source.splitlines()
                    if "grep -aE '^M06_METADATA_BUDGET" in line)
        pattern = re.search(r"grep -aE '([^']+)'", line).group(1)
        for reason in (*budget.PUBLIC_FAILURES, 'budget_unverified',
                       'context_unverified'):
            self.assertIsNotNone(re.fullmatch(pattern, f'M06_METADATA_BUDGET {reason}'))
        for private in ('x-ratelimit-remaining: 0',
                        'M06_METADATA_BUDGET first_probe_invalid private value',
                        'M06_METADATA_BUDGET first_low_second_invalid\r'):
            self.assertIsNone(re.fullmatch(pattern, private))


if __name__ == '__main__':
    unittest.main()
