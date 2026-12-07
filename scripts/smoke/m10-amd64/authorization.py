"""Keep one recent M10 password proof across separate disposable operations."""

import json
import os
from pathlib import Path
import stat
import tempfile
import time
from typing import Callable


MARKER = 'm10-authorization.json'
FILES = ('cookies.txt', MARKER)


def _private(path: Path, maximum: int) -> bytes:
    detail = path.lstat()
    if (not stat.S_ISREG(detail.st_mode) or detail.st_mode & 0o077
            or not 0 < detail.st_size <= maximum):
        raise ValueError('M10 session file is invalid')
    return path.read_bytes()


def _replace_private(path: Path, content: bytes) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix='.m10-session-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def ensure_recent(path: Path, authenticate: Callable[[], int], *, now: int | None = None) -> bool:
    """The marker saves a password request; the server still checks every write."""
    current = int(time.time()) if now is None else now
    if path.exists():
        value = json.loads(_private(path, 128))
        if not isinstance(value, dict) or set(value) != {'schema', 'expires_at'}:
            raise ValueError('M10 proof marker is invalid')
        expiry = value['expires_at']
        if value['schema'] != 1 or type(expiry) is not int or expiry > current + 301:
            raise ValueError('M10 proof marker is invalid')
        if expiry > current + 15:
            return False
    expiry = authenticate()
    # The server starts the proof lifetime after reauthentication, which can
    # take several seconds. Bound its expiry using the clock after the call.
    completed = int(time.time()) if now is None else now
    if (type(expiry) is not int or completed < current
            or not completed < expiry <= completed + 301):
        raise ValueError('M10 proof expiry is invalid')
    _replace_private(path, json.dumps({'schema': 1, 'expires_at': expiry}).encode() + b'\n')
    return True


def handoff(source: Path, destination: Path) -> None:
    """Copy only the private cookie and expiry into the next operation's workdir."""
    for name in FILES:
        maximum = 32768 if name == 'cookies.txt' else 128
        content = _private(source / name, maximum)
        target = destination / name
        if target.exists():
            _private(target, maximum)
        _replace_private(target, content)
