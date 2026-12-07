#!/usr/bin/env python3
"""Wait once for a verified public metadata budget beside the CLI planner.

The read-only CLI planner uses unauthenticated GitHub API requests. A fresh
runner can inherit an exhausted public IP budget; the owner refusal still has
to come from that unchanged planner after the budget resets. Probe as the
same guest user that ran Plan, whether in the web container or on host PHP.
"""

import math
import re
import subprocess
import sys
import time


URL = 'https://api.github.com/repos/adamgreenwell/wayfindr/releases/tags/v1.7.2'
WEB = 'wayfindr-self-hosting-web-1'
MAX_WAIT = 65 * 60
# Curl synthesizes an HTTP/2 status line with a separator and no reason phrase.
STATUS = re.compile(r'HTTP/(?:1\.[01]|2|3) ([0-9]{3})(?: [ -~]{0,80})?\Z')


class Unverified(Exception):
    pass


def one(headers, name):
    values = headers.get(name, [])
    if len(values) != 1:
        raise Unverified()
    return values[0]


def response_headers(raw):
    if type(raw) is not bytes or len(raw) > 8192:
        raise Unverified()
    try:
        blocks = raw.decode('ascii').replace('\r\n', '\n').split('\n\n')
    except UnicodeError:
        raise Unverified() from None
    # A proxy may prepend a CONNECT response. Only the final HTTPS response
    # describes the public release endpoint's current rate budget.
    blocks = [block for block in blocks if block]
    if not blocks or any(not block.startswith('HTTP/') for block in blocks):
        raise Unverified()
    lines = blocks[-1].splitlines()
    status = STATUS.fullmatch(lines[0])
    if status is None:
        raise Unverified()
    headers = {}
    for line in lines[1:]:
        if ':' not in line or line.startswith((' ', '\t')):
            raise Unverified()
        name, value = line.split(':', 1)
        if not re.fullmatch(r'[A-Za-z0-9-]+', name):
            raise Unverified()
        headers.setdefault(name.lower(), []).append(value.strip())
    return int(status.group(1)), headers


def wait_seconds(raw, now):
    status, headers = response_headers(raw)
    if status in {200, 403}:
        if status == 200 and 'retry-after' in headers:
            raise Unverified()
        if one(headers, 'x-ratelimit-resource') != 'core' or one(headers, 'x-ratelimit-limit') != '60':
            raise Unverified()
        remaining = one(headers, 'x-ratelimit-remaining')
        if not re.fullmatch(r'[0-9]{1,2}', remaining) or int(remaining) > 60:
            raise Unverified()
        reset = one(headers, 'x-ratelimit-reset')
        if not re.fullmatch(r'[0-9]{10}', reset) or int(reset) <= now:
            raise Unverified()
        seconds = math.ceil(int(reset) - now + 5)
        if seconds > MAX_WAIT:
            raise Unverified()
        if status == 403 and remaining != '0':
            raise Unverified()
        if status == 200 and int(remaining) >= 3:
            return 0, 'budget_available'
        reason = 'core_reset'
    elif status == 429:
        retry_after = one(headers, 'retry-after')
        if not re.fullmatch(r'[0-9]{1,3}', retry_after):
            raise Unverified()
        if not 1 <= int(retry_after) <= 600:
            raise Unverified()
        seconds = int(retry_after) + 1
        reason = 'retry_after'
    else:
        raise Unverified()
    if not 1 <= seconds <= MAX_WAIT:
        raise Unverified()
    return seconds, reason


def probe_command(mode):
    curl = ['curl', '--disable', '--proto', '=https', '--tlsv1.2',
            '--silent', '--show-error', '--connect-timeout', '5', '--max-time', '20',
            '--max-redirs', '0', '--header', 'Accept: application/json',
            '--header', 'User-Agent: Wayfindr release planner',
            '--dump-header', '-', '--output', '/dev/null', URL]
    if mode == 'docker':
        return ['docker', 'exec', '-w', '/app/apps/server', WEB] + curl
    if mode == 'host-php':
        return ['runuser', '-u', 'www-data', '--'] + curl
    raise ValueError('Unsupported metadata probe mode.')


def main(mode='docker'):
    command = probe_command(mode)
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=25, check=False)
        if result.returncode != 0:
            raise Unverified()
        seconds, reason = wait_seconds(result.stdout, time.time())
    except (OSError, subprocess.TimeoutExpired, Unverified):
        print('M04_METADATA_WAIT reset_unverified', file=sys.stderr)
        return 1
    print('M04_METADATA_WAIT ' + reason, file=sys.stderr)
    if seconds:
        time.sleep(seconds)
    print('M04_METADATA_WAIT retry_permitted', file=sys.stderr)
    return 0


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--host-php']):
        raise SystemExit(2)
    raise SystemExit(main('host-php' if sys.argv[1:] else 'docker'))
