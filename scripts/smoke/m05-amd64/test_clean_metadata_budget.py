"""Exercise the M05 budget adapter with the guest-projected modules."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from pull_evidence import terminal_receipt


HERE = Path(__file__).resolve().parent
SMOKE = HERE.parent
NOW = 1_800_000_000
OPERATION = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
EXECUTOR = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
POST_CLEAR = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc'
INSTALLATION = 'dddddddd-dddd-4ddd-8ddd-dddddddddddd'
REQUEST = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


budget = load('metadata_budget_core', SMOKE / 'm07-amd64/metadata-budget.py')
guard = load('plan_failure_custody', SMOKE / 'm13-amd64/plan_failure.py')
with patch.dict(sys.modules, {'metadata_budget_core': budget, 'plan_failure_custody': guard}):
    gate = load('m05_clean_metadata_budget', HERE / 'clean-metadata-budget.py')


def headers(remaining=44, reset=NOW + 60):
    return (f'HTTP/2 200\r\nx-ratelimit-resource: core\r\nx-ratelimit-limit: 60\r\n'
            f'x-ratelimit-used: {60 - remaining}\r\nx-ratelimit-remaining: {remaining}\r\n'
            f'x-ratelimit-reset: {reset}\r\n\r\n').encode('ascii')


class CleanMetadataBudgetTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        installation = root / 'installation'
        installation.mkdir()
        (installation / '.updater-enrolled').write_text(INSTALLATION + '\n')
        store, span = root / 'store', root / 'span'
        store.write_text('containerd\n')
        span.write_text('failures\n')
        self.token, self.proxy = root / 'github-api-token', root / 'proxy.conf'
        self.proof = root / 'proof'
        self.proof.mkdir()
        self.enterContext(patch.multiple(gate, PROOF=self.proof, PROXY=self.proxy))
        self.enterContext(patch.multiple(budget, SPAN=span, TOKEN=self.token,
                                         PAIRS=SMOKE / 'm01-amd64/release-pairs.json'))
        self.enterContext(patch.multiple(guard, INSTALL=installation, STORE=store))
        pair = json.loads(budget.PAIRS.read_bytes())['patch']
        index = pair['source_index']
        self.roles = {role: str(i) * 64 for i, role in enumerate(guard.APP_ROLES, 1)}
        self.write('source-image.json', {'platform': 'linux/amd64', 'store': 'containerd',
                                         'revision': pair['source_commit'], 'index_digest': index,
                                         'local_image_id': index})
        for stage in ('before', 'after'):
            self.write(f'source-roles-{stage}.json', {'roles': self.roles})
        operation = {'operation_id': OPERATION, 'request_id': REQUEST, 'requested_tag': 'v1.7.1',
                     'plan_id': 'f' * 64, 'phase': 'failed_safe', 'checkpoint': 'previous_serving_verified',
                     'error': 'artifact_verification_failed', 'mutation_started': False, 'revision': 12,
                     'source': {'version': '1.7.0', 'commit': pair['source_commit']},
                     'target': {'tag': 'v1.7.1', 'version': '1.7.1', 'commit': pair['target_commit'],
                                'image_digest': pair['target_index']}}
        self.terminal = terminal_receipt(operation, '0.11.0', EXECUTOR)
        self.write('pull-after-start-uncached.json', self.terminal)
        self.pull = {'schema': 1, 'kind': 'pull_failure', 'operation': operation,
                     'helper_version': '0.11.0', 'generation': EXECUTOR, 'generation_after_proxy_clear': POST_CLEAR,
                     'source_serving_verified': True, 'target_uncached_after_start': True, 'start_replayed': False,
                     'protective_archive_created': False, 'source_role_ids': self.roles}
        self.write('pull-refusal.json', self.pull)
        self.status = {'active_operation': None, 'helper_version': '0.11.0', 'generation': POST_CLEAR,
                       'installation_id': INSTALLATION, 'revision': 14,
                       'operation': {**operation, 'executor_generation': EXECUTOR, 'release_tag': 'v1.7.1'}}
        self.containers = [{'Id': cid, 'Image': index, 'RestartCount': 0,
                            'State': {'Running': True, 'StartedAt': '2026-12-07T18:19:00Z'},
                            'Config': {'Labels': {'com.docker.compose.service': role,
                                                  'com.docker.compose.project': 'wayfindr-self-hosting',
                                                  'com.docker.compose.oneoff': 'False'}}}
                           for role, cid in self.roles.items()]
        self.web_hostname = self.roles['web'][:12]
        self.web_container = next(record for record in self.containers if record['Id'] == self.roles['web'])
        self.web_container['Config'].update(Hostname=self.web_hostname, Domainname='')
        self.web_network = {'IPAddress': '172.18.0.2', 'NetworkID': 'd' * 64}
        self.web_container['NetworkSettings'] = {'Networks': {'wayfindr-self-hosting_default': self.web_network}}
        self.hosts = b'127.0.0.1\tlocalhost\n172.18.0.2\t' + self.web_hostname.encode('ascii') + b'\n'
        self.environment = b''
        (self.proof / 'm05-web-hosts-private').write_bytes(self.hosts)
        (self.proof / 'm05-web-hosts-restored-private').write_bytes(self.hosts)
        self.enterContext(patch.object(guard, 'read_output', side_effect=self.read_output))

    def write(self, filename, value):
        (self.proof / filename).write_text(json.dumps(value))

    def read_output(self, args):
        responses = {
            (guard.UPDATER, 'status', '--operation', OPERATION, '--json'): json.dumps(self.status).encode(),
            (*guard.DOCKER, 'inspect', *self.roles.values()): json.dumps(self.containers).encode(),
            (*guard.DOCKER, 'exec', self.roles['web'], 'cat', '/etc/hosts'): self.hosts,
            ('systemctl', 'show', 'docker.service', '--property=Environment', '--value'): self.environment,
        }
        return responses[args]

    def test_exact_clean_context_and_single_pinned_web_request(self):
        real_verify = budget.verify
        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW)), \
                patch.object(budget, 'fetch_headers', return_value=headers()) as fetch, \
                redirect_stdout(StringIO()) as output:
            self.assertEqual(gate.main(), 0)
        fetch.assert_called_once_with(command=(
            *guard.DOCKER, 'exec', '-w', '/app/apps/server', self.roles['web'], *budget.WEB_CURL,
            'https://api.github.com/repos/adamgreenwell/wayfindr/releases/tags/v1.7.1'))
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_BUDGET budget_verified\n')

    def test_accepts_only_current_docker_address_after_restart(self):
        self.hosts = self.hosts.replace(b'172.18.0.2', b'172.18.0.3')
        self.web_network['IPAddress'] = '172.18.0.3'
        real_verify = budget.verify
        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW)), \
                patch.object(gate, 'fetch_headers', return_value=headers()) as fetch, \
                redirect_stdout(StringIO()) as output:
            self.assertEqual(gate.main(), 0)
        fetch.assert_called_once_with(self.roles['web'])
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_BUDGET budget_verified\n')

    def test_rejects_unknown_address_static_changes_and_metadata_override(self):
        def rejects():
            with patch.object(gate, 'fetch_headers') as fetch, redirect_stderr(StringIO()) as output:
                self.assertEqual(gate.main(), 1)
            fetch.assert_not_called()
            self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT initial web_hosts\n'
                             'M05_CLEAN_METADATA_BUDGET context_unverified\n')

        original = self.hosts
        samples = (
            original.replace(b'172.18.0.2', b'172.18.0.9'),
            original.replace(b'localhost', b'otherhost'),
            original.replace(self.web_hostname.encode('ascii'), b'other-hostname'),
            original + b'127.0.0.1 other-host API.GITHUB.COM. # override\n',
            original + b'172.18.0.2\t' + self.web_hostname.encode('ascii') + b'\n',
            original.replace(b'\t', b' '),
        )
        for live in samples:
            with self.subTest(live=live):
                self.hosts = live
                rejects()

        self.hosts = original.replace(b'172.18.0.2', b'172.18.0.3')
        self.web_network['IPAddress'] = '172.18.0.3'
        with patch.dict(self.web_container['NetworkSettings']['Networks'], {'extra_network': self.web_network}):
            rejects()
        with patch.dict(self.web_container['Config'], {'Hostname': 'unexpected-hostname'}):
            rejects()

    def test_rejects_byte_exact_hosts_with_a_stale_web_address(self):
        self.web_network['IPAddress'] = '172.18.0.3'
        with patch.object(gate, 'fetch_headers') as fetch, redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_not_called()
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT initial web_hosts\n'
                         'M05_CLEAN_METADATA_BUDGET context_unverified\n')

    def test_requires_exact_byte_restoration_at_fault_clearance(self):
        (self.proof / 'm05-web-hosts-restored-private').write_bytes(self.hosts + b'\n')
        with patch.object(gate, 'fetch_headers') as fetch, redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_not_called()
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT initial web_hosts\n'
                         'M05_CLEAN_METADATA_BUDGET context_unverified\n')

    def test_valid_docker_address_change_during_probe_fails_continuity(self):
        real_verify = budget.verify

        def response(_web):
            self.hosts = self.hosts.replace(b'172.18.0.2', b'172.18.0.3')
            self.web_network['IPAddress'] = '172.18.0.3'
            return headers()

        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW)), \
                patch.object(gate, 'fetch_headers', side_effect=response) as fetch, \
                redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_called_once_with(self.roles['web'])
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT after_probe context_changed\n'
                         'M05_CLEAN_METADATA_BUDGET context_unverified\n')

    def test_network_change_during_probe_fails_even_with_identical_hosts(self):
        real_verify = budget.verify

        def response(_web):
            self.web_network['NetworkID'] = 'e' * 64
            return headers()

        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW)), \
                patch.object(gate, 'fetch_headers', side_effect=response) as fetch, \
                redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_called_once_with(self.roles['web'])
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT after_probe context_changed\n'
                         'M05_CLEAN_METADATA_BUDGET context_unverified\n')

    def test_bad_context_prevents_any_network_probe(self):
        def rejects(stage):
            with patch.object(gate, 'fetch_headers') as fetch, redirect_stderr(StringIO()) as output:
                self.assertEqual(gate.main(), 1)
            fetch.assert_not_called()
            self.assertEqual(output.getvalue(), f'M05_CLEAN_METADATA_CONTEXT initial {stage}\n'
                             'M05_CLEAN_METADATA_BUDGET context_unverified\n')

        self.status['active_operation'] = OPERATION
        rejects('pull_custody')
        self.status['active_operation'] = None
        self.status['generation'] = EXECUTOR
        rejects('pull_custody')
        self.status['generation'] = POST_CLEAR
        revision = self.status.pop('revision')
        rejects('helper_status')
        self.status['revision'] = revision
        terminal_operation = self.terminal.pop('operation')
        self.write('pull-after-start-uncached.json', self.terminal)
        rejects('pull_receipts')
        self.terminal['operation'] = terminal_operation
        self.terminal['operation']['revision'] += 1
        self.write('pull-after-start-uncached.json', self.terminal)
        rejects('pull_custody')
        self.terminal['operation']['revision'] -= 1
        self.write('pull-after-start-uncached.json', self.terminal)
        labels = self.containers[0]['Config']['Labels']
        with patch.dict(labels, {'com.docker.compose.project': 'fixture-private-project'}):
            rejects('running_roles')
        self.hosts += b'127.0.0.1 api.github.com\n'
        rejects('web_hosts')
        self.hosts = (self.proof / 'm05-web-hosts-private').read_bytes()
        self.environment = b'HTTPS_PROXY=http://127.0.0.1:9'
        rejects('daemon_proxy')
        self.environment = b''
        self.token.symlink_to(self.proof / 'missing')
        rejects('lane')
        self.token.unlink()
        clean_operation = self.proof / 'operator/operation-id.txt'
        clean_operation.parent.mkdir()
        clean_operation.symlink_to(self.proof / 'missing')
        rejects('lane')
        clean_operation.unlink()
        clean_operation.write_text(OPERATION)
        rejects('lane')

    def test_reset_wait_cannot_consume_another_probe_after_custody_changes(self):
        real_verify = budget.verify

        def sleep(_seconds):
            self.status['generation'] = EXECUTOR

        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW,
                                                                                 sleep=sleep)), \
                patch.object(gate, 'fetch_headers', return_value=headers(43)) as fetch, \
                redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_called_once_with(self.roles['web'])
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT before_probe pull_custody\n'
                         'M05_CLEAN_METADATA_BUDGET first_low_second_invalid\n')

    def test_final_recheck_reports_custody_failure_without_another_request(self):
        real_verify = budget.verify

        def response(_web):
            self.hosts += b'127.0.0.1 api.github.com\n'
            return headers()

        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW)), \
                patch.object(gate, 'fetch_headers', side_effect=response) as fetch, \
                redirect_stderr(StringIO()) as output:
            self.assertEqual(gate.main(), 1)
        fetch.assert_called_once_with(self.roles['web'])
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_CONTEXT after_probe web_hosts\n'
                         'M05_CLEAN_METADATA_BUDGET context_unverified\n')

    def test_public_context_filter_keeps_only_fixed_phase_and_stage(self):
        source = (SMOKE / 'm01-amd64/run-source.sh').read_text()
        pattern = re.search(r"grep -aE '(\^M05_CLEAN_METADATA_CONTEXT [^']+\$)'", source).group(1)
        allowed = 'M05_CLEAN_METADATA_CONTEXT before_probe web_hosts\n'
        lines = (allowed +
                 'M05_CLEAN_METADATA_CONTEXT unexpected web_hosts\n'
                 'M05_CLEAN_METADATA_CONTEXT initial unknown_stage\n'
                 'M05_CLEAN_METADATA_CONTEXT initial web_hosts fixture-private-hosts\n')
        result = subprocess.run(['grep', '-aE', pattern], input=lines, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout, allowed)

    def test_low_budget_can_wait_and_recheck_the_same_web_once(self):
        real_verify = budget.verify
        wait = Mock()
        with patch.object(budget, 'verify', side_effect=lambda fetch: real_verify(fetch=fetch, clock=lambda: NOW,
                                                                                 sleep=wait)), \
                patch.object(gate, 'fetch_headers', side_effect=[headers(43), headers(44)]) as fetch, \
                redirect_stdout(StringIO()) as output:
            self.assertEqual(gate.main(), 0)
        wait.assert_called_once_with(65)
        self.assertEqual([call.args for call in fetch.call_args_list], [(self.roles['web'],)] * 2)
        self.assertEqual(output.getvalue(), 'M05_CLEAN_METADATA_BUDGET budget_verified\n')

    def test_real_guest_import_and_clean_plan_order(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = {'clean-metadata-budget.py': HERE / 'clean-metadata-budget.py',
                     'pull_evidence.py': HERE / 'pull_evidence.py',
                     'metadata_budget_core.py': SMOKE / 'm07-amd64/metadata-budget.py',
                     'plan_failure_custody.py': SMOKE / 'm13-amd64/plan_failure.py'}
            for name, source in paths.items():
                shutil.copyfile(source, root / name)
            result = subprocess.run([sys.executable, '-B', '-I', '-c',
                                     'import runpy,sys; sys.path.insert(0,sys.argv[1]); '
                                     'runpy.run_path(sys.argv[1]+"/clean-metadata-budget.py")', str(root)],
                                    cwd=root, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
        harness = (SMOKE / 'm01-amd64/run-two-vms.sh').read_text()
        self.assertIn('scripts/smoke/m07-amd64/metadata-budget.py evidence@127.0.0.1:m05-amd64/metadata_budget_core.py',
                      harness)
        faults = (HERE / 'run-faults.sh').read_text()
        self.assertTrue(faults.endswith('run_step m05_clean_auth_window sleep 61\n'
                                        'if [[ $m05_store == containerd ]]; then\n'
                                        '    run_step m05_clean_metadata_budget python3 "$m05/clean-metadata-budget.py"\n'
                                        'fi\n'))
        source = (SMOKE / 'm01-amd64/run-source.sh').read_text()
        self.assertLess(source.index('source /root/m05-amd64/run-faults.sh'), source.index('run_step operator_plan '))
        self.assertEqual(source.count('run_step operator_plan '), 1)


if __name__ == '__main__':
    unittest.main()
