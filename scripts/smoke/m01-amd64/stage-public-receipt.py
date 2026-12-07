#!/usr/bin/env python3
"""Validate a private VM receipt before moving it into the uploaded directory."""

import json
import os
from pathlib import Path
import sys


MAX_RECEIPT_BYTES = 1024 * 1024
MAX_WSS_BYTES = 1024
WSS_STAGES = {
    "restored-wss.json": "independent_restore",
    "cold-boot-wss.json": "independent_restore_cold_boot",
    "updated-source-wss.json": "updated_source",
    "refused-source-wss.json": "refused_source",
    "refused-metadata-wss.json": "refused_metadata",
}
WSS_KEYS = {
    "stage", "configured_wss", "private_subscription_authenticated",
    "published_nonce_received", "peer_verification",
    "user_session_broadcast_authorization_covered",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError("non-JSON numeric constant")


def validate(source: Path, name: str) -> None:
    if not name.endswith(".json") or not name[:-5] or not all(
        char.isascii() and (char.islower() or char.isdigit() or char in "_-")
        for char in name[:-5]
    ):
        raise ValueError("invalid receipt name")
    raw = source.read_bytes()
    if not raw or len(raw) > (MAX_WSS_BYTES if name.endswith("-wss.json") else MAX_RECEIPT_BYTES):
        raise ValueError("invalid receipt size")
    record = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
    if name.endswith("-wss.json"):
        if name not in WSS_STAGES or not isinstance(record, dict) or set(record) != WSS_KEYS:
            raise ValueError("invalid WSS receipt shape")
        if record["stage"] != WSS_STAGES[name] or any(
            record[key] is not True for key in (
                "configured_wss", "private_subscription_authenticated",
                "published_nonce_received", "peer_verification"
            )
        ) or record["user_session_broadcast_authorization_covered"] is not False:
            raise ValueError("invalid WSS receipt values")


def stage(source: Path, destination: Path) -> None:
    validate(source, destination.name)
    if destination.exists() or not destination.parent.is_dir():
        raise ValueError("public receipt destination unavailable")
    os.replace(source, destination)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise ValueError("expected private source and public destination")
        stage(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError, TypeError, UnicodeError):
        print("Public receipt validation failed.", file=sys.stderr)
        sys.exit(1)
