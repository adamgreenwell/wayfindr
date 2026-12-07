#!/usr/bin/env python3
"""Wait briefly for Docker to expose unchanged source roles after either restart."""

from pathlib import Path
import subprocess
import sys
import time


COLLECTOR = Path('/root/m05-amd64/collect-source-roles.py')
PROOF = Path('/var/tmp/wayfindr-m01-proof')
STAGES = {'after_proxy', 'after_pull'}
ATTEMPTS = 6
DELAY_SECONDS = 2


def collect(run=subprocess.run, pause=time.sleep, receipt=None, stage='after_proxy'):
    """Retry only the original read-only assertion; never accept a partial receipt."""
    if stage not in STAGES:
        return False
    if receipt is None:
        receipt = PROOF / f'source-roles-{stage}.json'
    if receipt.exists() or receipt.is_symlink():
        return False
    for attempt in range(ATTEMPTS):
        try:
            result = run((sys.executable, str(COLLECTOR), stage),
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
    if len(sys.argv) == 1:
        stage = 'after_proxy'
    elif len(sys.argv) == 2:
        stage = sys.argv[1]
    else:
        stage = None
    raise SystemExit(0 if collect(stage=stage) else 1)
