"""M06 identity diagnostics reveal only fixed role and one-off categories."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    'm06_identity_diagnostic', Path(__file__).with_name('diagnose-service-identity.py'))
diagnostic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostic)

OPERATION = '11111111-1111-4111-8111-111111111111'
IMAGE = 'sha256:' + '9' * 64
ROLES = {'web': 'a' * 64, 'queue': 'b' * 64, 'backup-queue': 'c' * 64,
         'scheduler': 'd' * 64, 'reverb': 'e' * 64}
BACKUP = 'f' * 64
NAME = 'wayfindr-updater-backup-' + OPERATION


def record(identifier, role, *, oneoff=False, exit_code=0):
    return {'id': identifier,
            'name': '/' + (NAME if oneoff else 'wayfindr-self-hosting-' + role + '-1'),
            'image': IMAGE, 'running': not oneoff,
            'status': 'exited' if oneoff else 'running', 'exit_code': exit_code,
            'paused': False, 'restarting': False, 'dead': False,
            'oom_killed': False, 'error': '', 'project': 'wayfindr-self-hosting',
            'service': role, 'oneoff': 'True' if oneoff else 'False'}


class IdentityDiagnosticTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.proof = Path(temp.name)
        (self.proof / 'operator-fault').mkdir()
        (self.proof / 'operator-fault/operation-id.txt').write_text(OPERATION + '\n')
        (self.proof / 'source-image.json').write_text(json.dumps({'local_image_id': IMAGE}))
        (self.proof / 'source-roles-before.json').write_text(json.dumps({
            'source_local_image_id': IMAGE, 'roles': ROLES}))
        (self.proof / 'fault-refusal.json').write_text(json.dumps({
            'kind': 'disk_failure', 'operation': self.operation('custody_failed'),
            'source_role_ids': ROLES, 'source_serving_verified': True}))
        self.records = {identifier: record(identifier, role)
                        for role, identifier in ROLES.items()}
        self.records[BACKUP] = record(BACKUP, 'web', oneoff=True)
        self.ids = {role: [identifier] for role, identifier in ROLES.items()}
        self.ids['web'].append(BACKUP)
        self.calls = []

    @staticmethod
    def operation(error):
        return {'operation_id': OPERATION, 'phase': 'failed_safe',
                'checkpoint': 'previous_serving_verified',
                'error': error, 'mutation_started': False}

    def call(self, *args):
        self.calls.append(args)
        if 'compose' in args:
            return '\n'.join(self.ids[args[-1]])
        if 'inspect' in args:
            return json.dumps(self.records[args[-1]])
        self.fail('Unexpected command')

    def test_exact_stopped_fault_backup_is_classified_without_private_values(self):
        lines = diagnostic.diagnose('disk', self.proof, self.call)
        self.assertEqual(lines[0], 'M06_SERVICE_ROLE web regular_one_source_running '
                         'oneoff_one_expected_backup_exited_zero')
        self.assertTrue(all(line.endswith('regular_one_source_running oneoff_none')
                            for line in lines[1:]))
        text = '\n'.join(lines)
        for private in (OPERATION, IMAGE, NAME, BACKUP, *ROLES.values()):
            self.assertNotIn(private, text)
        self.assertTrue(all('rm' not in call for call in self.calls))

    def test_nonzero_backup_exit_and_unexpected_oneoff_stay_distinct(self):
        (self.proof / 'fault-refusal.json').write_text(json.dumps({
            'kind': 'backup_failure', 'operation': self.operation('backup_failed'),
            'source_role_ids': ROLES, 'source_serving_verified': True}))
        self.records[BACKUP]['exit_code'] = 1
        self.assertIn('oneoff_one_expected_backup_exited_nonzero',
                      diagnostic.diagnose('backup', self.proof, self.call)[0])
        self.records[BACKUP]['name'] = '/unrelated'
        self.assertIn('oneoff_one_other',
                      diagnostic.diagnose('backup', self.proof, self.call)[0])
        self.records[BACKUP]['name'] = '/' + NAME
        self.records[BACKUP]['running'] = True
        self.assertIn('oneoff_one_other',
                      diagnostic.diagnose('backup', self.proof, self.call)[0])

    def test_missing_regular_extra_oneoff_and_malformed_probe_are_bounded(self):
        self.ids['queue'] = []
        self.assertIn('regular_none oneoff_none',
                      diagnostic.diagnose('disk', self.proof, self.call)[1])
        self.ids['web'].append('0' * 64)
        self.records['0' * 64] = record('0' * 64, 'web', oneoff=True)
        self.assertIn('oneoff_multiple',
                      diagnostic.diagnose('disk', self.proof, self.call)[0])
        self.ids['web'] = ['not-an-identifier']
        self.assertEqual(diagnostic.diagnose('disk', self.proof, self.call)[0],
                         'M06_SERVICE_ROLE web regular_unavailable oneoff_unavailable')

    def test_bad_proof_reports_only_unavailable(self):
        (self.proof / 'fault-refusal.json').unlink()
        lines = diagnostic.diagnose('disk', self.proof, self.call)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(line.endswith('regular_unavailable oneoff_unavailable')
                            for line in lines))
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
