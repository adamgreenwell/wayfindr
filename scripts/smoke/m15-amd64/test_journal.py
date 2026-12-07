import copy
import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location('m15_journal', Path(__file__).with_name('journal.py'))
journal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(journal)


class OldJournalBindingTest(unittest.TestCase):
    def setUp(self):
        self.operation = {
            'operation_id': '171e11c4-14bc-407a-babe-f79b4ebd1e4d',
            'request_id': '2d8ab71a-8fce-47a1-bd66-1363e24da886',
            'plan_id': 'a' * 64,
            'phase': 'blocked',
            'checkpoint': 'plan_reported',
            'error': 'execution_not_available',
            'revision': 4,
            'mutation_started': False,
            'operator': {'start': None},
            'events': [{'revision': 4, 'code': 'plan_reported'}],
        }
        self.status = {'schema': 1, 'helper_version': '0.11.0',
                       'active_operation': None, 'operation': self.operation}
        self.history = {'schema': 1, 'has_more': False, 'operations': [self.operation]}

    def summarize(self, status=None, http=None, history=None, version='0.11.0'):
        return journal.summarize(status or self.status, http or self.operation,
                                 history or self.history, self.operation['operation_id'],
                                 self.operation['plan_id'], version)

    def test_real_blocked_plan_is_bound_to_history_and_authenticated_status(self):
        receipt = self.summarize()
        self.assertEqual(receipt['record_sha256'], journal.digest(self.operation))
        self.assertTrue(receipt['authenticated'])
        self.assertFalse(receipt['mutation_started'])

    def test_after_upgrade_rejects_changed_operation_even_if_status_shape_is_valid(self):
        altered = copy.deepcopy(self.history)
        altered['operations'][0]['events'][0]['code'] = 'other'
        with self.assertRaises(AssertionError):
            self.summarize(history=altered)

    def test_http_readback_must_match_old_plan(self):
        altered = copy.deepcopy(self.operation)
        altered['plan_id'] = 'b' * 64
        with self.assertRaises(AssertionError):
            self.summarize(http=altered)

    def test_http_readback_must_include_the_full_journal_record(self):
        altered = copy.deepcopy(self.operation)
        altered['events'][0]['code'] = 'other'
        with self.assertRaises(AssertionError):
            self.summarize(http=altered)

    def test_old_record_cannot_hide_a_started_mutation(self):
        altered = copy.deepcopy(self.status)
        altered['operation']['mutation_started'] = True
        with self.assertRaises(AssertionError):
            self.summarize(status=altered)

    def test_helper_version_is_a_live_input(self):
        with self.assertRaises(AssertionError):
            self.summarize(version='0.11.1')


if __name__ == '__main__':
    unittest.main()
