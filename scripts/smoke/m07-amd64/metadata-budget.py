#!/usr/bin/env python3
"""Gate one M07 conflict lane on the source web container's anonymous GitHub budget.

The probe reads only response headers from the same container that runs the
published planner. It never supplies credentials or substitutes metadata for
the planner's own release and tag verification.
"""

import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time


URL = 'https://api.github.com/repos/adamgreenwell/wayfindr/releases/tags/v1.7.2'
TOKEN = Path('/root/m01-amd64/github-api-token')
SPAN = Path('/root/m01-amd64/span')
PAIRS = Path('/root/m01-amd64/release-pairs.json')
OPERATION_ID = Path('/var/tmp/wayfindr-m01-proof/operator/operation-id.txt')
WEB = 'wayfindr-self-hosting-web-1'
REQUIRED_REMAINING = 44  # Reserve 24 for M07 requests and 20 for shared egress.
MAX_WAIT = 65 * 60
MAX_HEADERS = 8192
STATUS = re.compile(r'HTTP/(?:1\.[01]|2|3) ([0-9]{3})(?: [ -~]{0,80})?\Z')
NAME = re.compile(r'[A-Za-z0-9-]+\Z')
NUMBER = re.compile(r'(?:0|[1-9][0-9]{0,10})\Z')
DOCKER = ('/usr/bin/docker', '--host', 'unix:///var/run/docker.sock',
          '--config', '/etc/wayfindr-updater/docker')
WEB_CURL = ('curl', '--disable', '--proto', '=https',
            '--tlsv1.2', '--silent', '--show-error', '--connect-timeout', '5',
            '--max-time', '20', '--max-redirs', '0', '--max-filesize', '2000000',
            '--header', 'Accept: application/json',
            '--header', 'User-Agent: Wayfindr release planner',
            '--dump-header', '-', '--output', '/dev/null')
CURL = (*DOCKER, 'exec', '-w', '/app/apps/server', WEB, *WEB_CURL, URL)
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}


class BudgetUnverified(Exception):
    def __init__(self, reason=None):
        super().__init__()
        self.reason = reason


PUBLIC_FAILURES = frozenset({
    'first_probe_invalid', 'reset_wait_failed',
    'first_low_second_invalid', 'first_low_second_low',
})


def context_verified():
    if (TOKEN.exists() or TOKEN.is_symlink() or OPERATION_ID.exists() or OPERATION_ID.is_symlink()
            or SPAN.read_text().strip() != 'conflict'):
        raise BudgetUnverified()
    pair = json.loads(PAIRS.read_text())['patch']
    if pair['source_tag'] != 'v1.7.0' or pair['target_tag'] != 'v1.7.1':
        raise BudgetUnverified()


def headers(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_HEADERS:
        raise BudgetUnverified()
    try:
        value = raw.decode('ascii')
    except UnicodeError:
        raise BudgetUnverified() from None
    if '\r' in value.replace('\r\n', ''):
        raise BudgetUnverified()
    value = value.replace('\r\n', '\n')
    if not value.endswith('\n\n') or value.count('\n\n') != 1:
        # A second response block could come from an unexpected proxy.
        raise BudgetUnverified()
    lines = value[:-2].split('\n')
    match = STATUS.fullmatch(lines[0])
    if match is None:
        raise BudgetUnverified()
    fields = {}
    for line in lines[1:]:
        if ':' not in line or line.startswith((' ', '\t')):
            raise BudgetUnverified()
        name, item = line.split(':', 1)
        if NAME.fullmatch(name) is None or any(ord(char) < 32 or ord(char) > 126 for char in item):
            raise BudgetUnverified()
        fields.setdefault(name.lower(), []).append(item.strip())
    return int(match.group(1)), fields


def only(fields, name):
    values = fields.get(name, [])
    if len(values) != 1:
        raise BudgetUnverified()
    return values[0]


def decision(raw, now):
    status, fields = headers(raw)
    if status not in {200, 403, 429} or only(fields, 'x-ratelimit-resource') != 'core':
        raise BudgetUnverified()
    limit = only(fields, 'x-ratelimit-limit')
    used = only(fields, 'x-ratelimit-used')
    remaining = only(fields, 'x-ratelimit-remaining')
    reset = only(fields, 'x-ratelimit-reset')
    if any(NUMBER.fullmatch(value) is None for value in (limit, used, remaining, reset)):
        raise BudgetUnverified()
    if (int(limit) != 60 or int(used) + int(remaining) != 60
            or not 1_000_000_000 <= int(reset) <= 9_999_999_999):
        raise BudgetUnverified()
    # A healthy-looking counter with a stale or implausibly distant reset is
    # contradictory too. Check its window before accepting a ready response.
    if int(reset) <= now:
        raise BudgetUnverified()
    seconds = math.ceil(int(reset) - now + 5)
    if not 1 <= seconds <= MAX_WAIT:
        raise BudgetUnverified()
    if status == 200 and 'retry-after' in fields:
        # A retry signal contradicts a successful, immediately usable budget.
        raise BudgetUnverified()
    if status == 200 and int(remaining) >= REQUIRED_REMAINING:
        return 0
    if status != 200 and remaining != '0':
        # A 403/429 with available core budget may be a secondary limit.
        raise BudgetUnverified()
    retry_after = fields.get('retry-after')
    if retry_after is not None:
        value = only(fields, 'retry-after')
        if NUMBER.fullmatch(value) is None or int(value) > seconds:
            raise BudgetUnverified()
    return seconds


def fetch_headers(run=subprocess.run, *, command=CURL):
    try:
        result = run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, env=ENV, timeout=25, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise BudgetUnverified() from None
    if result.returncode != 0:
        raise BudgetUnverified()
    return result.stdout


def verify(fetch=fetch_headers, clock=time.time, sleep=time.sleep):
    try:
        first = decision(fetch(), clock())
    except Exception:
        raise BudgetUnverified('first_probe_invalid') from None
    if first == 0:
        return
    try:
        sleep(first)
    except Exception:
        raise BudgetUnverified('reset_wait_failed') from None
    try:
        second = decision(fetch(), clock())
    except Exception:
        raise BudgetUnverified('first_low_second_invalid') from None
    if second != 0:
        raise BudgetUnverified('first_low_second_low')


def main():
    try:
        context_verified()
    except Exception:
        print('M07_METADATA_BUDGET context_unverified', file=sys.stderr)
        return 1
    try:
        verify()
    except Exception as error:
        reason = error.reason if isinstance(error, BudgetUnverified) else None
        if type(reason) is not str or reason not in PUBLIC_FAILURES:
            reason = 'budget_unverified'
        print(f'M07_METADATA_BUDGET {reason}', file=sys.stderr)
        return 1
    print('M07_METADATA_BUDGET budget_verified')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
