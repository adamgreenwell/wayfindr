#!/usr/bin/env python3
"""Create and verify the M04 Portainer-owned Wayfindr stack on a fresh guest.

Only bounded facts are written to the public evidence directory. The Portainer
password, interpolation values, and HTTP bodies remain in process/private state.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

INSTALL = Path('/opt/wayfindr')
PRIVATE = Path('/var/tmp/wayfindr-m01-proof')
PUBLIC = Path('/var/tmp/wayfindr-m04-public')
OWNER_FILE = Path('/root/m04-amd64/owner')
STATE_FILE = PRIVATE / 'portainer-private.json'
PORTAINER_IMAGE = 'portainer/portainer-ce:2.39.0'
PORTAINER_CONTAINER = 'wayfindr-m04-portainer'
STACK_NAME = 'wayfindr-self-hosting'
SOURCE_REF = ('ghcr.io/adamgreenwell/wayfindr:1.7.1@sha256:'
              '7c9a2ded545981b0ec99377cb4ee24799212482c4f22045ccde4b539663643d1')
APP_SERVICES = {'storage-init', 'web', 'queue', 'backup-queue', 'scheduler', 'reverb'}
BASE_URL = 'https://127.0.0.1:9443'


class EvidenceError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)


def positive_id(value: object) -> bool:
    return type(value) is int and value > 0


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def boot_id() -> str:
    value = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    require(bool(re.fullmatch(r'[0-9a-f-]{36}', value)), 'invalid guest boot ID')
    return value


def run(command: list[str], *, environment: dict[str, str] | None = None) -> str:
    result = subprocess.run(command, text=True, capture_output=True,
                            env=environment, check=False)
    if result.returncode:
        # Docker/Compose errors may contain interpolated secrets. Never log them.
        raise EvidenceError(f'command failed (exit {result.returncode}): {command[0]} {command[1]}')
    return result.stdout


def private_directory() -> None:
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    stats = PRIVATE.stat()
    require(stats.st_uid == 0 and stats.st_mode & 0o077 == 0,
            'private evidence directory must be root-owned and mode 0700')


def write_json(path: Path, value: dict, *, public: bool) -> None:
    directory = path.parent
    if public:
        directory.mkdir(mode=0o755, parents=True, exist_ok=True)
    else:
        private_directory()
    fd, name = tempfile.mkstemp(prefix='.portainer-', dir=directory)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, sort_keys=True, separators=(',', ':'))
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, 0o644 if public else 0o600)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def read_state() -> dict | None:
    if not STATE_FILE.exists():
        return None
    stats = STATE_FILE.stat()
    require(stats.st_uid == 0 and stats.st_mode & 0o077 == 0,
            'private Portainer state must be root-owned and mode 0600')
    value = json.loads(STATE_FILE.read_text())
    require(value.get('schema') == 1 and value.get('username') == 'admin'
            and isinstance(value.get('password'), str) and len(value['password']) >= 32,
            'private Portainer state is invalid')
    return value


def ensure_owner() -> None:
    require(OWNER_FILE.read_text().strip() == 'deployment-platform',
            'guest owner is not deployment-platform')
    path = INSTALL / '.env'
    lines = path.read_text().splitlines()
    matches = [line for line in lines if line.startswith('WAYFINDR_INSTALLATION_OWNERSHIP=')]
    require(len(matches) <= 1, 'duplicate installation ownership in .env')
    if matches:
        require(matches[0] == 'WAYFINDR_INSTALLATION_OWNERSHIP=deployment-platform',
                'installation ownership in .env is not deployment-platform')
    else:
        with path.open('a', encoding='utf-8') as stream:
            stream.write('\nWAYFINDR_INSTALLATION_OWNERSHIP=deployment-platform\n')
    path.chmod(0o600)


def compose_environment() -> tuple[str, dict[str, str], str]:
    compose = INSTALL / 'compose.yml'
    env_file = INSTALL / '.env'
    require(compose.is_file() and env_file.is_file(), 'Wayfindr compose or .env is missing')
    content = compose.read_text()
    # Compose is the parser of record for its own dotenv/interpolation syntax.
    clean_env = {'PATH': os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin'),
                 'HOME': '/root'}
    base = ['docker', 'compose', '--env-file', str(env_file), '-f', str(compose), 'config']
    rendered = json.loads(run(base + ['--format', 'json'], environment=clean_env))
    services = rendered.get('services', {})
    require(isinstance(services, dict) and APP_SERVICES <= services.keys(),
            'rendered stack is missing an application service')
    require(all(services[service].get('image') == SOURCE_REF for service in APP_SERVICES),
            'rendered application images do not match the published source reference')
    raw_pairs = run(base + ['--environment'], environment=clean_env).splitlines()
    compose_values: dict[str, str] = {}
    for pair in raw_pairs:
        key, separator, value = pair.partition('=')
        require(bool(separator) and bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key))
                and key not in compose_values, 'invalid Compose interpolation environment')
        compose_values[key] = value
    declared_keys: list[str] = []
    for line in env_file.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, separator, _ = line.partition('=')
        require(bool(separator) and bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key))
                and key not in declared_keys, 'invalid or duplicate Wayfindr env key')
        declared_keys.append(key)
    require(set(declared_keys) <= compose_values.keys(),
            'Compose did not resolve every Wayfindr env key')
    variables = {key: compose_values[key] for key in declared_keys}
    require(variables.get('WAYFINDR_IMAGE') == SOURCE_REF,
            'WAYFINDR_IMAGE is not the published source reference')
    require(variables.get('WAYFINDR_ENV_FILE') == str(env_file),
            'Portainer must read the mounted absolute Wayfindr env file')
    return content, variables, digest(content.encode())


def environment_digest(variables: dict[str, str]) -> str:
    return digest(json.dumps(variables, sort_keys=True,
                             separators=(',', ':')).encode())


class API:
    """Loopback-only client; Portainer's bootstrap certificate is self-signed."""

    def __init__(self) -> None:
        self.token: str | None = None
        self.context = ssl._create_unverified_context()

    def request(self, method: str, path: str, payload: object = None,
                *, multipart: bool = False) -> object:
        require(path.startswith('/api/'), 'Portainer API path is invalid')
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        body = None
        if multipart:
            require(isinstance(payload, dict), 'multipart payload is invalid')
            boundary = 'wayfindr-' + secrets.token_hex(16)
            parts = []
            for key, value in payload.items():
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n')
            body = (''.join(parts) + f'--{boundary}--\r\n').encode()
            headers['Content-Type'] = 'multipart/form-data; boundary=' + boundary
        elif payload is not None:
            body = json.dumps(payload, separators=(',', ':')).encode()
            headers['Content-Type'] = 'application/json'
        request = urllib.request.Request(BASE_URL + path, data=body,
                                         headers=headers, method=method)
        timeout = 900 if path.startswith('/api/stacks/create/') or (
            method == 'PUT' and path.startswith('/api/stacks/')) else 45
        try:
            with urllib.request.urlopen(request, context=self.context, timeout=timeout) as response:
                data = response.read(32 * 1024 * 1024 + 1)
                require(len(data) <= 32 * 1024 * 1024, 'Portainer response is too large')
                return json.loads(data) if data else None
        except urllib.error.HTTPError as error:
            # HTTP error bodies can echo submitted stack/env content.
            raise EvidenceError(f'Portainer {method} {path} returned HTTP {error.code}') from None
        except (urllib.error.URLError, TimeoutError) as error:
            raise EvidenceError(f'Portainer {method} {path} did not complete: {type(error).__name__}') from None

    def ready(self) -> None:
        for attempt in range(60):
            try:
                status = self.request('GET', '/api/system/status')
                require(isinstance(status, dict) and status.get('Version') == '2.39.0',
                        'Portainer API is not version 2.39.0')
                return
            except EvidenceError:
                if attempt == 59:
                    raise
                time.sleep(1)

    def authenticate(self, password: str) -> None:
        response = self.request('POST', '/api/auth',
                                {'Username': 'admin', 'Password': password})
        require(isinstance(response, dict) and isinstance(response.get('jwt'), str)
                and response['jwt'], 'Portainer did not return an authentication token')
        self.token = response['jwt']
        version = self.request('GET', '/api/system/version')
        require(isinstance(version, dict) and version.get('ServerEdition') == 'CE'
                and version.get('ServerVersion') == '2.39.0',
                'Portainer is not CE 2.39.0')


