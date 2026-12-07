#!/usr/bin/env python3
"""Keep the M06 clean operation inside the published operator request quota."""

import importlib.util
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).with_name('pace-clean-plan.py')
SPEC = importlib.util.spec_from_file_location('m06_pace_clean_plan', MODULE)
pace_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pace_module)


class CleanPlanPacingTest(unittest.TestCase):
    def test_waits_until_fault_start_is_over_one_minute_old(self):
        start = 100_000_000_000
        current = [start + 25_000_000_000]
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            current[0] += round(seconds * 1_000_000_000)

        pace_module.pace(start, clock=lambda: current[0], sleep=sleep)
        self.assertEqual(sleeps, [36.0])
        self.assertEqual(current[0], start + pace_module.WINDOW_NS)

    def test_skips_elapsed_window_and_rejects_future_start(self):
        start = 100_000_000_000
        pace_module.pace(start, clock=lambda: start + 62_000_000_000,
                         sleep=lambda _: self.fail('unnecessary sleep'))
        with self.assertRaises(ValueError):
            pace_module.pace(start + 1, clock=lambda: start,
                             sleep=lambda _: self.fail('invalid sleep'))

    def test_clean_plan_and_start_use_four_shared_user_requests(self):
        routes = (ROOT / 'apps/server/routes/web.php').read_text()
        client = (ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py').read_text()
        fault = (ROOT / 'scripts/smoke/m06-amd64/run-fault.sh').read_text()
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()

        def limit(name):
            pattern = (r"Route::post\([^\n]+->middleware\('throttle:(\d+),(\d+)'\)"
                       + r"->name\('" + name + r"'\);")
            match = re.search(pattern, routes)
            self.assertIsNotNone(match, name)
            self.assertEqual(match.group(2), '1')
            return int(match.group(1))

        self.assertEqual((limit('reauthenticate'), limit('plan'), limit('start')),
                         (5, 10, 10))
        for name in ('capabilities', 'index', 'status', 'review'):
            route = next(line for line in routes.splitlines()
                         if "->name('" + name + "');" in line and 'OperatorUpdateController' in line)
            self.assertNotIn('throttle:', route)
        self.assertIn("Route::post('/login', [SessionController::class, 'store'])->name('login.store');",
                      routes)
        ticket_route = routes.split("Route::post('/dashboard/conversations/{supportCode}/tickets'", 1)[1].split(
            "->name('dashboard.conversations.tickets.store');", 1)[0]
        self.assertNotIn('throttle:', ticket_route)

        plan = client.split('elif args.action in {"plan", "metadata"}:', 1)[1].split(
            'elif args.action == "start":', 1)[0]
        start = client.split('elif args.action == "start":', 1)[1].split('\nelse:', 1)[0]
        self.assertEqual(plan.count('reauthenticate(token)'), 1)
        self.assertEqual(start.count('reauthenticate(token)'), 1)
        self.assertEqual(plan.count('call("/operator/updates/plan"'), 1)
        self.assertEqual(start.count('operation_id + "/start"'), 1)
        self.assertLess(fault.index('run_step m06_fault_start'),
                        fault.index('run_step m06_clean_plan_pacing'))
        self.assertLess(source.index('source /root/m06-amd64/run-fault.sh'),
                        source.index('run_step operator_plan'))
        self.assertLess(source.index('run_step operator_plan'),
                        source.index('run_step operator_start'))

        # Laravel's numeric throttles use one authenticated-user key. Plan and
        # Start each send a reauthentication POST plus one mutation POST.
        pair = [limit('reauthenticate'), limit('plan'),
                limit('reauthenticate'), limit('start')]

        def accepted(limits):
            count = 0
            for maximum in limits:
                if count >= maximum:
                    return False
                count += 1
            return True

        self.assertFalse(accepted(pair + pair))
        self.assertTrue(accepted(pair))
        self.assertLessEqual(len(pair), min(pair))


if __name__ == '__main__':
    unittest.main()
