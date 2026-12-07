"""The M07 pull gate must be visible to the helper before Start."""

import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).with_name('verify-pull-gate.py')
spec = importlib.util.spec_from_file_location('m07_pull_gate_preflight', MODULE)
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


class SharedPullGateTests(unittest.TestCase):
    def test_gate_uses_service_visible_runtime_directory_before_start(self):
        self.assertEqual(preflight.GATE, Path('/run/wayfindr-updater/m07-pull-gate'))
        self.assertEqual(preflight.ORIGINAL,
                         Path('/usr/local/lib/wayfindr-updater/m07-docker-original'))
        unit = (ROOT / 'docker/self-hosting/wayfindr-updater.service').read_text()
        self.assertIn('PrivateTmp=true', unit)
        self.assertIn('RuntimeDirectory=wayfindr-updater', unit)
        gate_script = MODULE.with_name('docker-pull-gate.sh').read_text()
        wrapper = MODULE.with_name('docker-pull-wrapper.sh').read_text()
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertIn('gate=/run/wayfindr-updater/m07-pull-gate', gate_script)
        self.assertIn('gate=/run/wayfindr-updater/m07-pull-gate', wrapper)
        self.assertIn('original=/usr/local/lib/wayfindr-updater/m07-docker-original',
                      gate_script)
        self.assertIn('real=/usr/local/lib/wayfindr-updater/m07-docker-original', wrapper)
        self.assertLess(gate_script.index('mount --bind'),
                        gate_script.index('python3 /root/m07-amd64/verify-pull-gate.py'))
        self.assertLess(source.index('run_step m07_arm_pull'),
                        source.index('run_step operator_start'))

    def fixture(self, root):
        gate = root / 'gate'
        gate.mkdir(mode=0o700)
        gate.chmod(0o700)
        expected = (b'ghcr.io/adamgreenwell/wayfindr@sha256:' + b'a' * 64 + b'\n')
        (gate / 'expected-ref').write_bytes(expected)
        code = root / 'code'
        code.mkdir(mode=0o755)
        original = code / 'm07-docker-original'
        original.write_bytes(b'original-docker-binary')
        original.chmod(0o500)
        wrapper = root / 'wrapper'
        wrapper.write_bytes(b'wrapper-binary')
        docker = root / 'docker'
        docker.write_bytes(wrapper.read_bytes())
        return gate, expected, original, wrapper, docker

    def test_private_tmp_visibility_failure_blocks_pre_start(self):
        with tempfile.TemporaryDirectory() as directory:
            gate, expected, original, wrapper, docker = self.fixture(Path(directory))
            def hidden_helper(_pid, *args):
                self.assertEqual(args[0], 'cat')
                return subprocess.CompletedProcess(args, 1, b'')
            with (mock.patch.object(preflight, 'GATE', gate),
                  mock.patch.object(preflight, 'ORIGINAL', original),
                  mock.patch.object(preflight, 'WRAPPER', wrapper),
                  mock.patch.object(preflight, 'DOCKER', docker),
                  mock.patch.object(preflight, 'helper_pid', return_value='123'),
                  mock.patch.object(preflight, 'helper_command', side_effect=hidden_helper)):
                with self.assertRaises(preflight.GatePreflightError) as error:
                    preflight.verify()
            self.assertEqual(error.exception.code, 'helper_expected_ref')
            self.assertNotIn(expected.decode().strip(), error.exception.code)

    def test_visible_gate_proves_exact_wrapper_binary_and_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            gate, expected, original, wrapper, docker = self.fixture(Path(directory))
            observed = []
            def visible_helper(_pid, *args):
                observed.append(args)
                if args[0] == 'cat':
                    return subprocess.CompletedProcess(args, 0, expected)
                if args[0] == 'sha256sum':
                    path = Path(args[1])
                    value = hashlib.sha256(path.read_bytes()).hexdigest()
                    return subprocess.CompletedProcess(args, 0,
                        (value + '  ' + str(path) + '\n').encode())
                if args[0] == 'test' or args == (str(original), '--version'):
                    return subprocess.CompletedProcess(args, 0, b'')
                raise AssertionError(args)
            with (mock.patch.object(preflight, 'GATE', gate),
                  mock.patch.object(preflight, 'ORIGINAL', original),
                  mock.patch.object(preflight, 'WRAPPER', wrapper),
                  mock.patch.object(preflight, 'DOCKER', docker),
                  mock.patch.object(preflight, 'helper_pid', return_value='123'),
                  mock.patch.object(preflight, 'helper_command', side_effect=visible_helper)):
                preflight.verify()
            self.assertIn((str(original), '--version'), observed)
            self.assertIn(('test', '-w', str(gate)), observed)

    def test_writable_original_refuses_start(self):
        with tempfile.TemporaryDirectory() as directory:
            gate, _, original, wrapper, docker = self.fixture(Path(directory))
            original.chmod(0o700)
            with (mock.patch.object(preflight, 'GATE', gate),
                  mock.patch.object(preflight, 'ORIGINAL', original),
                  mock.patch.object(preflight, 'WRAPPER', wrapper),
                  mock.patch.object(preflight, 'DOCKER', docker)):
                with self.assertRaises(preflight.GatePreflightError) as error:
                    preflight.verify()
            self.assertEqual(error.exception.code, 'original_binary')

    def test_public_marker_filter_rejects_private_details(self):
        source = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        match = re.search(r"grep -E '([^']*M07_GATE_PREFLIGHT[^']*)'", source)
        self.assertIsNotNone(match)
        private = ('M07_GATE_PREFLIGHT helper_expected_ref\n'
                   'M07_GATE_PREFLIGHT secret-image-reference\n'
                   'private-error-detail\n')
        filtered = subprocess.run(['grep', '-E', match.group(1)], input=private,
                                  text=True, capture_output=True, check=False).stdout
        self.assertEqual(filtered, 'M07_GATE_PREFLIGHT helper_expected_ref\n')


if __name__ == '__main__':
    unittest.main()
