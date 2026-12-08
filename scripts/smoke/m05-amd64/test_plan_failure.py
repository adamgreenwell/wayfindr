"""The containerd pull Plan observation is bounded by the original M05 source."""

import ast
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[3]
SHARED = ROOT / 'scripts/smoke/m13-amd64/plan_failure.py'
SPEC = importlib.util.spec_from_file_location('plan_failure_custody', SHARED)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)
SPEC = importlib.util.spec_from_file_location('m05_plan_failure', Path(__file__).with_name('plan_failure.py'))
probe = importlib.util.module_from_spec(SPEC)
with patch.dict(sys.modules, {'plan_failure_custody': guard}):
    SPEC.loader.exec_module(probe)

OPERATOR = ROOT / 'scripts/smoke/m01-amd64/m01-patch-operator.py'
GENERATION = '12345678-1234-1234-1234-123456789abc'
OPERATION = {
    **guard.FAILED_STATE, 'operation_id': '12345678-1234-1234-1234-123456789abd',
    'executor_generation': GENERATION, 'executor_version': '0.11.0',
    'release_tag': 'v1.7.1', 'operator': {'start': None},
}
RAW = b'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}'
PRIVATE = 'private-path-or-credential'


class M05PlanFailureTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(scratch)
        self.proof = self.root / 'proof'
        self.proof.mkdir()
        self.proc = self.root / 'proc'
        self.proc.mkdir()
        self.proxy = self.root / 'docker-proxy.conf'
        self.store = self.root / 'store'
        self.store.write_text('containerd\n')
        self.hosts = b'127.0.0.1 localhost\n'
        self.environment = b''
        self.role_ids = {role: f'{index:064x}' for index, role in enumerate(guard.APP_ROLES, 1)}
        self.roles = {role: (cid, probe.SOURCE_INDEX, 'started', 0) for role, cid in self.role_ids.items()}
        self.inspect = []
        for pid, (role, cid) in enumerate(self.role_ids.items(), 100):
            proc = self.proc / str(pid)
            proc.mkdir()
            (proc / 'comm').write_text(probe.PROCESSES[role])
            self.inspect.append({'Id': cid, 'Image': probe.SOURCE_INDEX,
                                 'State': {'Running': True, 'Pid': pid}})
        (self.proof / 'm05-web-hosts-private').write_bytes(self.hosts)
        (self.proof / 'source-image.json').write_text(json.dumps({
            'store': 'containerd', 'platform': 'linux/amd64', 'revision': probe.SOURCE_COMMIT,
            'index_digest': probe.SOURCE_INDEX, 'local_image_id': probe.SOURCE_INDEX,
        }))
        (self.proof / 'source-roles-before.json').write_text(json.dumps({
            'stage': 'before', 'source_local_image_id': probe.SOURCE_INDEX, 'roles': self.role_ids,
        }))
        (self.proof / 'metadata-refusal.json').write_text(json.dumps({
            'kind': 'metadata_failure', 'helper_version': '0.11.0', 'generation': GENERATION,
            'source_role_ids': self.role_ids, 'source_serving_verified': True,
            'operation': {**guard.FAILED_STATE, 'requested_tag': probe.TARGET,
                          'operation_id': '12345678-1234-1234-1234-123456789abe'},
        }))
        self.enterContext(patch.multiple(probe, PROOF=self.proof, PROXY=self.proxy, PROC=self.proc))
        self.enterContext(patch.object(guard, 'STORE', self.store))
        self.geteuid = self.enterContext(patch('os.geteuid', return_value=0))
        self.guard_custody = self.enterContext(patch.object(guard, 'custody', return_value=(
            GENERATION, 7, OPERATION, self.roles, ('config hashes',),
        )))
        self.enterContext(patch.object(guard, 'read_output', side_effect=self.read_output))
        self.command = self.enterContext(patch.object(guard, 'command', return_value=(1, RAW)))

    def read_output(self, args):
        if args == (*guard.DOCKER, 'inspect', *self.role_ids.values()):
            return json.dumps(self.inspect).encode()
        if args == (*guard.DOCKER, 'exec', self.role_ids['web'], 'cat', '/etc/hosts'):
            return self.hosts
        if args == ('systemctl', 'show', 'docker.service', '--property=Environment', '--value'):
            return self.environment
        self.fail(f'Unexpected read-only command: {args}')

    def test_exact_failure_observes_published_cli_once(self):
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                         '1/1/failed/metadata_rate_limited')
        self.command.assert_called_once_with(
            (*guard.COMPOSE, 'exec', '-T', 'web', 'php', 'artisan', 'wayfindr:update-plan',
             '--ref=v1.7.1', '--json'), 90)
        self.assertEqual(self.guard_custody.call_count, 2)
        self.guard_custody.assert_called_with(OPERATION, probe.SOURCE_INDEX,
                                             expected_helper_version='0.11.0')

    def test_other_lanes_and_operation_shapes_do_not_observe(self):
        for operation, target, index in (
            ({**OPERATION, 'phase': 'failed_safe'}, probe.TARGET, probe.SOURCE_INDEX),
            ({**OPERATION, 'plan_id': '1'*64}, probe.TARGET, probe.SOURCE_INDEX),
            ({**OPERATION, 'operator': {'start': {}}}, probe.TARGET, probe.SOURCE_INDEX),
            ({**OPERATION, 'mutation_started': True}, probe.TARGET, probe.SOURCE_INDEX),
            ({**OPERATION, 'executor_version': '0.11.1'}, probe.TARGET, probe.SOURCE_INDEX),
            (OPERATION, 'v1.7.2', probe.SOURCE_INDEX),
            (OPERATION, probe.TARGET, 'sha256:'+'1'*64),
        ):
            with self.subTest(operation=operation, target=target, index=index):
                self.assertIsNone(probe.diagnose(operation, target, index))
        self.store.write_text('classic\n')
        self.assertIsNone(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX))
        self.store.write_text('containerd\n')
        self.geteuid.return_value = 1000
        self.assertIsNone(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX))
        self.guard_custody.assert_not_called()
        self.command.assert_not_called()

    def test_drifted_roles_hosts_or_proxy_blocks_the_cli(self):
        skipped = 'skipped/unknown/unknown/custody_unverified'
        correct_state = self.guard_custody.return_value
        changed = dict(self.roles, web=('a'*64, probe.SOURCE_INDEX, 'started', 0))
        self.guard_custody.return_value = (*correct_state[:3], changed, correct_state[4])
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX), skipped)
        self.guard_custody.return_value = correct_state

        self.inspect[0]['State']['Running'] = False
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX), skipped)
        self.inspect[0]['State']['Running'] = True

        self.hosts += b'127.0.0.1 api.github.com\n'
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX), skipped)
        self.hosts = (self.proof / 'm05-web-hosts-private').read_bytes()

        self.proxy.symlink_to(self.root / 'missing')
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX), skipped)
        self.proxy.unlink()
        self.environment = b'HTTPS_PROXY=http://127.0.0.1:9'
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX), skipped)
        self.command.assert_not_called()

    def test_post_probe_custody_change_suppresses_the_result(self):
        def observe(*args):
            self.hosts += b'127.0.0.1 api.github.com\n'
            return 1, RAW

        self.command.side_effect = observe
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                         'unverified/unknown/unknown/custody_changed')
        self.command.assert_called_once()

    def test_rejects_a_different_generation_from_the_metadata_refusal(self):
        receipt = self.proof / 'metadata-refusal.json'
        metadata = json.loads(receipt.read_text())
        metadata['generation'] = '12345678-1234-1234-1234-123456789aff'
        receipt.write_text(json.dumps(metadata))
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                         'skipped/unknown/unknown/custody_unverified')
        self.command.assert_not_called()

    def test_post_probe_journal_change_suppresses_the_result(self):
        original = self.guard_custody.return_value
        self.guard_custody.side_effect = [original, (original[0], 8, *original[2:])]
        self.assertEqual(probe.diagnose(OPERATION, probe.TARGET, probe.SOURCE_INDEX),
                         'unverified/unknown/unknown/custody_changed')
        self.command.assert_called_once()

    def test_only_an_anchored_fixed_marker_leaves_the_private_log(self):
        log = self.root / 'private.log'
        valid = 'M05_PULL_PLAN_PROBE 1/1/failed/metadata_rate_limited'
        log.write_text(f'{PRIVATE}\n{valid}\n{valid} {PRIVATE}\nM05_PULL_PLAN_PROBE 1/1/failed/{PRIVATE}\n')
        self.assertEqual(probe.filter_log(log), valid)
        log.write_text(f'{valid}\n' + 'x'*8192)
        self.assertIsNone(probe.filter_log(log))

    def test_shared_operator_keeps_the_failed_result_after_the_exact_diagnostic(self):
        tree = ast.parse(OPERATOR.read_text())
        failure = next(node for node in ast.walk(tree) if isinstance(node, ast.If) and node.body
                       and isinstance(node.body[0], ast.Expr)
                       and ast.unparse(node.body[0]) == 'emit_plan_state(operation)'
                       and any(isinstance(item, ast.Raise) for item in node.body))
        failure_script = compile(ast.Module(body=[failure], type_ignores=[]), str(OPERATOR), 'exec')
        diagnostic = Mock(return_value='1/1/failed/metadata_rate_limited')
        for store, work, action, count in (
            ('containerd', 'operator-pull', 'plan', 1),
            ('classic', 'operator-pull', 'plan', 0),
            ('containerd', 'operator', 'plan', 0),
            ('containerd', 'operator-metadata', 'metadata', 0),
        ):
            diagnostic.reset_mock()
            out = Mock()
            with self.subTest(store=store, work=work, action=action):
                with self.assertRaisesRegex(RuntimeError, 'Plan settled in an unexpected state'):
                    exec(failure_script, {
                        'span': 'failures', 'args': SimpleNamespace(action=action),
                        'operation': OPERATION, 'work': Path('/var/tmp/wayfindr-m01-proof') / work,
                        'Path': lambda path: SimpleNamespace(read_text=lambda: store) if path.endswith('/store') else Path(path),
                        'pair': {'target_tag': probe.TARGET, 'source_index': probe.SOURCE_INDEX},
                        'emit_plan_state': Mock(), 'print': out,
                        'diagnose_m05_pull_plan_failure': diagnostic,
                    })
                self.assertEqual(diagnostic.call_count, count)
                self.assertEqual(out.call_count, count)


if __name__ == '__main__':
    unittest.main()
