#!/usr/bin/env python3
"""Wait briefly for Docker to expose the unchanged source roles after restart."""

from pathlib import Path
import subprocess
import sys
import time


COLLECTOR = Path('/root/m05-amd64/collect-source-roles.py')
RECEIPT = Path('/var/tmp/wayfindr-m01-proof/source-roles-after_proxy.json')
ATTEMPTS = 6
DELAY_SECONDS = 2


def collect(run=subprocess.run, pause=time.sleep, receipt=RECEIPT):
    """Retry only the original read-only assertion; never accept a partial receipt."""
    if receipt.exists() or receipt.is_symlink():
        return False
    for attempt in range(ATTEMPTS):
        try:
            result = run((sys.executable, str(COLLECTOR), 'after_proxy'),
                         check=False, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            result = None
        if result is not None and result.returncode == 0:
            return receipt.is_file() and not receipt.is_symlink()
        if receipt.exists() or receipt.is_symlink():
            return False
        if attempt < ATTEMPTS - 1:
            pause(DELAY_SECONDS)
    return False


if __name__ == '__main__':
    raise SystemExit(0 if collect() else 1)
