"""Bounded M05 classic source readiness before the one published Start."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location('m05_source_readiness',
                                              Path(__file__).with_name('source-readiness.py'))
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)
PAIRS = ROOT / 'scripts/smoke/m01-amd64/release-pairs.json'
PAIR = json.loads(PAIRS.read_text())
IMAGE = PAIR['minor']['target_amd64_config']
IDS = {role: f'{index:064x}' for index, role in enumerate(gate.ROLES, 1)}
TARGET = 'ghcr.io/adamgreenwell/wayfindr:1.7.1@' + PAIR['patch']['target_index']


class SourceReadinessTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(scratch)
        self.proof = self.root / 'proof'
        self.proof.mkdir()
        self.store = self.root / 'store'
        self.store.write_text('classic\n')
        (self.proof / 'source-image.json').write_text(json.dumps({
            'store': 'classic overlay2', 'platform': 'linux/amd64',
            'revision': PAIR['patch']['source_commit'],
            'index_digest': PAIR['patch']['source_index'],
            'config_digest': IMAGE, 'local_image_id': IMAGE,
        }))
        for stage, name in (('before', 'source-roles-before.json'),
                            ('after_proxy', 'source-roles-after_proxy.json')):
            (self.proof / name).write_text(json.dumps({
                'stage': stage, 'source_local_image_id': IMAGE, 'roles': IDS,
            }))
        (self.proof / 'pull-denial.json').write_text(json.dumps({
            'schema': 1, 'scope': 'docker_daemon_https_proxy_127_0_0_1_9',
            'target_uncached': True, 'direct_pull_denied': True,
            'direct_pull_exit': 1,
        }))
        self.records = {
            role: {'id': cid, 'project': 'wayfindr-self-hosting', 'service': role,
                   'oneoff': 'False', 'image': IMAGE, 'restarts': 0,
                   'state': {'Running': True, 'Paused': False, 'Restarting': False,
                             'Dead': False, 'OOMKilled': False, 'Error': ''}}
            for role, cid in IDS.items()
        }
        self.engine = Mock()
        self.engine.service_ids.return_value = dict(IDS)
        self.engine.inspect.side_effect = lambda cid: next(
            self.records[role] for role, role_id in IDS.items() if role_id == cid)
        self.engine.dependencies.return_value = {'a' * 64, 'b' * 64}
        self.engine.web_status.return_value = 200

    def source(self):
        return gate.source_custody(self.proof, PAIRS, self.store)

    def test_exact_source_and_direct_denial_bind_the_gate(self):
        self.assertEqual(self.source(), (IDS, IMAGE, TARGET))
        denial = self.proof / 'pull-denial.json'
        value = json.loads(denial.read_text())
        value['target_uncached'] = False
        denial.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.source()
        value['target_uncached'] = True
        value['direct_pull_exit'] = 0
        denial.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.source()

    def test_source_role_or_image_drift_refuses_before_start(self):
        path = self.proof / 'source-roles-after_proxy.json'
        value = json.loads(path.read_text())
        value['roles']['web'] = 'f' * 64
        path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.source()
        self.records['web']['image'] = 'sha256:' + 'f' * 64
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'source_changed')
        self.engine.dependencies.assert_not_called()

    def test_proxy_and_uncached_target_are_rechecked_without_a_pull(self):
        proxy = self.root / 'proxy.conf'
        proxy.write_bytes(gate.PROXY_CONTENT)
        calls = []

        def command(args):
            calls.append(args)
            if args[0] == 'systemctl':
                return 0, b'HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9'
            return 1, b'Error response from daemon: No such image: target'

        self.assertTrue(gate.fault_custody(TARGET, proxy, command))
        self.assertEqual(calls[1], (*gate.DOCKER, 'image', 'inspect', TARGET))
        self.assertFalse(any('pull' in call for args in calls for call in args))
        proxy.unlink()
        proxy.symlink_to(self.root / 'missing')
        self.assertFalse(gate.fault_custody(TARGET, proxy, command))
        self.assertEqual(len(calls), 2)

    def test_all_released_readers_and_original_binding_are_required(self):
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'ready')
        self.assertEqual(self.engine.service_ids.call_count, 1)
        self.assertEqual(self.engine.inspect.call_count, 5)
        self.engine.dependencies.assert_called_once()
        self.engine.writers.assert_called_once_with(set(IDS.values()) | {'a' * 64, 'b' * 64})
        self.engine.web_status.assert_called_once_with(IDS['web'])
        self.engine.service_ids.return_value = {**IDS, 'web': 'f' * 64}
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'source_changed')

    def test_each_missing_readiness_predicate_has_a_fixed_reason(self):
        self.records['queue']['state']['Running'] = False
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'roles_unready')
        self.records['queue']['state']['Running'] = True
        self.engine.dependencies.side_effect = RuntimeError('private dependency detail')
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'dependencies_unready')
        self.engine.dependencies.side_effect = None
        self.engine.writers.side_effect = RuntimeError('private writer detail')
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'writers_unready')
        self.engine.writers.side_effect = None
        self.engine.web_status.return_value = 503
        self.assertEqual(gate.observe(self.engine, IDS, IMAGE), 'web_unready')

    def test_retry_is_bounded_and_only_prints_the_final_fixed_phase(self):
        results = iter(('dependencies_unready', 'web_unready', 'ready'))
        calls = []

        def run(args, **kwargs):
            calls.append((args, kwargs))
            code = next(results)
            kwargs['stdout'].write(f'M05_SOURCE_READINESS {code}\n'.encode())
            return subprocess.CompletedProcess(args, 0 if code == 'ready' else 1)

        paused = []
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertTrue(gate.wait_for_ready(run=run, pause=paused.append))
        self.assertEqual(output.getvalue(), 'M05_SOURCE_READINESS ready\n')
        self.assertEqual(paused, [gate.DELAY_SECONDS] * 2)
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(options['timeout'] == gate.ATTEMPT_TIMEOUT for _, options in calls))

    def test_timeout_and_unexpected_output_never_authorize_start(self):
        calls = []

        def timeout(args, **kwargs):
            calls.append(args)
            raise subprocess.TimeoutExpired(args, kwargs['timeout'])

        output = io.StringIO()
        with redirect_stdout(output):
            self.assertFalse(gate.wait_for_ready(run=timeout, pause=lambda _: None))
        self.assertEqual(len(calls), 1)
        self.assertEqual(output.getvalue(), 'M05_SOURCE_READINESS observation_timeout\n')
        def private(args, **kwargs):
            kwargs['stdout'].write(b'M05_SOURCE_READINESS ready\nprivate output\n')
            return subprocess.CompletedProcess(args, 0)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertFalse(gate.wait_for_ready(run=private))
        self.assertEqual(output.getvalue(), 'M05_SOURCE_READINESS observation_unavailable\n')

    def test_harness_orders_one_start_after_the_readiness_gate(self):
        flow = (ROOT / 'scripts/smoke/m05-amd64/run-faults.sh').read_text()
        self.assertLess(flow.index('run_step m05_direct_pull_denial'),
                        flow.index('run_step m05_source_readiness_before_start'))
        self.assertLess(flow.index('run_step m05_source_readiness_before_start'),
                        flow.index('run_step m05_pull_start'))
        self.assertEqual(flow.count('run_step m05_pull_start'), 1)
        self.assertIn('[[ $m05_store == classic || $m05_store == containerd ]]', flow)
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('^M05_SOURCE_READINESS (source_unverified|source_changed|fault_unverified|', runner)


if __name__ == '__main__':
    unittest.main()
