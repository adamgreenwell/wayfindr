#!/usr/bin/env python3
"""Run the published observer unchanged and classify unexpected failures safely."""

import importlib.util
import json
from pathlib import Path
import sys
import traceback


DISTRIBUTION = Path('/root/wayfindr-v1.7.0-distribution')
OBSERVER = DISTRIBUTION / 'scripts/smoke/managed-update-vm.py'
SAFE_CLASSES = {
    'AttributeError', 'ConnectionError', 'FileNotFoundError', 'IndexError',
    'KeyError', 'OSError', 'PermissionError', 'RuntimeError', 'TimeoutError',
    'TypeError', 'UnicodeError', 'ValueError',
}


def main():
    spec = importlib.util.spec_from_file_location('m01_published_observer', OBSERVER)
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)
    diagnostic = None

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
    if result == 1 and diagnostic is not None:
        print(json.dumps({'schema': 1, 'qualification': False, 'status': 'blocked',
                          'reason': 'observation_unavailable', **diagnostic}, sort_keys=True))
    return result


if __name__ == '__main__':
    raise SystemExit(main())
