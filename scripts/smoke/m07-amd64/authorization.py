"""Private, guest-local reuse of an M07 operator's recent authorization."""

import json
import os
from pathlib import Path
import stat
import tempfile
import time
from typing import Callable


MAX_COOKIE_BYTES = 32768
PROOF_LIFETIME_SECONDS = 300
RENEW_BEFORE_SECONDS = 15


def _private_file(path: Path, maximum: int) -> bytes:
    details = path.lstat()
    if (not stat.S_ISREG(details.st_mode) or details.st_mode & 0o077
            or not 0 < details.st_size <= maximum):
        raise ValueError("private M07 file is invalid")
    return path.read_bytes()


def reusable(path: Path, *, now: int | None = None) -> bool:
    """The marker only avoids another password check; the server still authorizes writes."""
    if not path.exists():
        return False
    value = json.loads(_private_file(path, 128))
    if not isinstance(value, dict) or set(value) != {"schema", "expires_at"}:
        raise ValueError("M07 authorization marker is invalid")
    current = int(time.time()) if now is None else now
    expiry = value["expires_at"]
    if (value["schema"] != 1 or type(expiry) is not int
            or expiry > current + PROOF_LIFETIME_SECONDS + 1):
        raise ValueError("M07 authorization marker is invalid")
    return expiry > current + RENEW_BEFORE_SECONDS


def record(path: Path, expires_at: int, *, now: int | None = None) -> None:
    current = int(time.time()) if now is None else now
    if (type(expires_at) is not int or not current < expires_at
            or expires_at > current + PROOF_LIFETIME_SECONDS + 1):
        raise ValueError("M07 authorization expiry is invalid")
    if path.exists():
        _private_file(path, 128)
    descriptor, temporary = tempfile.mkstemp(prefix=".m07-authorization-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump({"schema": 1, "expires_at": expires_at}, stream)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def ensure_recent(path: Path, authenticate: Callable[[], int], *, now: int | None = None) -> bool:
    """Return whether a password proof was needed for this operator session."""
    if reusable(path, now=now):
        return False
    record(path, authenticate(), now=now)
    return True


def handoff_cookie(source: Path, destination: Path) -> None:
    """Keep the freshly authorized session in the primary private workdir."""
    content = _private_file(source, MAX_COOKIE_BYTES)
    if destination.exists():
        _private_file(destination, MAX_COOKIE_BYTES)
    descriptor, temporary = tempfile.mkstemp(prefix=".m07-cookie-", dir=destination.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
