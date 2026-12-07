#!/usr/bin/env python3
"""Check the published M05 source's anonymous budget before the clean Plan."""

import hashlib
import ipaddress
import json
from pathlib import Path
import re
from subprocess import TimeoutExpired
import sys

sys.dont_write_bytecode = True

import metadata_budget_core as budget
import plan_failure_custody as guard
from pull_evidence import verify_retained_pull


PROOF = Path('/var/tmp/wayfindr-m01-proof')
PROXY = Path('/etc/systemd/system/docker.service.d/wayfindr-m05-proxy.conf')
URL = 'https://api.github.com/repos/adamgreenwell/wayfindr/releases/tags/v1.7.1'
MARKER = 'M05_CLEAN_METADATA_BUDGET'
CUSTODY_ERRORS = (AssertionError, AttributeError, KeyError, TypeError, ValueError, OSError, TimeoutExpired)


class ContextUnverified(Exception):
    def __init__(self, stage):
        super().__init__()
        self.stage = stage


def report_context(phase, error):
    print(f'M05_CLEAN_METADATA_CONTEXT {phase} {error.stage}', file=sys.stderr)


def receipt(name):
    return json.loads((PROOF / name).read_bytes(), object_pairs_hook=guard.unique_object)


def verify_metadata_hosts(content):
    if not content or b'\0' in content:
        raise ValueError('web_hosts_invalid')
    for line in content.splitlines():
        names = line.split(b'#', 1)[0].split()[1:]
        if any(name.lower().rstrip(b'.') == b'api.github.com' for name in names):
            raise ValueError('metadata_fault_not_cleared')


def docker_hosts_address(content, hostname):
    # Docker 29.1.3 emits the default hostname and endpoint IPv4 on this row.
    rows = list(re.finditer(rb'^([0-9.]+)\t' + hostname + rb'\n', content, re.MULTILINE))
    if len(rows) != 1:
        raise ValueError('web_hosts_changed')
    row, = rows
    start, end = row.span(1)
    return ipaddress.IPv4Address(row[1].decode('ascii')), content[:start], content[end:]


def web_hosts_context(web, container):
    original = (PROOF / 'm05-web-hosts-private').read_bytes()
    restored = (PROOF / 'm05-web-hosts-restored-private').read_bytes()
    if original != restored:
        raise ValueError('metadata_restoration_unverified')
    live = guard.read_output((*guard.DOCKER, 'exec', web, 'cat', '/etc/hosts'))
    verify_metadata_hosts(original)
    verify_metadata_hosts(live)
    network_id = None
    if live != original:
        # Compare every byte except the IPv4 address field Docker regenerates
        # for this container's default hostname on the one Compose network.
        hostname = web[:12]
        config = container['Config']
        networks = container['NetworkSettings']['Networks']
        if (config['Hostname'] != hostname or config['Domainname'] != ''
                or set(networks) != {'wayfindr-self-hosting_default'}):
            raise ValueError('web_hosts_changed')
        network = networks['wayfindr-self-hosting_default']
        network_id = network['NetworkID']
        _, original_prefix, original_suffix = docker_hosts_address(original, hostname.encode('ascii'))
        live_address, live_prefix, live_suffix = docker_hosts_address(live, hostname.encode('ascii'))
        if (live_prefix != original_prefix or live_suffix != original_suffix
                or str(live_address) != network['IPAddress'] or not guard.HEX.fullmatch(network_id)):
            raise ValueError('web_hosts_changed')
    return hashlib.sha256(live).digest(), network_id