def start_portainer() -> None:
    # The host env file is a read-only input to Portainer's Compose process.
    run(['docker', 'run', '-d', '--name', PORTAINER_CONTAINER,
         '--restart', 'unless-stopped', '-p', '127.0.0.1:9443:9443',
         '-v', '/var/run/docker.sock:/var/run/docker.sock',
         '-v', 'wayfindr_m04_portainer_data:/data',
         '-v', f'{INSTALL}:{INSTALL}:ro', PORTAINER_IMAGE])



def verify_portainer_container() -> None:
    inspected = json.loads(run(['docker', 'inspect', PORTAINER_CONTAINER]))
    require(isinstance(inspected, list) and len(inspected) == 1
            and isinstance(inspected[0], dict),
            'Portainer container inspection is invalid')
    container = inspected[0]
    require(container.get('Config', {}).get('Image') == PORTAINER_IMAGE
            and container.get('State', {}).get('Running') is True,
            'Portainer CE 2.39.0 container is not running')
    mounts = container.get('Mounts', [])
    require(isinstance(mounts, list)
            and any(item.get('Destination') == '/var/run/docker.sock'
                    and item.get('Source') in {'/var/run/docker.sock', '/run/docker.sock'}
                    for item in mounts)
            and any(item.get('Destination') == str(INSTALL) and item.get('RW') is False
                    for item in mounts)
            and any(item.get('Destination') == '/data' for item in mounts),
            'Portainer container is missing its Docker, env, or data mount')


