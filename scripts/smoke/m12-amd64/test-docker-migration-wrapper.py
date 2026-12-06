#!/usr/bin/env python3
"""Exercise the one-shot guest gate without a Docker daemon or KVM."""

import hashlib
from pathlib import Path
import subprocess
import tempfile
import time


wrapper = Path(__file__).with_name('docker-migration-wrapper.sh')
with tempfile.TemporaryDirectory(prefix='m12-docker-gate-') as temp:
    root = Path(temp)
    gate = root / 'm12-migration-gate'
    gate.mkdir()
    original = gate / 'docker-original'
    original.write_text('#!/bin/sh\nprintf "original: <%s>\\n" "$@"\n')
    original.chmod(0o700)
    before = hashlib.sha256(original.read_bytes()).hexdigest()
    operation = '23d57ecd-7841-4aca-bec4-cc9afd1db2af'
    name = 'wayfindr-updater-migration-' + operation
    (gate / 'expected-name').write_text(name + '\n')
    local = root / 'wrapper.sh'
    local.write_text(wrapper.read_text().replace('/run/wayfindr-updater/m12-migration-gate',
                                                  str(gate)).replace('/usr/local/bin/wayfindr-m12-docker-original',
                                                                     str(original)))
    local.chmod(0o700)
    prefix = ['--host', 'unix:///var/run/docker.sock', '--config',
              '/etc/wayfindr-updater/docker', 'compose', '-f', '/tmp/target.yml']
    call = prefix + ['run', '--no-deps', '--pull=never', '--entrypoint', 'php',
                     '--name', name, '-T', 'web', 'artisan', 'wayfindr:managed-apply',
                     operation, '--action=migrate']
    for innocent in (['version'], prefix + ['run', '--entrypoint', 'php', '--name',
                                            'wayfindr-updater-apply-assess-' + operation],
                     prefix + ['run', '--name', name],
                     prefix + ['run', '--entrypoint', 'php', '--name', name, '-T',
                               'web', 'artisan', 'wayfindr:managed-apply', operation,
                               '--action=verify']):
        result = subprocess.run([str(local), *innocent], text=True, capture_output=True,
                                check=True, timeout=2)
        assert result.stdout.startswith('original: <')
        assert not (gate / 'observed').exists()
    process = subprocess.Popen([str(local), *call], text=True, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 5
        while not (gate / 'observed').exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert (gate / 'observed').read_text().strip() == name
        assert process.poll() is None and not (gate / 'released').exists()
        (gate / 'release').write_text('release\n')
        stdout, stderr = process.communicate(timeout=5)
        assert process.returncode == 0, stderr
        assert (gate / 'released').read_text().strip() == name
        assert stdout == ''.join('original: <' + arg + '>\n' for arg in call)
        duplicate = subprocess.run([str(local), *call], text=True, capture_output=True,
                                   timeout=2)
        assert duplicate.returncode != 0 and duplicate.stdout == ''
        assert hashlib.sha256(original.read_bytes()).hexdigest() == before
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
print('M12 gate: exact migration call held once, released unchanged; unrelated calls passed through.')
