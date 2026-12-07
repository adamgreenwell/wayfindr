#!/usr/bin/env python3
"""Wait for the published helper's source readers after M05 restarts Docker.

This is a read-only prerequisite to the one original Start. The installed
helper still performs its full protection baseline during that Start.
"""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from tempfile import TemporaryFile


PROOF = Path('/var/tmp/wayfindr-m01-proof')
PAIRS = Path('/root/m01-amd64/release-pairs.json')
STORE = Path('/root/m01-amd64/store')
PROXY = Path('/etc/systemd/system/docker.service.d/wayfindr-m05-proxy.conf')
HELPER = '/usr/local/lib/wayfindr-updater'
DOCKER = ('/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
          '--config', '/etc/wayfindr-updater/docker')
ROLES = ('web', 'queue', 'backup-queue', 'scheduler', 'reverb')
CID = re.compile(r'[0-9a-f]{64}\Z')
PROXY_CONTENT = (b'[Service]\nEnvironment="HTTPS_PROXY=http://127.0.0.1:9"\n'
                 b'Environment="HTTP_PROXY=http://127.0.0.1:9"\n')
PROBE_CODES = frozenset({'ready', 'source_unverified', 'source_changed', 'fault_unverified',
                         'roles_unready', 'dependencies_unready', 'writers_unready',
                         'web_unready', 'observation_timeout', 'observation_unavailable'})
RETRYABLE = frozenset({'roles_unready', 'dependencies_unready', 'writers_unready',
                       'web_unready'})
ATTEMPTS = 6
ATTEMPT_TIMEOUT = 20
DELAY_SECONDS = 2


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate_json_key')
        value[key] = item
    return value


def read_json(path):
    raw = path.read_bytes()
    if len(raw) > 65536:
        raise ValueError('oversized_receipt')
    return json.loads(raw, object_pairs_hook=unique_object)


def source_custody(proof=PROOF, pairs=PAIRS, store=STORE):
    release_pairs = read_json(pairs)
    pair = release_pairs['patch']
    previous = release_pairs['minor']
    source = read_json(proof / 'source-image.json')
    original = read_json(proof / 'source-roles-before.json')
    after = read_json(proof / 'source-roles-after_proxy.json')
    denial = read_json(proof / 'pull-denial.json')
    roles = original['roles']
    if (store.read_text().strip() != 'classic' or pair['source_tag'] != 'v1.7.0'
            or pair['target_tag'] != 'v1.7.1'
            or source['store'] != 'classic overlay2' or source['platform'] != 'linux/amd64'
            or source['revision'] != pair['source_commit']
            or source['index_digest'] != pair['source_index']
            or previous['target_index'] != pair['source_index']
            or source['config_digest'] != previous['target_amd64_config']
            or source['local_image_id'] != previous['target_amd64_config']
            or original['stage'] != 'before' or after['stage'] != 'after_proxy'
            or original['source_local_image_id'] != source['local_image_id']
            or after['source_local_image_id'] != source['local_image_id']
            or not isinstance(roles, dict) or set(roles) != set(ROLES)
            or after['roles'] != roles or len(set(roles.values())) != len(ROLES)
            or any(not isinstance(cid, str) or not CID.fullmatch(cid)
                   for cid in roles.values())
            or type(denial['schema']) is not int
            or denial['target_uncached'] is not True
            or denial['direct_pull_denied'] is not True
            or denial != {'schema': 1, 'scope': 'docker_daemon_https_proxy_127_0_0_1_9',
                          'target_uncached': True, 'direct_pull_denied': True,
                          'direct_pull_exit': denial['direct_pull_exit']}
            or type(denial['direct_pull_exit']) is not int or denial['direct_pull_exit'] == 0):
        raise ValueError('source_unverified')
    target = ('ghcr.io/adamgreenwell/wayfindr:' + pair['target_tag'][1:] + '@'
              + pair['target_index'])
    return roles, source['local_image_id'], target


def bounded_command(args, timeout=6):
    with TemporaryFile() as output:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=output,
                                stderr=output, timeout=timeout,
                                env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin',
                                     'LANG': 'C.UTF-8', 'HOME': '/nonexistent',
                                     'DOCKER_CONFIG': '/etc/wayfindr-updater/docker'})
        output.seek(0)
        raw = output.read(4097)
        if len(raw) > 4096:
            raise ValueError('oversized_observation')
        return result.returncode, raw