def source_context():
    stage = 'lane'
    try:
        clean_operation = PROOF / 'operator/operation-id.txt'
        if (budget.TOKEN.exists() or budget.TOKEN.is_symlink()
                or clean_operation.exists() or clean_operation.is_symlink()
                or budget.SPAN.read_text().strip() != 'failures'
                or guard.STORE.read_text().strip() != 'containerd'):
            raise ValueError('lane_context')
        stage = 'source_image'
        pair = json.loads(budget.PAIRS.read_bytes(), object_pairs_hook=guard.unique_object)['patch']
        source = receipt('source-image.json')
        source_index = pair['source_index']
        if ((pair['source_tag'], pair['target_tag']) != ('v1.7.0', 'v1.7.1')
                or (source['platform'], source['store']) != ('linux/amd64', 'containerd')
                or source['revision'] != pair['source_commit']
                or source['index_digest'] != source_index or source['local_image_id'] != source_index):
            raise ValueError('source_identity')

        stage = 'pull_receipts'
        pull = receipt('pull-refusal.json')
        terminal = receipt('pull-after-start-uncached.json')
        terminal_operation = terminal['operation']
        retained = pull['operation']
        operation_id = retained['operation_id']
        if not guard.UUID.fullmatch(operation_id):
            raise ValueError('operation_identity')
        stage = 'helper_status'
        status = json.loads(guard.read_output((guard.UPDATER, 'status', '--operation', operation_id, '--json')),
                            object_pairs_hook=guard.unique_object)
        generation, revision = status['generation'], status['revision']
        installation = (guard.INSTALL / '.updater-enrolled').read_text().strip()
        stage = 'pull_custody'
        if (pull['schema'] != 1 or pull['kind'] != 'pull_failure'
                or pull['helper_version'] != status['helper_version'] or status['helper_version'] != '0.11.0'
                or status['installation_id'] != installation or not guard.UUID.fullmatch(installation)
                or generation != pull['generation_after_proxy_clear']
                or status['operation']['request_id'] != retained['request_id']
                or pull['source_serving_verified'] is not True
                or pull['target_uncached_after_start'] is not True or pull['start_replayed'] is not False
                or pull['protective_archive_created'] is not False
                or terminal_operation != {key: retained[key] for key in terminal_operation}
                or (retained['phase'], retained['checkpoint'], retained['error']) !=
                   ('failed_safe', 'previous_serving_verified', 'artifact_verification_failed')
                or retained['mutation_started'] is not False or not guard.HEX.fullmatch(retained['plan_id'])
                or retained['requested_tag'] != pair['target_tag']
                or retained['source'] != {'version': '1.7.0', 'commit': pair['source_commit']}
                or retained['target'] != {'tag': pair['target_tag'], 'version': '1.7.1',
                                          'commit': pair['target_commit'], 'image_digest': pair['target_index']}
                or verify_retained_pull(status, terminal) != pull['generation']):
            raise ValueError('pull_custody')

        stage = 'recorded_roles'
        roles = receipt('source-roles-before.json')['roles']
        if (roles != receipt('source-roles-after.json')['roles'] or roles != pull['source_role_ids']
                or set(roles) != set(guard.APP_ROLES) or len(set(roles.values())) != len(guard.APP_ROLES)
                or not all(guard.HEX.fullmatch(container) for container in roles.values())):
            raise ValueError('source_roles')
        stage = 'running_roles'
        records = json.loads(guard.read_output((*guard.DOCKER, 'inspect', *roles.values())),
                             object_pairs_hook=guard.unique_object)
        by_id = {item['Id']: item for item in records}
        if len(records) != len(roles) or set(by_id) != set(roles.values()):
            raise ValueError('source_roles')
        runtime = []
        for role in guard.APP_ROLES:
            item = by_id[roles[role]]
            labels, state = item['Config']['Labels'], item['State']
            if (labels['com.docker.compose.service'] != role
                    or labels['com.docker.compose.project'] != 'wayfindr-self-hosting'
                    or labels['com.docker.compose.oneoff'].lower() != 'false'
                    or item['Image'] != source_index or state['Running'] is not True):
                raise ValueError('source_roles')
            runtime.append((item['Id'], state['StartedAt'], item['RestartCount']))

        stage = 'web_hosts'
        web = roles['web']
        hosts_binding = web_hosts_context(web, by_id[web])
        stage = 'daemon_proxy'
        if (PROXY.exists() or PROXY.is_symlink()
                or b'127.0.0.1:9' in guard.read_output(('systemctl', 'show', 'docker.service',
                                                         '--property=Environment', '--value'))):
            raise ValueError('pull_fault_not_cleared')
        return generation, revision, web, tuple(runtime), hosts_binding
    except CUSTODY_ERRORS:
        raise ContextUnverified(stage) from None


def fetch_headers(web):
    command = (*guard.DOCKER, 'exec', '-w', '/app/apps/server', web, *budget.WEB_CURL, URL)
    return budget.fetch_headers(command=command)


def main():
    try:
        original = source_context()
    except ContextUnverified as error:
        report_context('initial', error)
        print(f'{MARKER} context_unverified', file=sys.stderr)
        return 1
    _, _, web, _, _ = original

    def recheck(phase):
        try:
            if source_context() != original:
                raise ContextUnverified('context_changed')
        except ContextUnverified as error:
            report_context(phase, error)
            raise

    def fetch():
        recheck('before_probe')
        return fetch_headers(web)

    try:
        budget.verify(fetch=fetch)
    except budget.BudgetUnverified as error:
        reason = error.reason if error.reason in budget.PUBLIC_FAILURES else 'budget_unverified'
        print(f'{MARKER} {reason}', file=sys.stderr)
        return 1

    try:
        recheck('after_probe')
    except ContextUnverified:
        print(f'{MARKER} context_unverified', file=sys.stderr)
        return 1
    print(f'{MARKER} budget_verified')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
