#!/usr/bin/env python3
"""Run published observer actions unchanged and classify unexpected failures safely."""

import importlib.util
import json
from pathlib import Path
import sys
import traceback


SPAN = Path('/root/m01-amd64/span').read_text().strip()
DISTRIBUTION = Path('/root/wayfindr-target-distribution' if SPAN in {'skipped', 'identity', 'restart', 'long', 'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'}
                    else '/root/wayfindr-source-distribution')
OBSERVER = DISTRIBUTION / 'scripts/smoke/managed-update-vm.py'
FETCH_MODULE = Path('/root/m01-amd64/scoped-public-fetch.py')
TOKEN_PATH = Path('/root/m01-amd64/github-api-token')
SAFE_CLASSES = {
    'AttributeError', 'ConnectionError', 'FileNotFoundError', 'IndexError',
    'KeyError', 'OSError', 'PermissionError', 'RuntimeError', 'TimeoutError',
    'TypeError', 'UnicodeError', 'ValueError',
}


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else None
    if action not in {'adopt', 'snapshot'}:
        raise SystemExit('Expected adopt or snapshot observer action.')
    token = None
    fetch_module = None
    if action == 'adopt':
        # The published assessor accepts a fetch callback. The checked-out fetch
        # implementation supports API-only auth and retains the same URL, redirect,
        # timeout and body bounds. Remove the guest credential before Plan.
        token = TOKEN_PATH.read_text(encoding='ascii') or None
        TOKEN_PATH.unlink()
        fetch_spec = importlib.util.spec_from_file_location('m01_scoped_public_fetch', FETCH_MODULE)
        fetch_module = importlib.util.module_from_spec(fetch_spec)
        fetch_spec.loader.exec_module(fetch_module)
    spec = importlib.util.spec_from_file_location('m01_published_observer', OBSERVER)
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)
    diagnostic = None
    gate_reasons = []

    original_module = observer.module if action == 'adopt' else None

    def scoped_module(name):
        nonlocal gate_reasons
        loaded = original_module(name)
        if name == 'update_vm_preflight':
            original_assess = loaded.assess

            def scoped_assess(source, target, fetch=None, *, helper_tag=None):
                nonlocal gate_reasons
                scoped_fetch = fetch or (lambda url: fetch_module.public_fetch(url, api_token=token))
                report = original_assess(source, target, scoped_fetch, helper_tag=helper_tag)
                if report.get('status') == 'blocked':
                    gate_reasons = [{'code': item['code'], 'role': item['role']}
                                    for item in report.get('reasons', [])
                                    if isinstance(item, dict)
                                    and item.get('code') in loaded.REASONS
                                    and item.get('role') in {'source', 'target', 'helper', 'pair'}][:3]
                return report

            loaded.assess = scoped_assess
        return loaded

    if action == 'adopt':
        observer.module = scoped_module

    def trace(frame, event, detail):
        nonlocal diagnostic
        if event == 'call':
            return trace if (frame.f_code.co_name == 'main'
                             and frame.f_code.co_filename == str(OBSERVER)) else None
        if event == 'exception':
            kind, _, stack = detail
            if not issubclass(kind, observer.Refusal):
                name = kind.__name__ if kind.__name__ in SAFE_CLASSES else 'Exception'
                site = None
                for entry in reversed(traceback.extract_tb(stack)):
                    path = Path(entry.filename)
                    if path.is_relative_to(DISTRIBUTION):
                        relative = path.relative_to(DISTRIBUTION)
                        if relative.parts[:2] in (('scripts', 'smoke'), ('scripts', 'self-host')):
                            site = f'{relative}:{entry.lineno}'
                            break
                diagnostic = {'exception_class': name, 'site': site}
        return trace

    sys.settrace(trace)
    try:
        result = observer.main(sys.argv[1:])
    finally:
        sys.settrace(None)
    if result == 1 and gate_reasons:
        print(json.dumps({'schema': 1, 'qualification': False, 'status': 'blocked',
                          'reason': 'published_artifacts_unavailable',
                          'gate_reasons': gate_reasons}, sort_keys=True))
    if result == 1 and diagnostic is not None:
        print(json.dumps({'schema': 1, 'qualification': False, 'status': 'blocked',
                          'reason': 'observation_unavailable', **diagnostic}, sort_keys=True))
    return result


if __name__ == '__main__':
    raise SystemExit(main())