def fault_custody(target, proxy=PROXY, command=bounded_command):
    try:
        if proxy.is_symlink() or not proxy.is_file() or proxy.read_bytes() != PROXY_CONTENT:
            return False
        code, environment = command(('systemctl', 'show', 'docker.service',
                                     '--property=Environment', '--value'))
        if (code != 0 or b'HTTPS_PROXY=http://127.0.0.1:9' not in environment
                or b'HTTP_PROXY=http://127.0.0.1:9' not in environment):
            return False
        code, result = command((*DOCKER, 'image', 'inspect', target))
        return code != 0 and b'No such image:' in result
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def observe(engine, expected_roles, source_image):
    try:
        roles = engine.service_ids()
    except Exception:
        return 'roles_unready'
    if roles != expected_roles:
        return 'source_changed'
    for role in ROLES:
        try:
            record = engine.inspect(roles[role])
            state = record['state']
            oneoff = record['oneoff']
            if (record['id'] != roles[role] or record['project'] != 'wayfindr-self-hosting'
                    or record['service'] != role or not isinstance(oneoff, str)
                    or oneoff.lower() != 'false' or record['image'] != source_image):
                return 'source_changed'
            if (state.get('Running') is not True
                    or any(state.get(key) is not False
                           for key in ('Paused', 'Restarting', 'Dead', 'OOMKilled'))
                    or state.get('Error') or type(record.get('restarts')) is not int
                    or record['restarts'] < 0):
                return 'roles_unready'
        except Exception:
            return 'roles_unready'
    try:
        dependencies = engine.dependencies()
    except Exception:
        return 'dependencies_unready'
    try:
        engine.writers(set(roles.values()) | dependencies)
    except Exception:
        return 'writers_unready'
    try:
        if engine.web_status(roles['web']) != 200:
            return 'web_unready'
    except Exception:
        return 'web_unready'
    return 'ready'


def probe_once():
    try:
        roles, image, target = source_custody()
    except (OSError, ValueError, KeyError, TypeError):
        return 'source_unverified'
    if not fault_custody(target):
        return 'fault_unverified'
    try:
        sys.dont_write_bytecode = True
        sys.path.insert(0, HELPER)
        import update_protection
        import updater
        if updater.VERSION != '0.11.0':
            return 'source_changed'
        config = updater.Configuration.load()
        if (config.value['compose_project'] != 'wayfindr-self-hosting'
                or config.value['install_dir'] != '/opt/wayfindr'):
            return 'source_changed'
        engine = update_protection.DockerEngine(config, updater, updater.STATE_DIR)
    except Exception:
        return 'observation_unavailable'
    result = observe(engine, roles, image)
    if result == 'ready' and not fault_custody(target):
        return 'fault_unverified'
    return result


def wait_for_ready(run=subprocess.run, pause=time.sleep):
    """Cap each helper observation and all retry time; emit one fixed code."""
    result = 'observation_unavailable'
    for attempt in range(ATTEMPTS):
        try:
            with TemporaryFile() as output:
                child = run((sys.executable, __file__, 'probe'), stdin=subprocess.DEVNULL,
                            stdout=output, stderr=subprocess.DEVNULL,
                            timeout=ATTEMPT_TIMEOUT, check=False,
                            env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin',
                                 'LANG': 'C.UTF-8', 'HOME': '/nonexistent',
                                 'PYTHONDONTWRITEBYTECODE': '1'})
                output.seek(0)
                raw = output.read(129).decode('ascii')
            if raw.startswith('M05_SOURCE_READINESS ') and raw.endswith('\n'):
                result = raw.removeprefix('M05_SOURCE_READINESS ').strip()
                if result not in PROBE_CODES or raw != f'M05_SOURCE_READINESS {result}\n':
                    result = 'observation_unavailable'
            else:
                result = 'observation_unavailable'
            if child.returncode != (0 if result == 'ready' else 1):
                result = 'observation_unavailable'
        except subprocess.TimeoutExpired:
            result = 'observation_timeout'
        except (OSError, UnicodeError, ValueError):
            result = 'observation_unavailable'
        if result == 'ready' or result not in RETRYABLE:
            break
        if attempt < ATTEMPTS - 1:
            pause(DELAY_SECONDS)
    print(f'M05_SOURCE_READINESS {result}', flush=True)
    return result == 'ready'


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'probe':
        # Library exceptions and all command output stay inside this process.
        try:
            result = probe_once()
        except Exception:
            result = 'observation_unavailable'
        print(f'M05_SOURCE_READINESS {result}', flush=True)
        raise SystemExit(0 if result == 'ready' else 1)
    if len(sys.argv) != 1 or os.geteuid() != 0:
        raise SystemExit(2)
    raise SystemExit(0 if wait_for_ready() else 1)
