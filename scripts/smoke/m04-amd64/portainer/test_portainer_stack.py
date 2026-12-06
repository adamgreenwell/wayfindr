#!/usr/bin/env python3
"""Local contract tests for the guest Portainer API proof helper."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('portainer_stack',
                                               str(Path(__file__).with_name('portainer_stack.py')))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FakeAPI:
    def __init__(self, stack, content):
        self.stack = stack
        self.content = content
        self.paths = []

    def request(self, method, path, payload=None, **kwargs):
        self.paths.append((method, path))
        if path.endswith('/file'):
            return {'StackFileContent': self.content}
        return self.stack


class PortainerProofTests(unittest.TestCase):
    def test_owner_is_added_once_to_private_env(self):
        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            (install / '.env').write_text('WAYFINDR_IMAGE=' + module.SOURCE_REF + '\n')
            owner = install / 'owner'
            owner.write_text('deployment-platform\n')
            with patch.object(module, 'INSTALL', install), patch.object(module, 'OWNER_FILE', owner):
                module.ensure_owner()
                module.ensure_owner()
            self.assertEqual((install / '.env').read_text().count(
                'WAYFINDR_INSTALLATION_OWNERSHIP=deployment-platform'), 1)

    def test_owner_rejects_conflicting_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            (install / '.env').write_text('WAYFINDR_INSTALLATION_OWNERSHIP=installer-managed\n')
            owner = install / 'owner'
            owner.write_text('deployment-platform\n')
            with patch.object(module, 'INSTALL', install), patch.object(module, 'OWNER_FILE', owner):
                with self.assertRaises(module.EvidenceError):
                    module.ensure_owner()

    def test_compose_requires_exact_published_app_images(self):
        with tempfile.TemporaryDirectory() as directory:
            install = Path(directory)
            (install / 'compose.yml').write_text('name: wayfindr-self-hosting\n')
            (install / '.env').write_text('WAYFINDR_IMAGE=' + module.SOURCE_REF + '\n'
                                           + 'WAYFINDR_ENV_FILE=' + str(install / '.env') + '\n'
                                           + 'APP_KEY=private-test-value\n')
            services = {name: {'image': module.SOURCE_REF} for name in module.APP_SERVICES}
            output = [json.dumps({'services': services}),
                      'WAYFINDR_IMAGE=' + module.SOURCE_REF + '\n'
                      + 'WAYFINDR_ENV_FILE=' + str(install / '.env') + '\n'
                      + 'APP_KEY=private-test-value\n']
            with patch.object(module, 'INSTALL', install), patch.object(module, 'run', side_effect=output):
                content, variables, sha = module.compose_environment()
            self.assertEqual(content, 'name: wayfindr-self-hosting\n')
            self.assertEqual(variables['APP_KEY'], 'private-test-value')
            self.assertEqual(sha, module.digest(content.encode()))
            services['web']['image'] = 'ghcr.io/adamgreenwell/wayfindr:latest'
            with patch.object(module, 'INSTALL', install), patch.object(module, 'run', return_value=json.dumps({'services': services})):
                with self.assertRaises(module.EvidenceError):
                    module.compose_environment()

    def test_stack_proof_requires_metadata_env_and_exact_file_readback(self):
        content = 'name: wayfindr-self-hosting\n'
        variables = {'WAYFINDR_IMAGE': module.SOURCE_REF, 'APP_KEY': 'private-test-value'}
        stack = {'Id': 7, 'EndpointId': 2, 'Name': module.STACK_NAME,
                 'Type': 2, 'Status': 1,
                 'Env': [{'name': key, 'value': value} for key, value in variables.items()]}
        api = FakeAPI(stack, content)
        module.verify_stack(api, 7, 2, module.digest(content.encode()),
                            sorted(variables), module.environment_digest(variables))
        self.assertEqual(api.paths, [('GET', '/api/stacks/7'), ('GET', '/api/stacks/7/file')])
        with self.assertRaises(module.EvidenceError):
            module.verify_stack(FakeAPI(stack, content + 'changed'), 7, 2,
                                module.digest(content.encode()), sorted(variables),
                                module.environment_digest(variables))
        stack['Env'][1]['value'] = 'wrong'
        with self.assertRaises(module.EvidenceError):
            module.verify_stack(FakeAPI(stack, content), 7, 2,
                                module.digest(content.encode()), sorted(variables),
                                module.environment_digest(variables))

    def test_create_only_emits_bounded_receipt_after_api_readback(self):
        content = 'name: wayfindr-self-hosting\n'
        variables = {'WAYFINDR_IMAGE': module.SOURCE_REF,
                     'WAYFINDR_ENV_FILE': '/opt/wayfindr/.env',
                     'APP_KEY': 'private-test-value'}
        stack = {'Id': 7, 'EndpointId': 2, 'Name': module.STACK_NAME,
                 'Type': 2, 'Status': 1,
                 'Env': [{'name': key, 'value': value}
                         for key, value in variables.items()]}

        class CreateAPI:
            def ready(self):
                pass

            def authenticate(self, password):
                self.password = password

            def request(self, method, path, payload=None, **kwargs):
                if path == '/api/users/admin/init':
                    return {}
                if path == '/api/endpoints' and method == 'GET':
                    return []
                if path == '/api/endpoints' and method == 'POST':
                    return {'Id': 2, 'URL': 'unix:///var/run/docker.sock', 'Type': 1}
                if path == '/api/stacks' and method == 'GET':
                    return []
                if path.startswith('/api/stacks/create/'):
                    return {'Id': 7}
                if path == '/api/stacks/7':
                    return stack
                if path == '/api/stacks/7/file':
                    return {'StackFileContent': content}
                raise AssertionError(f'unexpected API request: {method} {path}')

        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            private = base / 'private'
            private.mkdir()
            public = base / 'public'
            with patch.object(module, 'PRIVATE', private), \
                 patch.object(module, 'PUBLIC', public), \
                 patch.object(module, 'STATE_FILE', private / 'portainer-private.json'), \
                 patch.object(module, 'private_directory'), \
                 patch.object(module, 'ensure_owner'), \
                 patch.object(module, 'compose_environment',
                              return_value=(content, variables, module.digest(content.encode()))), \
                 patch.object(module, 'start_portainer'), \
                 patch.object(module, 'verify_portainer_container'), \
                 patch.object(module, 'boot_id', return_value='12345678-1234-1234-1234-123456789abc'), \
                 patch.object(module, 'API', CreateAPI), \
                 patch.object(module.os, 'geteuid', return_value=0):
                module.create()
            receipt = json.loads((public / 'portainer-create.json').read_text())
            self.assertEqual(set(receipt), {
                'schema', 'portainer_version', 'portainer_edition', 'stack_name',
                'stack_id', 'endpoint_id', 'source_ref', 'compose_sha256',
                'portainer_stack_created_and_read_back'})
            self.assertTrue(receipt['portainer_stack_created_and_read_back'])
            self.assertNotIn('private-test-value', json.dumps(receipt))
            self.assertTrue((private / 'portainer-private.json').exists())
            self.assertEqual((private / 'portainer-private.json').stat().st_mode & 0o077, 0)

    def test_boolean_is_not_a_stack_id(self):
        self.assertFalse(module.positive_id(True))
        self.assertTrue(module.positive_id(1))


if __name__ == '__main__':
    unittest.main()