def local_endpoint(api: API) -> int:
    endpoints = api.request('GET', '/api/endpoints')
    require(isinstance(endpoints, list), 'Portainer endpoint listing is invalid')
    local = [item for item in endpoints if isinstance(item, dict)
             and item.get('URL') == 'unix:///var/run/docker.sock'
             and item.get('Type') == 1]
    if not local:
        created = api.request('POST', '/api/endpoints',
                              {'Name': 'wayfindr-m04-local', 'EndpointCreationType': '1'},
                              multipart=True)
        require(isinstance(created, dict) and created.get('URL') == 'unix:///var/run/docker.sock'
                and created.get('Type') == 1 and positive_id(created.get('Id')),
                'Portainer did not create a local Docker Standalone endpoint')
        return created['Id']
    require(len(local) == 1 and positive_id(local[0].get('Id')),
            'Portainer local Docker endpoint is ambiguous')
    return local[0]['Id']


def stack_environment(stack: dict, keys: list[str]) -> str:
    pairs = stack.get('Env')
    require(isinstance(pairs, list), 'Portainer stack has no environment readback')
    values: dict[str, str] = {}
    for item in pairs:
        require(isinstance(item, dict), 'Portainer stack environment is malformed')
        key, value = item.get('name'), item.get('value')
        require(isinstance(key, str) and isinstance(value, str)
                and key not in values, 'Portainer stack environment is malformed')
        values[key] = value
    require(set(keys) <= values.keys(), 'Portainer stack lost interpolation values')
    return environment_digest({key: values[key] for key in keys})


def verify_stack(api: API, stack_id: int, endpoint_id: int,
                 compose_sha256: str, env_keys: list[str], env_sha256: str) -> None:
    stack = api.request('GET', f'/api/stacks/{stack_id}')
    require(isinstance(stack, dict) and stack.get('Id') == stack_id
            and stack.get('EndpointId') == endpoint_id
            and stack.get('Name') == STACK_NAME and stack.get('Type') == 2
            and stack.get('Status') == 1,
            'Portainer stack metadata did not read back as an active Compose stack')
    require(stack_environment(stack, env_keys) == env_sha256,
            'Portainer stack interpolation values changed')
    file_response = api.request('GET', f'/api/stacks/{stack_id}/file')
    require(isinstance(file_response, dict)
            and isinstance(file_response.get('StackFileContent'), str)
            and digest(file_response['StackFileContent'].encode()) == compose_sha256,
            'Portainer stack file did not read back exactly')


def create() -> None:
    require(os.geteuid() == 0, 'Portainer setup must run as root')
    private_directory()
    ensure_owner()
    content, variables, compose_sha256 = compose_environment()
    env_sha256 = environment_digest(variables)
    state = read_state()
    if state is not None:
        raise EvidenceError('Portainer private state already exists; use a fresh guest or inspect it')
    state = {'schema': 1, 'username': 'admin',
             'password': secrets.token_urlsafe(36),
             'boot_id_at_creation': boot_id(), 'source_ref': SOURCE_REF,
             'compose_sha256': compose_sha256, 'env_sha256': env_sha256,
             'env_keys': sorted(variables), 'stack_name': STACK_NAME}
    write_json(STATE_FILE, state, public=False)
    start_portainer()
    verify_portainer_container()
    api = API()
    api.ready()
    api.request('POST', '/api/users/admin/init',
                {'Username': 'admin', 'Password': state['password']})
    api.authenticate(state['password'])
    endpoint_id = local_endpoint(api)
    existing = api.request('GET', '/api/stacks')
    require(isinstance(existing, list) and not any(
        isinstance(item, dict) and item.get('Name') == STACK_NAME for item in existing),
        'the Portainer stack name already exists')
    created = api.request('POST', '/api/stacks/create/standalone/string?endpointId='
                          + str(endpoint_id),
                          {'Name': STACK_NAME, 'StackFileContent': content,
                           'Env': [{'name': key, 'value': value}
                                   for key, value in sorted(variables.items())]})
    require(isinstance(created, dict) and positive_id(created.get('Id')),
            'Portainer did not return a created stack ID')
    stack_id = created['Id']
    verify_stack(api, stack_id, endpoint_id, compose_sha256,
                 state['env_keys'], env_sha256)
    state['endpoint_id'] = endpoint_id
    state['stack_id'] = stack_id
    write_json(STATE_FILE, state, public=False)
    write_json(PUBLIC / 'portainer-create.json', {
        'schema': 1, 'portainer_version': '2.39.0', 'portainer_edition': 'CE',
        'stack_name': STACK_NAME, 'stack_id': stack_id,
        'endpoint_id': endpoint_id, 'source_ref': SOURCE_REF,
        'compose_sha256': compose_sha256,
        'portainer_stack_created_and_read_back': True,
    }, public=True)
    print('Portainer-created stack and exact API readback verified.')



