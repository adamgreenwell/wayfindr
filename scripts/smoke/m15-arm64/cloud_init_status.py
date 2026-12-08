"""Check that Lima's pinned Ubuntu guest finished cloud-init."""

import json
import sys


LIMA_DEPRECATIONS = {
    "DEPRECATED": [
        "Deprecated cloud-config provided: users.0.ssh-authorized-keys:  "
        "Deprecated in version 18.3. Use **ssh_authorized_keys** instead., "
        "users.0.uid:  Changed in version 22.3. The use of ``string`` type is "
        "deprecated. Use an ``integer`` instead."
    ],
}


def boot_complete(exit_code: int, status: object) -> bool:
    if not isinstance(status, dict) or not (
        status.get("status") == "done"
        and status.get("datasource") == "nocloud"
        and status.get("errors") == []
    ):
        return False
    if exit_code == 0:
        return status.get("extended_status") == "done" and status.get("recoverable_errors") == {}
    return (
        exit_code == 2
        and status.get("extended_status") == "degraded done"
        and status.get("recoverable_errors") == LIMA_DEPRECATIONS
    )


if __name__ == "__main__":
    try:
        result = boot_complete(int(sys.argv[1]), json.load(sys.stdin))
    except (IndexError, ValueError, RecursionError):
        result = False
    raise SystemExit(0 if result else 1)
