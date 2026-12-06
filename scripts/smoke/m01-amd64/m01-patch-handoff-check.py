#!/usr/bin/env python3
"""Read-only private handoff validation for AMD64 M01 and M02 drills.

The directory and its contents remain private. Output deliberately excludes
keys, raw endpoints, fixture content, and hashes of secret-bearing files.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import ssl
import sys
import tarfile
import uuid

sys.dont_write_bytecode = True

SPAN = Path('/root/m01-amd64/span').read_text().strip()
if SPAN not in {'patch', 'minor', 'skipped', 'identity', 'failures', 'disk',
                'backup', 'network', 'restart', 'long', 'duplicate', 'conflict',
                'reboot', 'migration', 'm14', 'm15', 'stale', 'origin', 'realtime'}:
    raise ValueError('invalid AMD64 qualification span')
PAIR = json.loads(Path('/root/m01-amd64/release-pairs.json').read_text())[
    'patch' if SPAN in {'failures', 'disk', 'backup', 'network', 'duplicate', 'conflict'}
    else 'identity' if SPAN in {'restart', 'long', 'reboot', 'migration', 'm14', 'stale', 'origin', 'realtime'} else 'minor' if SPAN == 'm15' else SPAN]
SOURCE_VERSION = PAIR['source_tag'].removeprefix('v')
SOURCE_COMMIT = PAIR['source_commit']
SOURCE_INDEX = PAIR['source_index']
INVARIANTS = {
    "conversations", "local_attachments", "remote_attachments", "encrypted_settings",
    "application_key", "erasure_tombstones", "installation_identity", "tls_certificates",
    "proxy_configuration",
}
HEX = re.compile(r"[0-9a-f]{64}\Z")


class Invalid(Exception):
    pass


def require(ok: bool, code: str) -> None:
    if not ok:
        raise Invalid(code)


def read_json(path: Path) -> dict:
    require(path.is_file() and path.stat().st_size <= 2_000_000, "missing_json")
    value = json.loads(path.read_text())
    require(type(value) is dict, "invalid_json")
    return value


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def certificate_der_sha(pem: bytes) -> str:
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem.decode("ascii"))).hexdigest()


def caddy_root_from_tar(path: Path) -> tuple[bytes, int]:
    root = None
    files = 0
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            parts = PurePosixPath(name).parts
            require(not name.startswith("/") and ".." not in parts
                    and len(parts) >= 3 and parts[:3] == (".local", "share", "caddy")
                    and (member.isfile() or member.isdir()) and not member.issym()
                    and not member.islnk(), "unsafe_caddy_archive")
            if member.isfile():
                files += 1
                require(member.size <= 64 * 1024 * 1024, "unsafe_caddy_archive")
                if name == ".local/share/caddy/pki/authorities/local/root.crt":
                    stream = archive.extractfile(member)
                    require(stream is not None and member.size <= 1_000_000,
                            "root_certificate_missing")
                    root = stream.read()
    require(root is not None and files > 0, "root_certificate_missing")
    return root, files


def check_stage(base: Path, name: str) -> dict:
    value = read_json(base / f"native-{name}.json")
    app = value.get("app_snapshot")
    require(value.get("stage") == name and type(app) is dict
            and app.get("stage") == name and app.get("all_nine_verified") is True
            and type(app.get("invariants")) is dict
            and set(app["invariants"]) == INVARIANTS
            and all(v.get("verified") is True and HEX.fullmatch(v.get("run_hmac", ""))
                    for v in app["invariants"].values()), "stage_incomplete")
    require(app.get("tls_public_leaf_sha256") == value.get("host_leaf_der_sha256")
            and app.get("proxy_host_caddyfile_run_hmac") is not None,
            "stage_host_mismatch")
    return value


def check_source_stage_identity(stages: list[dict], span: str) -> None:
    before, after, erased = stages
    machines = [stage.get("machine_id") for stage in stages]
    boots = [stage.get("boot_id") for stage in stages]
    require(all(type(value) is str and value for value in machines + boots)
            and len(set(machines)) == 1
            and ((boots[0] != boots[1] and boots[1] == boots[2]) if span == "reboot"
                 else len(set(boots)) == 1)
            and len({stage["app_snapshot"].get("run_id") for stage in stages}) == 1
            and before["app_snapshot"].get("erasure_state") == "not_yet_erased"
            and after["app_snapshot"].get("erasure_state") == "not_yet_erased"
            and erased["app_snapshot"].get("erasure_state") == "erased",
            "stage_identity_mismatch")


def main(base: Path, operation_id: str) -> dict:
    require(base.is_dir() and str(uuid.UUID(operation_id)) == operation_id,
            "invalid_operation")
    receipt = read_json(base / "receipt.json")
    require(receipt.get("operation_id") == operation_id
            and receipt.get("source", {}).get("version") == SOURCE_VERSION
            and receipt.get("source", {}).get("commit") == SOURCE_COMMIT,
            "receipt_source_mismatch")
    archive = base / "archive.tar.gz"
    require(archive.is_file() and archive.stat().st_size == receipt.get("archive_bytes")
            and sha(archive) == receipt.get("archive_sha256"), "archive_binding_failed")

    keys = read_json(base / "keys.json")
    require(keys.get("schema") == 1 and keys.get("cipher") == "AES-256-CBC"
            and type(keys.get("current")) is str and type(keys.get("previous")) is list
            and len(keys["previous"]) == 1, "keys_invalid")
    raw_keys = []
    for encoded in [keys["current"], *keys["previous"]]:
        require(type(encoded) is str and encoded.startswith("base64:"), "keys_invalid")
        raw = base64.b64decode(encoded[7:], validate=True)
        require(len(raw) == 32, "keys_invalid")
        raw_keys.append(raw)
    fingerprints = sorted({hashlib.sha256(key).hexdigest() for key in raw_keys})
    require(keys.get("fingerprints") == fingerprints, "keys_invalid")

    verifier = base / "protection_archive.py"
    require(verifier.is_file()
            and sha(verifier) == "50a7f3a68845a63d5716d5338e1a104f065171f034e71b3e7d1d3af1deb92944",
            "archive_verifier_mismatch")
    spec = importlib.util.spec_from_file_location("protection_archive", verifier)
    require(spec is not None and spec.loader is not None, "archive_verifier_mismatch")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    facts = module.verify_archive(archive, receipt, fingerprints)
    require(facts["source"]["version"] == SOURCE_VERSION
            and facts["external_attachment_disks"] >= 1
            and facts["local_attachment_files"] >= 2, "archive_coverage_incomplete")

    image = read_json(base / "source-image.json")
    require(image.get("index_digest") == SOURCE_INDEX
            and image.get("revision") == SOURCE_COMMIT
            and image.get("platform") == "linux/amd64"
            and image.get("store") == ("classic overlay2" if Path('/root/m01-amd64/store').read_text().strip() == "classic" else "containerd")
            and isinstance(image.get("platform_manifest_digest"), str)
            and isinstance(image.get("config_digest"), str), "source_image_mismatch")

    before = check_stage(base, "before")
    after = check_stage(base, "after")
    erased = check_stage(base, "post_erasure")
    stages = [before, after, erased]
    check_source_stage_identity(stages, SPAN)
    for name in INVARIANTS - {"erasure_tombstones"}:
        require(len({stage["app_snapshot"]["invariants"][name]["run_hmac"]
                     for stage in stages}) == 1, "invariant_drift")
    require(before["app_snapshot"]["invariants"]["erasure_tombstones"]["run_hmac"]
            == after["app_snapshot"]["invariants"]["erasure_tombstones"]["run_hmac"],
            "erasure_before_after_drift")
    for field in ("host_leaf_der_sha256", "host_root_pem_sha256",
                  "host_proxy_caddyfile_sha256"):
        require(len({stage[field] for stage in stages}) == 1, "host_tls_proxy_drift")

    caddyfile = base / "source-Caddyfile"
    root_file = base / "source-host-root.crt"
    caddy_archive = base / "source-caddy-private-before.tar.gz"
    require(all(path.is_file() for path in (caddyfile, root_file, caddy_archive))
            and sha(caddyfile) == before["host_proxy_caddyfile_sha256"]
            and sha(root_file) == before["host_root_pem_sha256"],
            "host_proxy_custody_mismatch")
    frozen_root, caddy_files = caddy_root_from_tar(caddy_archive)
    require(hashlib.sha256(frozen_root).hexdigest() == sha(root_file)
            and certificate_der_sha(frozen_root)
            == before["app_snapshot"]["tls_public_host_ca_sha256"],
            "host_ca_custody_mismatch")
    seaweed = base / "seaweedfs-4.55-linux-amd64.tar.gz"
    require(seaweed.is_file() and sha(seaweed)
            == "f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c",
            "s3_server_artifact_mismatch")
    password = base / "operator-password.txt"
    require(password.is_file() and 20 <= password.stat().st_size <= 128
            and b"\n" not in password.read_bytes(), "operator_credential_missing")

    fixture = read_json(base / "m01-private.json")
    erasure_id = fixture.get("erasure_receipt")
    require(fixture.get("schema") == 1 and type(erasure_id) is str
            and str(uuid.UUID(erasure_id)) == erasure_id, "latest_erasure_missing")
    run_key = base64.b64decode(fixture.get("run_key_b64", ""), validate=True)
    require(len(run_key) == 32, "fixture_run_key_invalid")
    for name in ("survivor_local", "victim_local", "survivor_remote", "victim_remote"):
        record = fixture.get("attachments", {}).get(name)
        require(type(record) is dict and type(record.get("key")) is str
                and record["key"].startswith(f"m01/{before['app_snapshot']['run_id']}/")
                and record.get("disk") == ("attachments-s3" if "remote" in name else "attachments"),
                "fixture_binary_missing")
        payload = base64.b64decode(record.get("bytes_b64", ""), validate=True)
        require(len(payload) > 0 and hmac.compare_digest(
            hmac.new(run_key, payload, hashlib.sha256).hexdigest(), record.get("bytes_hmac", "")),
            "fixture_binary_invalid")
    ledger = read_json(base / "erasure-ledger.json")
    require(ledger.get("receipt") == erasure_id
            and type(ledger.get("site_public_key")) is str
            and hmac.compare_digest(hmac.new(run_key, ledger["site_public_key"].encode(), hashlib.sha256).hexdigest(),
                                    fixture.get("site_public_key_hmac", ""))
            and ledger.get("erased_visitor_id") == fixture["people"]["victim"]["visitor_id"],
            "latest_erasure_mismatch")

    manifest = read_json(base / "handoff-files.json")
    require(type(manifest.get("files")) is dict, "handoff_manifest_missing")
    expected_files = {
        "archive.tar.gz", "receipt.json", "keys.json", "protection_archive.py",
        "source-image.json", "native-before.json", "native-after.json",
        "native-post_erasure.json", "source-caddy-private-before.tar.gz",
        "source-Caddyfile", "source-host-root.crt", "m01-private.json",
        "erasure-ledger.json",
        "seaweedfs-4.55-linux-amd64.tar.gz",
        "operator-password.txt",
    }
    require(set(manifest["files"]) == expected_files
            and {path.name for path in base.iterdir()} == expected_files | {"handoff-files.json"}
            and all(path.is_file() and not path.is_symlink() for path in base.iterdir()),
            "handoff_manifest_missing")
    for name, expected in manifest["files"].items():
        require(type(name) is str and "/" not in name and name != "handoff-files.json"
                and HEX.fullmatch(expected) and sha(base / name) == expected,
                "handoff_file_mismatch")
    return {"handoff_valid": True, "source_version": SOURCE_VERSION,
            "source_commit": SOURCE_COMMIT, "archive_sha256": receipt["archive_sha256"],
            "archive_bytes": receipt["archive_bytes"], "local_binary_files": facts["local_attachment_files"],
            "remote_disks": facts["external_attachment_disks"], "caddy_private_files": caddy_files,
            "source_stages_checked": 3, "nine_stage_invariants_checked": True,
            "latest_erasure_recorded": True}


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 3, "usage")
        print(json.dumps(main(Path(sys.argv[1]), sys.argv[2]), sort_keys=True))
    except Exception as error:
        code = error.args[0] if isinstance(error, Invalid) and error.args else "handoff_invalid"
        print(json.dumps({"handoff_valid": False, "reason": code}, sort_keys=True), file=sys.stderr)
        raise SystemExit(1)