def reconcile() -> None:
    """Redeploy through Portainer after the lab changes the mounted .env file."""
    require(os.geteuid() == 0, 'Portainer reconciliation must run as root')
    state = read_state()
    require(state is not None and positive_id(state.get('stack_id'))
            and positive_id(state.get('endpoint_id')),
            'Portainer creation state is missing or incomplete')
    ensure_owner()
    content, variables, compose_sha256 = compose_environment()
    require(compose_sha256 == state['compose_sha256'],
            'Portainer reconciliation cannot change the source stack file')
    verify_portainer_container()
    api = API()
    api.ready()
    api.authenticate(state['password'])
    verify_stack(api, state['stack_id'], state['endpoint_id'],
                 state['compose_sha256'], state['env_keys'], state['env_sha256'])
    response = api.request('PUT', f"/api/stacks/{state['stack_id']}?endpointId={state['endpoint_id']}",
                           {'StackFileContent': content,
                            'Env': [{'name': key, 'value': value}
                                    for key, value in sorted(variables.items())],
                            'Prune': False, 'RepullImageAndRedeploy': False})
    require(isinstance(response, dict) and response.get('Id') == state['stack_id'],
            'Portainer did not return the reconciled stack')
    env_sha256 = environment_digest(variables)
    env_keys = sorted(variables)
    verify_stack(api, state['stack_id'], state['endpoint_id'],
                 compose_sha256, env_keys, env_sha256)
    state['env_sha256'] = env_sha256
    state['env_keys'] = env_keys
    write_json(STATE_FILE, state, public=False)
    write_json(PUBLIC / 'portainer-reconcile.json', {
        'schema': 1, 'portainer_version': '2.39.0', 'portainer_edition': 'CE',
        'stack_name': STACK_NAME, 'stack_id': state['stack_id'],
        'endpoint_id': state['endpoint_id'], 'source_ref': SOURCE_REF,
        'compose_sha256': compose_sha256,
        'portainer_stack_redeployed_and_read_back': True,
    }, public=True)
    print('Portainer reconciled the stack and exact API readback verified.')


def verify_after_boot() -> None:
    require(os.geteuid() == 0, 'Portainer boot verification must run as root')
    state = read_state()
    require(state is not None and positive_id(state.get('stack_id'))
            and positive_id(state.get('endpoint_id'))
            and state.get('source_ref') == SOURCE_REF
            and state.get('stack_name') == STACK_NAME,
            'Portainer creation state is missing or incomplete')
    current_boot = boot_id()
    require(current_boot != state.get('boot_id_at_creation'),
            'Portainer stack has not crossed a cold boot')
    verify_portainer_container()
    api = API()
    api.ready()
    api.authenticate(state['password'])
    verify_stack(api, state['stack_id'], state['endpoint_id'],
                 state['compose_sha256'], state['env_keys'], state['env_sha256'])
    write_json(PUBLIC / 'portainer-boot.json', {
        'schema': 1, 'portainer_version': '2.39.0', 'portainer_edition': 'CE',
        'stack_name': STACK_NAME, 'stack_id': state['stack_id'],
        'endpoint_id': state['endpoint_id'], 'source_ref': SOURCE_REF,
        'compose_sha256': state['compose_sha256'],
        'cold_boot_id_changed': True,
        'portainer_stack_read_back_after_cold_boot': True,
    }, public=True)
    print('Portainer-owned stack read back after a changed guest boot ID.')


def main() -> int:
    try:
        require(len(sys.argv) == 2 and sys.argv[1] in {'create', 'reconcile', 'verify-after-boot'},
                'usage: portainer_stack.py create|reconcile|verify-after-boot')
        if sys.argv[1] == 'create':
            create()
        elif sys.argv[1] == 'reconcile':
            reconcile()
        else:
            verify_after_boot()
        return 0
    except (EvidenceError, OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        # Exceptions from lower layers are deliberately stripped of secret values.
        if isinstance(error, EvidenceError):
            print(f'M04 Portainer proof failed: {error}', file=sys.stderr)
        else:
            print(f'M04 Portainer proof failed: {type(error).__name__}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
