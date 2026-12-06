#!/usr/bin/env python3
"""Observe a populated M01 guest without exporting raw fixture or key data."""

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys


PROOF = Path("/var/tmp/wayfindr-m01-proof")
WEB = "wayfindr-self-hosting-web-1"
STAGES = {"before", "after_metadata", "after_pull", "after_preparation", "after_fault", "after", "post_erasure", "restored"}
HEX = re.compile(r"[0-9a-f]{64}\Z")


def run(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True, timeout=35).stdout


def php(script, stage):
    return json.loads(run("docker", "exec", "-w", "/app/apps/server", WEB,
                          "php", "/tmp/" + script, stage))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def keyed(key, value):
    return hmac.new(key, value, hashlib.sha256).hexdigest()


def main(stage):
    if stage not in STAGES or not PROOF.is_dir() or (PROOF / f"native-{stage}.json").exists():
        raise ValueError("stage_invalid")
    ip = (PROOF / "guest-ip").read_text().strip()
    if not re.fullmatch(r"[0-9.]+", ip):
        raise ValueError("guest_ip_invalid")
    source = f"{WEB}:/app/apps/server/storage/app/m01-private.json"
    private = PROOF / "private-state.json"
    run("docker", "cp", source, str(private))
    private.chmod(0o600)
    fixture = json.loads(private.read_text())
    key = base64.b64decode(fixture["run_key_b64"], validate=True)
    if len(key) != 32:
        raise ValueError("run_key_invalid")

    verified = php("m01-verify.php", stage)
    snapshot = php("m01-snapshot.php", stage)
    if (verified.get("stage") != stage or verified.get("passed") is not True
            or set(verified.get("checks", {})) != set(snapshot.get("digests", {}))
            or not all(value is True for value in verified["checks"].values())
            or snapshot.get("stage") != stage
            or not re.fullmatch(r"[0-9a-f]{16}", snapshot.get("run_id", ""))
            or set(snapshot.get("counts", {})) != set(snapshot.get("digests", {}))
            or not all(type(value) is int and value >= 1 for value in snapshot["counts"].values())
            or not all(HEX.fullmatch(value) for value in snapshot["digests"].values())):
        raise ValueError("fixture_observation_invalid")

    root_pem = Path("/usr/local/share/ca-certificates/wayfindr-m01-lab.crt").read_bytes()
    root_der = ssl.PEM_cert_to_DER_cert(root_pem.decode("ascii"))
    proxy = Path("/etc/caddy/Caddyfile").read_bytes()
    context = ssl.create_default_context()
    with socket.create_connection((ip, 8443), timeout=10) as connection:
        with context.wrap_socket(connection, server_hostname=ip) as tls:
            leaf_der = tls.getpeercert(binary_form=True)
    if not leaf_der:
        raise ValueError("verified_leaf_absent")
    with subprocess.Popen(["openssl", "s_client", "-connect", f"{ip}:8443",
                           "-showcerts", "-verify_ip", ip, "-verify_return_error"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as process:
        stdout, _ = process.communicate(timeout=15)
        if process.returncode:
            raise ValueError("verified_chain_unavailable")
    pem_certs = re.findall(rb"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", stdout, re.S)
    chain = [ssl.PEM_cert_to_DER_cert(item.decode("ascii")) for item in pem_certs]
    if not chain or chain[0] != leaf_der:
        raise ValueError("leaf_chain_mismatch")
    chain_sha = digest(b"".join(chain))
    internal = run("docker", "exec", WEB, "sha256sum", "/etc/frankenphp/Caddyfile").decode().split()[0]
    if not HEX.fullmatch(internal):
        raise ValueError("internal_proxy_unverified")
    response = run("curl", "--noproxy", "*", "--fail", "--silent", "--show-error",
                   "--max-time", "12", "--output", "/dev/null", "--write-out",
                   "%{http_code} %{ssl_verify_result}", f"https://{ip}:8443/up").decode()
    if response != "200 0":
        raise ValueError("origin_unverified")

    leaf_sha = digest(leaf_der)
    root_sha = digest(root_pem)
    proxy_sha = digest(proxy)
    tls_hmac = keyed(key, json.dumps([leaf_sha, root_sha, chain_sha], separators=(",", ":")).encode())
    proxy_hmac = keyed(key, proxy + internal.encode())
    invariants = {name: {"verified": True, "run_hmac": value,
                         "count": snapshot["counts"][name]}
                  for name, value in snapshot["digests"].items()}
    invariants["tls_certificates"] = {"verified": True, "run_hmac": tls_hmac, "count": 3}
    invariants["proxy_configuration"] = {"verified": True, "run_hmac": proxy_hmac, "count": 2}
    if len(invariants) != 9:
        raise ValueError("invariants_incomplete")

    data = {
        "stage": stage,
        "machine_id": Path("/etc/machine-id").read_text().strip(),
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "local_caddy_listener": True,
        "local_origin_route": True,
        "host_default_tls_verified": True,
        "host_https_status": 200,
        "host_leaf_der_sha256": leaf_sha,
        "host_root_pem_sha256": root_sha,
        "host_proxy_caddyfile_sha256": proxy_sha,
        "app_snapshot": {
            "stage": stage,
            "observed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "run_id": snapshot["run_id"],
            "erasure_state": "erased" if stage in {"post_erasure", "restored"} else "not_yet_erased",
            "tls_public_leaf_sha256": leaf_sha,
            "tls_public_chain_sha256": chain_sha,
            "tls_public_host_ca_sha256": digest(root_der),
            "proxy_host_caddyfile_run_hmac": proxy_hmac,
            "proxy_internal_caddyfile_sha256": internal,
            "invariants": invariants,
            "all_nine_verified": True,
        },
    }
    path = PROOF / f"native-{stage}.json"
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"stage": stage, "nine_invariants_verified": True, "host_tls_verified": True}))


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage")
        main(sys.argv[1])
    except Exception as error:
        reason = str(error) if isinstance(error, ValueError) else "observation_unavailable"
        print(json.dumps({"stage": sys.argv[1] if len(sys.argv) > 1 else None,
                          "verified": False, "reason": reason}), file=sys.stderr)
        raise SystemExit(1)
