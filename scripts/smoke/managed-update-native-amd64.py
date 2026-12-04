#!/usr/bin/env python3
"""Observe one pinned published patch on a fresh GitHub-hosted AMD64 systemd VM."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import ssl
import stat
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, ProxyHandler, Request, build_opener
from uuid import UUID, uuid4


ROOT = Path(__file__).resolve().parents[2]
LAB = Path("/root/wayfindr-native-amd64")
INSTALLATION = Path("/opt/wayfindr")
ENV_FILE = INSTALLATION / ".env"
DAEMON_DATA = Path("/var/lib/wayfindr-native-docker")
CONTAINERD_DATA = Path("/var/lib/wayfindr-native-containerd")
IMAGE = "ghcr.io/adamgreenwell/wayfindr"
SOURCE = {
    "tag": "v1.7.0", "version": "1.7.0",
    "commit": "4b9c621da22c8528173fb585d324ba4afd958f19",
    "image_digest": "sha256:d7e7903b0cbfcc6e7f5c29f72cd673e73baca136c4940c049083f7aa6e2c2840",
}
TARGET = {
    "tag": "v1.7.1", "version": "1.7.1",
    "commit": "c47a3d6f342d4ba98c11b1e7353942320b45f0ec",
    "image_digest": "sha256:7c9a2ded545981b0ec99377cb4ee24799212482c4f22045ccde4b539663643d1",
}
HELPER = "0.11.0"
DOCKER_VERSION = "29.1.3"
COMPOSE_VERSION = "5.8.1"
IP = "192.168.243.1"
PORT = 8443
ORIGIN = f"https://{IP}:{PORT}"
PROJECT = "wayfindr-self-hosting"
DOCKER = ["/usr/bin/docker", "--host", "unix:///var/run/docker.sock"]
COMPOSE = DOCKER + ["compose", "--project-directory", str(INSTALLATION), "--env-file", str(ENV_FILE),
                    "-f", str(INSTALLATION / "compose.yml")]
OVERLAY = COMPOSE + ["-f", str(INSTALLATION / "compose.updater.yml")]
APP = ("web", "queue", "backup-queue", "scheduler", "reverb")
DEPS = ("postgres", "redis")
BUNDLE = "/app/apps/server/storage/wayfindr-lab-ca-bundle.crt"
PUBLISHED = "https://github.com/adamgreenwell/wayfindr.git"
SAFE_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8", "HOME": str(LAB),
            "DEBIAN_FRONTEND": "noninteractive", "GIT_TERMINAL_PROMPT": "0"}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
HEX = re.compile(r"[0-9a-f]{64}")
TERMINAL = {"succeeded", "failed_safe", "recovery_required", "cancelled", "completed"}


class Blocked(Exception):
    """Contains only a fixed reason suitable for a public receipt."""


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def run(command, *, timeout=45):
    # Installer and Docker diagnostics can contain secrets. Never print output or exception data.
    return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=SAFE_ENV, timeout=timeout, check=True).stdout.decode().strip()


def docker_setup_run(step, command, *, timeout=45):
    # These static step names locate a pre-Start provisioning failure without
    # publishing command output, host details or any later application secrets.
    try:
        return run(command, timeout=timeout)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        raise Blocked(f"docker_setup_{step}_failed") from None


def source_setup_step(step, operation):
    # Keep pre-Start command output and exception data out of public receipts.
    try:
        return operation()
    except Blocked:
        raise
    except Exception:
        raise Blocked(f"source_setup_{step}_failed") from None


def source_setup_run(step, command, *, timeout=45):
    return source_setup_step(step, lambda: run(command, timeout=timeout))


# The published enrollment CLI emits fixed, operator-safe refusals. Only these
# exact lines may affect a public diagnostic receipt; subprocess output remains
# private to this process and all unrecognized text collapses to "unknown".
ENROLLMENT_REFUSALS = {
    "Managed paths must be absolute and canonical.": "trusted_path_invalid",
    "A required trusted managed path is absent.": "trusted_path_absent",
    "Managed paths and their ancestors cannot be symlinks.": "trusted_path_symlink",
    "Managed paths and every ancestor must be root-owned and not group/other writable.": "trusted_path_ownership",
    "A managed path ancestor is not a directory.": "trusted_path_ancestor",
    "A managed input must be a regular file.": "trusted_path_type",
    "Enrollment requires root on a supported Linux systemd host.": "host_unsupported",
    "Python 3.11 or newer is required.": "python_unsupported",
    "A running systemd host is required.": "systemd_unavailable",
    "The helper requires /usr/bin/python3.": "python_missing",
    "Managed helpers support Linux amd64 and arm64 only.": "architecture_unsupported",
    "Host validation failed; inspect Docker or systemd directly for details.": "host_validation",
    "A required host validation command failed or timed out.": "host_command",
    "Host validation returned malformed metadata.": "host_metadata",
    "Enrollment accepts the reviewed official Compose file byte-for-byte; custom Compose remains externally managed.": "compose_mismatch",
    "Docker security configuration cannot be verified.": "docker_security",
    "Rootless Docker and user namespace remapping are not qualified for managed enrollment.": "docker_rootless",
    "The official Compose project could not be verified.": "compose_project",
    "The official web service could not be verified.": "compose_web",
    "An exact stable official release image is required; floating or custom images remain externally managed.": "image_reference",
    "The installed image identity cannot be verified.": "image_identity",
    "The official non-root application image user cannot be verified.": "image_user",
    "The installed image platform is unsupported.": "image_platform",
    "The installed image platform differs from the host.": "image_architecture",
    "All application services must use the same official non-root image.": "service_image",
    "All official application services must already be running.": "service_not_running",
    "Running application service metadata cannot be verified.": "service_metadata",
    "Running application service metadata is malformed.": "service_metadata_malformed",
    "Running containers differ from the reviewed official installation.": "service_identity",
    "Running application user mapping cannot be verified.": "service_user",
    "Running application process identity cannot be verified.": "process_identity",
    "The application must map directly to host UID:GID 1000:1000.": "process_user",
    "The running application does not support the reviewed operator update protocol.": "protocol",
    "The helper socket peer is not trusted root.": "helper_peer",
    "The helper startup response is invalid.": "helper_response",
    "The helper startup capability report is invalid.": "helper_capability",
    "The helper startup generation has not been recorded.": "helper_generation",
    "The installed controller must match the reviewed guarded install.sh; enrollment never silently replaces it.": "controller_mismatch",
    "The helper did not complete authenticated startup within five seconds. Host artifacts were preserved for inspection.": "helper_startup",
    "Existing enrollment metadata is invalid; no files were changed.": "existing_metadata",
    "Existing enrollment credentials are invalid; no files were changed.": "existing_credentials",
    "--install-dir must be an absolute canonical directory using ASCII letters, numbers, slashes, dots, underscores or hyphens; whitespace and systemd expansion syntax are unsupported.": "install_directory",
    "The reviewed systemd template has no unique installation path marker.": "systemd_template",
    "The updater runtime directory must remain the same root:1000 directory with mode 0750.": "runtime_directory",
    "This host is already enrolled. Existing identity, credentials, code and service were preserved; use status to inspect it.": "already_enrolled",
    "The installation must be outside protected home and helper directories; use a reviewed root-owned directory such as /opt/wayfindr.": "install_location",
    "The reviewed tmpfiles rule must create only the fixed updater runtime directory.": "tmpfiles_rule",
    "Existing helper artifacts require a separate recovery or replacement workflow; no artifacts were overwritten.": "existing_artifacts",
    "Existing helper configuration requires explicit recovery; no artifacts were overwritten.": "existing_configuration",
}


def enrollment_failure_code(stderr):
    try:
        line = stderr.decode("utf-8").strip()
    except UnicodeError:
        return "unknown"
    prefix = "Enrollment refused: "
    if "\n" in line or not line.startswith(prefix):
        return "unknown"
    return ENROLLMENT_REFUSALS.get(line[len(prefix):], "unknown")


def enroll_source(source):
    command = ["/usr/bin/python3", str(source / "scripts/self-host/enroll-updater.py"),
               "enroll", "--install-dir", str(INSTALLATION)]
    try:
        run(command, timeout=120)
    except subprocess.CalledProcessError as error:
        raise Blocked(f"source_setup_enroll_updater_{enrollment_failure_code(error.stderr or b'')}_failed") from None
    except (subprocess.TimeoutExpired, OSError):
        raise Blocked("source_setup_enroll_updater_unknown_failed") from None


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def reference(release):
    return f"{IMAGE}:{release['version']}@{release['image_digest']}"


def docker_primary_key_is_pinned(key_listing):
    # GnuPG emits a fingerprint for the primary key and for each certified
    # subkey. Pin the primary key while allowing Docker to rotate subkeys.
    primary_fingerprints = []
    public_keys = 0
    in_primary = False
    for line in key_listing.splitlines():
        fields = line.split(":")
        if fields[0] == "pub":
            public_keys += 1
            in_primary = True
        elif fields[0] == "sub":
            in_primary = False
        elif fields[0] == "fpr" and in_primary:
            primary_fingerprints.append(fields[9] if len(fields) > 9 else "")
    return public_keys == 1 and primary_fingerprints == ["9DC858229FC7DD38854AE2D88D81803C0EBFCD88"]


def containerd_restart_detail(journal):
    """Reduce pre-Start service logs to a fixed, public failure category."""
    log = "\n".join(line.lower() for line in journal.splitlines()
                    if any(word in line.lower() for word in ("error", "failed", "fatal", "panic", "invalid")))
    if any(marker in log for marker in ("failed to decode", "failed to load config", "invalid config", "toml")):
        return "config"
    if "no space left on device" in log:
        return "disk_full"
    if any(marker in log for marker in ("permission denied", "operation not permitted", "read-only file system")):
        return "permission"
    if "address already in use" in log:
        return "socket_in_use"
    if any(marker in log for marker in ("failed to load plugin", "plugin failed")):
        return "plugin"
    return "unknown"


def restart_containerd():
    started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        docker_setup_run("restart_containerd", ["systemctl", "restart", "containerd.service"])
    except Blocked:
        try:
            journal = run(["journalctl", "-b", "-u", "containerd.service", "--since", started,
                           "--no-pager", "--output=cat"], timeout=10)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            journal = ""
        raise Blocked(f"docker_setup_restart_containerd_{containerd_restart_detail(journal)}") from None


def module_at(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def receipt_write(receipt, stage, **observed):
    receipt.update(stage=stage, **observed)
    pending = LAB / "receipt.next"
    with pending.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")
    pending.replace(LAB / "receipt.json")
    print(f"Native AMD64 managed patch stage {stage}", flush=True)


def hosted_vm():
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REPOSITORY": "adamgreenwell/wayfindr", "GITHUB_REF": "refs/heads/main",
                "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_ARCHITECTURE": "X64"}
    require(all(os.environ.get(key) == value for key, value in expected.items()), "not_reviewed_hosted_dispatch")
    require(os.geteuid() == 0 and platform.machine() == "x86_64" and sys.platform == "linux"
            and platform.freedesktop_os_release()["VERSION_ID"] == "24.04", "unexpected_guest")
    require(run(["systemd-detect-virt", "--vm"]) in {"kvm", "microsoft", "amazon"}
            and subprocess.run(["systemd-detect-virt", "--container", "--quiet"],
                               env=SAFE_ENV, timeout=10).returncode == 1, "virtual_machine_unverified")
    require(not any(os.path.lexists(path) for path in (LAB, INSTALLATION, DAEMON_DATA, CONTAINERD_DATA,
                Path("/etc/wayfindr-updater"), Path("/var/lib/wayfindr-updater"))), "guest_already_used")
    require(shutil.disk_usage("/var/lib").free >= 8 * 1024**3, "guest_disk_insufficient")
    require(run(DOCKER + ["ps", "-aq"]) == "", "guest_has_containers")


def verify_publications(receipt):
    preflight = module_at("update_vm_preflight", ROOT / "scripts/self-host/update_vm_preflight.py")
    receipt["public_metadata_access"] = "unauthenticated"
    gate = preflight.assess(SOURCE["tag"], TARGET["tag"], helper_tag=SOURCE["tag"])
    token = os.environ.get("GITHUB_TOKEN")
    if (gate["status"] != "ready" and token and gate.get("reasons")
            and all(item.get("code") == "public_rate_limited" for item in gate["reasons"])):
        # The hosted runner's shared anonymous API allowance can be empty.
        # Authenticate only GitHub API metadata; release assets and Git/OCI
        # downloads remain public, and the receipt records the fallback.
        receipt["public_metadata_access"] = "github_actions_read_only_fallback"
        gate = preflight.assess(SOURCE["tag"], TARGET["tag"],
                                fetch=lambda url: preflight.public_fetch(url, api_token=token),
                                helper_tag=SOURCE["tag"])
    if gate["status"] != "ready":
        # The gate emits fixed public codes; include one in the sanitized
        # receipt so a transient metadata refusal is distinguishable from an
        # immutable publication mismatch. Never include fetched response text.
        allowed_codes = set(preflight.REASONS) | {"stable_tag_required", "target_must_be_newer",
                                                   "upgrade_floor_not_met"}
        first = next(((item.get("role"), item.get("code")) for item in gate.get("reasons", [])
                      if item.get("role") in {"source", "target", "helper", "pair"}
                      and item.get("code") in allowed_codes), None)
        reason = "public_release_gate_blocked"
        if first is not None:
            reason += f"_{first[0]}_{first[1]}"
        raise Blocked(reason)
    for name, expected in (("source", SOURCE), ("target", TARGET)):
        observed = gate[name]
        require(all(observed[key] == value for key, value in expected.items()), "published_identity_mismatch")
    helper = gate["helpers"]["source"]
    require(helper["commit"] == SOURCE["commit"] and helper["helper_version"] == HELPER
            and helper["protocol"] == 1, "published_helper_mismatch")
    return gate


def source_distribution(helper):
    source = LAB / "published"
    source.mkdir()
    git_dir = LAB / "source.git"
    archive = LAB / "source.tar"
    run(["git", "init", "--bare", str(git_dir)])
    git = ["git", f"--git-dir={git_dir}"]
    run(git + ["fetch", "--no-tags", "--depth=1", PUBLISHED, SOURCE["commit"]], timeout=120)
    require(run(git + ["rev-parse", "FETCH_HEAD"]) == SOURCE["commit"], "source_tree_mismatch")
    run(git + ["archive", "--format=tar", "-o", str(archive), SOURCE["commit"], "docker/self-hosting",
               "scripts/self-host", "scripts/smoke/managed-update-vm.py"])
    # Git archives carry group-writable modes. Enrollment requires every
    # staged source path to be root-owned and not group/other writable.
    run(["tar", "--no-same-owner", "--no-same-permissions",
         "-xf", str(archive), "-C", str(source)])
    for path, expected in helper["provenance_files"].items():
        require(digest(source / path) == expected, "source_distribution_mismatch")
    return source


def secure_runner_paths():
    # The observed hosted runner leaves /opt and /usr/local/bin writable.
    # Enrollment correctly rejects those ancestors, so tighten them only in
    # this disposable root-owned guest before running the installer.
    for path in (Path("/opt"), Path("/usr/local/bin")):
        info = path.lstat()
        require(info.st_uid == 0 and stat.S_ISDIR(info.st_mode), "runner_trusted_path_unverified")
        path.chmod(stat.S_IMODE(info.st_mode) & ~0o022)
        info = path.lstat()
        require(info.st_uid == 0 and stat.S_ISDIR(info.st_mode) and not (info.st_mode & 0o022),
                "runner_trusted_path_unverified")
    INSTALLATION.mkdir(mode=0o700)
    info = INSTALLATION.lstat()
    require(info.st_uid == 0 and stat.S_ISDIR(info.st_mode), "runner_trusted_path_unverified")
    INSTALLATION.chmod(0o700)
    info = INSTALLATION.lstat()
    require(info.st_uid == 0 and stat.S_ISDIR(info.st_mode) and not (info.st_mode & 0o022),
            "runner_trusted_path_unverified")


def secure_generated_env():
    # The observed hosted runner generated .env as 0666 despite the published
    # generator's umask. Its parent is private during generation; tighten the
    # secret file before Docker reads it or enrollment inspects it.
    info = ENV_FILE.lstat()
    require(info.st_uid == 0 and stat.S_ISREG(info.st_mode), "source_env_untrusted")
    ENV_FILE.chmod(0o600)
    info = ENV_FILE.lstat()
    require(info.st_uid == 0 and stat.S_ISREG(info.st_mode) and not (info.st_mode & 0o077),
            "source_env_untrusted")


def configure_docker(store):
    docker_setup_run("stop_services", ["systemctl", "stop", "docker.service", "docker.socket", "containerd.service"])
    engine_pin = f"5:{DOCKER_VERSION}-1~ubuntu.24.04~noble"
    compose_pin = f"{COMPOSE_VERSION}-1~ubuntu.24.04~noble"
    docker_file = Path("/etc/docker/daemon.json")
    docker_file.parent.mkdir(exist_ok=True)
    config = {"data-root": str(DAEMON_DATA), "features": {"containerd-snapshotter": store == "containerd"}}
    if store == "classic":
        config["storage-driver"] = "overlay2"
    docker_file.write_text(json.dumps(config) + "\n")
    containerd_file = Path("/etc/containerd/config.toml")
    containerd_file.parent.mkdir(exist_ok=True)
    containerd_file.write_text(
        f'version = 2\nroot = "{CONTAINERD_DATA}"\n'
        'disabled_plugins = ["io.containerd.grpc.v1.cri"]\n')

    key = Path("/etc/apt/keyrings/wayfindr-docker.asc")
    key.parent.mkdir(exist_ok=True)
    docker_setup_run("fetch_signing_key", ["curl", "--fail", "--silent", "--show-error", "--proto", "=https", "--max-time", "30",
         "--output", str(key), "https://download.docker.com/linux/ubuntu/gpg"])
    key_listing = docker_setup_run("inspect_signing_key", ["gpg", "--batch", "--with-colons", "--show-keys", str(key)])
    require(docker_primary_key_is_pinned(key_listing), "unexpected_docker_signing_key")
    key.chmod(0o644)
    Path("/etc/apt/sources.list.d/docker.sources").write_text(
        f"Types: deb\nURIs: https://download.docker.com/linux/ubuntu\nSuites: noble\n"
        f"Components: stable\nArchitectures: amd64\nSigned-By: {key}\n")
    docker_setup_run("apt_update", ["apt-get", "--quiet", "update"], timeout=180)
    docker_setup_run("apt_install", ["apt-get", "--quiet", "--yes", "install", f"docker-ce={engine_pin}", f"docker-ce-cli={engine_pin}",
         f"docker-compose-plugin={compose_pin}", "containerd.io"], timeout=420)
    docker_setup_run("reload_units", ["systemctl", "daemon-reload"])
    docker_setup_run("validate_daemon", ["/usr/bin/dockerd", "--validate", "--config-file", str(docker_file)])
    docker_setup_run("validate_containerd_config", ["/usr/bin/containerd", "--config", str(containerd_file), "config", "dump"])
    restart_containerd()
    docker_setup_run("restart_docker", ["systemctl", "restart", "docker.service"])
    engine = docker_setup_run("inspect_engine", DOCKER + ["version", "--format", "{{.Server.Version}}"])
    compose = docker_setup_run("inspect_compose", DOCKER + ["compose", "version", "--short"]).removeprefix("v")
    info = json.loads(docker_setup_run("inspect_store", DOCKER + ["info", "--format", "{{json .}}"]))
    driver_status = dict(info["DriverStatus"] or ())
    if store == "classic":
        require(info["Driver"] == "overlay2" and "driver-type" not in driver_status, "classic_store_unverified")
    else:
        require(driver_status.get("driver-type") == "io.containerd.snapshotter.v1", "containerd_store_unverified")
    require(engine == DOCKER_VERSION and compose == COMPOSE_VERSION and info["DockerRootDir"] == str(DAEMON_DATA)
            and not any("rootless" in item or "userns" in item for item in info["SecurityOptions"]),
            "unexpected_docker_configuration")
    require(docker_setup_run("inspect_containers", DOCKER + ["ps", "-aq"]) == ""
            and docker_setup_run("inspect_images", DOCKER + ["image", "ls", "-aq"]) == ""
            and docker_setup_run("inspect_volumes", DOCKER + ["volume", "ls", "-q"]) == "",
            "docker_store_already_used")
    require(shutil.disk_usage("/var/lib").free >= 6 * 1024**3, "guest_disk_insufficient")
    return {"architecture": "amd64", "os": "ubuntu-24.04", "docker": engine, "compose": compose, "store": store}


def read_oci(api, oci, release):
    directory = LAB / release["tag"]
    directory.mkdir(mode=0o700)
    reader = oci.Artifacts(api)
    # Reuse the same strict public OCI parser as the shipped helper, before the operation.
    reader._begin(release, "amd64", directory)
    return reader, reader._registry(release, "amd64")


def prepare_installation(source):
    source_setup_run("installer", ["bash", str(source / "scripts/self-host/install.sh"), "--source-dir", str(source),
         "--ref", SOURCE["tag"], "--dir", str(INSTALLATION), "--app-url", ORIGIN,
         "--behind-proxy", "--no-start"], timeout=120)
    secure_generated_env()
    lines = ENV_FILE.read_text().splitlines()
    require(sum(line.startswith("WAYFINDR_IMAGE=") for line in lines) == 1, "source_env_unverified")
    expect = {"APP_URL": ORIGIN, "SERVER_NAME": ":80", "TRUSTED_PROXIES": "*",
              "REVERB_CLIENT_HOST": IP, "REVERB_CLIENT_PORT": str(PORT), "REVERB_CLIENT_SCHEME": "https"}
    require(all(f"{key}={value}" in lines for key, value in expect.items())
            and not any(line.startswith("SSL_CERT_FILE=") for line in lines), "source_origin_config_unverified")
    for key in ("WAYFINDR_PUBLIC_HTTP_BIND", "WAYFINDR_PUBLIC_HTTPS_BIND", "WAYFINDR_LOCAL_BIND"):
        require(any(line.startswith(key + "=127.0.0.1:") for line in lines), "unexpected_upstream_bind")
    lines = [f"WAYFINDR_IMAGE={reference(SOURCE)}" if line.startswith("WAYFINDR_IMAGE=") else line for line in lines]
    ENV_FILE.write_text("\n".join(lines + [f"SSL_CERT_FILE={BUNDLE}", ""]))
    source_setup_run("source_pull", DOCKER + ["pull", "--platform", "linux/amd64", reference(SOURCE)], timeout=300)
    source_setup_run("compose_create", COMPOSE + ["create"], timeout=300)


def install_private_origin():
    address = ipaddress.ip_address(IP)
    routes = json.loads(run(["ip", "-j", "-4", "route", "show", "table", "all"]))
    require(not any(address in ipaddress.ip_network(route["dst"], strict=False) for route in routes
                    if route.get("dst", "default") != "default"), "guest_address_in_use")
    network = run(DOCKER + ["network", "inspect", "--format", "{{.Id}}", PROJECT + "_default"])
    require(HEX.fullmatch(network) is not None, "compose_network_unverified")
    bridge = "br-" + network[:12]
    run(["ip", "link", "show", "dev", bridge])
    run(["ip", "link", "add", "wayfindr-lab", "type", "dummy"])
    run(["ip", "addr", "add", f"{IP}/32", "dev", "wayfindr-lab"])
    run(["ip", "link", "set", "wayfindr-lab", "up"])
    rule = ["iptables", "-I", "INPUT", "-d", IP, "-p", "tcp", "--dport", str(PORT)]
    run(rule + ["-j", "DROP"])
    for interface in ("lo", bridge):
        run(rule + ["-i", interface, "-j", "ACCEPT"])

    ca = LAB / "ca.crt"
    run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-noenc", "-days", "1",
         "-keyout", str(LAB / "ca.key"), "-out", str(ca), "-subj", "/CN=Wayfindr disposable lab CA",
         "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign"])
    run(["openssl", "req", "-new", "-newkey", "rsa:2048", "-noenc", "-keyout", str(LAB / "origin.key"),
         "-out", str(LAB / "origin.csr"), "-subj", f"/CN={IP}"])
    extensions = LAB / "origin.ext"
    extensions.write_text(f"subjectAltName=IP:{IP}\nextendedKeyUsage=serverAuth\nbasicConstraints=critical,CA:FALSE\n")
    run(["openssl", "x509", "-req", "-in", str(LAB / "origin.csr"), "-CA", str(ca),
         "-CAkey", str(LAB / "ca.key"), "-CAcreateserial", "-extfile", str(extensions),
         "-out", str(LAB / "origin.crt"), "-days", "1"])
    trust = Path("/usr/local/share/ca-certificates/wayfindr-native-lab.crt")
    run(["install", "-m", "0644", str(ca), str(trust)])
    run(["update-ca-certificates"])
    proxy = LAB / "nginx.conf"
    proxy.write_text(f"""
pid nginx.pid;
error_log /dev/null;
events {{}}
http {{
    access_log off;
    map $http_upgrade $connection_upgrade {{ default upgrade; '' close; }}
    server {{
        listen {IP}:{PORT} ssl;
        server_name {IP};
        ssl_certificate {LAB / 'origin.crt'};
        ssl_certificate_key {LAB / 'origin.key'};
        ssl_protocols TLSv1.2 TLSv1.3;
        location / {{
            proxy_pass http://127.0.0.1:8000;
            proxy_http_version 1.1;
            proxy_set_header Host $http_host;
            proxy_set_header X-Forwarded-Proto https;
            proxy_set_header X-Forwarded-For $remote_addr;
            proxy_set_header X-Forwarded-Port {PORT};
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection $connection_upgrade;
        }}
    }}
}}
""")
    run(["nginx", "-p", str(LAB) + "/", "-c", str(proxy), "-t"])
    run(["nginx", "-p", str(LAB) + "/", "-c", str(proxy)])
    return digest(ca)


def containers():
    result = {}
    for service in APP + DEPS:
        identifiers = run(DOCKER + ["ps", "--no-trunc", "-q", "--filter", f"label=com.docker.compose.project={PROJECT}",
                                   "--filter", f"label=com.docker.compose.service={service}",
                                   "--filter", "label=com.docker.compose.oneoff=False"]).splitlines()
        require(len(identifiers) == 1 and HEX.fullmatch(identifiers[0]), "canonical_service_unverified")
        item = json.loads(run(DOCKER + ["inspect", identifiers[0]]))[0]
        require(item["Id"] == identifiers[0] and item["State"]["Running"] is True, "canonical_service_unverified")
        result[service] = item
    return result


def image_binding(oci, reader, chain, release, store, services):
    binding = reader._local_image(release, "amd64", chain)
    local_id = binding["local_image_id"]
    require((local_id == chain["config_digest"] and binding["local_image_descriptor"] is None)
            if store == "classic" else binding["local_image_descriptor"] is not None, "unexpected_image_store_binding")
    for service in APP:
        item = services[service]
        selected = item.get("ImageManifestDescriptor")
        descriptor_matches = oci.platform_descriptor_matches(selected, chain["platform_descriptor"])
        require(item["Image"] == local_id and item["Config"]["Image"] == reference(release)
                and (descriptor_matches or (store == "classic" and selected is None)), "service_image_binding_unverified")
    return {"index_digest": release["image_digest"], "manifest_digest": chain["platform_manifest_digest"],
            "config_digest": chain["config_digest"], "local_image_id": local_id}


def start_source():
    run(COMPOSE + ["up", "-d", "--wait", "--wait-timeout", "120"], timeout=300)
    # The canonical named storage volume survives replacement. Only the public CA
    # is added to the distro bundle. PHP inherits the same path on the target.
    source_web = containers()["web"]["Id"]
    bundle = run(DOCKER + ["exec", source_web, "cat", "/etc/ssl/certs/ca-certificates.crt"])
    path = LAB / "ca-bundle.crt"
    path.write_text(bundle + "\n" + (LAB / "ca.crt").read_text())
    path.chmod(0o444)
    run(DOCKER + ["cp", str(path), f"{source_web}:{BUNDLE}"])


def php(web, code):
    return run(DOCKER + ["exec", "-w", "/app/apps/server", web, "php", "-r", code], timeout=40)


BOOTSTRAP = (r'require "vendor/autoload.php";$app=require "bootstrap/app.php";'
             r'$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();')


def origin_probe(updater, update_apply, web, release):
    # Host validation uses the ordinary certificate store and the shipped
    # challenge verifier. The container validates its own route and TLS trust.
    config = updater.Configuration.load()
    engine = update_apply.Engine(config, updater, updater.STATE_DIR)
    require(engine.origin(web) == ORIGIN, "application_origin_mismatch")
    identity = {"version": release["version"], "commit": release["commit"]}
    update_apply.origin_proof(ORIGIN, engine.base.effective_keys(web), None, identity, False, updater)
    verified = php(web, f'$origin="{ORIGIN}/up";'
                   '$context=stream_context_create(["ssl"=>["verify_peer"=>true,"verify_peer_name"=>true,'
                   '"allow_self_signed"=>false],"http"=>["timeout"=>8]]);'
                   '$body=@file_get_contents($origin,false,$context);'
                   'exit($body!==false && str_contains($http_response_header[0]," 200 ")?0:1);')
    require(verified == "", "container_tls_unverified")
    privately_delivered = php(web, BOOTSTRAP + r'(new App\Support\Updates\ManagedRealtimeProbe())->verify();echo "verified";')
    require(privately_delivered == "verified", "private_wss_unverified")


class Tokens(HTMLParser):
    def __init__(self):
        super().__init__()
        self.setup = None
        self.csrf = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "input" and attrs.get("name") == "_token":
            self.setup = attrs.get("value")
        if tag == "meta" and attrs.get("name") == "csrf-token":
            self.csrf = attrs.get("content")


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


class Operator:
    def __init__(self):
        require(ssl.create_default_context().verify_mode == ssl.CERT_REQUIRED, "operator_tls_unverified")
        self.opener = build_opener(ProxyHandler({}), RefuseRedirect(), HTTPCookieProcessor(CookieJar()))
        self.password = secrets.token_urlsafe(30) + "aA1!"

    def request(self, path, *, data=None, token=None, form=False, setup=False, expected=200):
        headers = {"Accept": "text/html" if form else "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
            data = (urlencode(data) if form else json.dumps(data)).encode()
        if token:
            headers["X-CSRF-TOKEN"] = token
        try:
            with self.opener.open(Request(ORIGIN + path, data=data, headers=headers), timeout=20) as response:
                require(response.status == expected, "unexpected_operator_http_status")
                payload = response.read(2_000_001)
                require(len(payload) <= 2_000_000, "operator_response_too_large")
        except HTTPError as error:
            if setup and error.code in (302, 303):
                location = urlsplit(error.headers.get("Location", ""))
                require(location.path.startswith("/") and
                        (not location.netloc or f"{location.scheme}://{location.netloc}" == ORIGIN),
                        "unexpected_setup_redirect")
                return None
            raise
        return payload.decode() if form else json.loads(payload)

    def setup(self):
        tokens = Tokens()
        tokens.feed(self.request("/setup", form=True))
        require(tokens.setup, "setup_token_missing")
        self.request("/setup", data={"_token": tokens.setup, "account_name": "Wayfindr Native Lab",
                     "agent_name": "Synthetic Operator", "agent_email": "operator@wayfindr.test",
                     "password": self.password, "password_confirmation": self.password, "site_name": "Synthetic Site"},
                     form=True, setup=True)

    def reauthenticate(self):
        tokens = Tokens()
        tokens.feed(self.request("/operator/updates/console", form=True))
        require(tokens.csrf, "operator_csrf_missing")
        result = self.request("/operator/updates/reauthenticate", data={"current_password": self.password}, token=tokens.csrf)
        require(result["reauthenticated"] is True, "operator_reauthentication_failed")
        return tokens.csrf

    def status(self, operation_id):
        return self.request("/operator/updates/status?" + urlencode({"operation_id": operation_id}))["snapshot"]["operation"]


def wait_for_status(read, condition, timeout, reason):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        snapshot = read()
        if condition(snapshot):
            return snapshot
        time.sleep(2)
    raise Blocked(reason)


def identity_matches(operation):
    return operation["source"] == {key: SOURCE[key] for key in ("version", "commit")} and operation["target"] == TARGET


def canonical_uuid(value):
    return isinstance(value, str) and str(UUID(value)) == value


def review(operator, operation):
    operation_id = operation["operation_id"]
    result = operator.request(f"/operator/updates/{operation_id}/review")
    item = result["review"]
    require(result["execution_available"] is True and item["status"] == "update_available"
            and item["release_requirements"]["migration_blocked"] is False
            and item["plan_id"] == operation["plan_id"] and identity_matches(result["snapshot"]["operation"]),
            "published_plan_not_approved")


def data_counts(web):
    return json.loads(php(web, BOOTSTRAP +
        r'echo json_encode(["users"=>Illuminate\Support\Facades\DB::table("users")->count(),'
        r'"migrations"=>Illuminate\Support\Facades\DB::table("migrations")->count()],JSON_THROW_ON_ERROR);'))


def start_once(operator, token, operation_id, plan_id, request_id, read_status):
    try:
        result = operator.request(f"/operator/updates/{operation_id}/start",
                                  data={"plan_id": plan_id, "request_id": request_id}, token=token, expected=202)
        require(result["snapshot"]["operation"]["operation_id"] == operation_id, "start_response_mismatch")
    except Exception:
        # A transport or response failure can happen after durable admission.
        # Read the original operation once, then stop without another POST.
        try:
            observed = read_status()["operation"]
            if (observed.get("operator", {}).get("start") or {}).get("request_id") == request_id:
                raise Blocked("start_response_unsettled_admission_observed")
        except Blocked:
            raise
        except Exception:
            pass
        raise Blocked("start_response_unsettled") from None


def validate_success(operation, request_id, target_binding):
    apply = operation["apply"]
    protection = operation["protection"]
    events = operation["events"]
    require(operation["phase"] == "succeeded" and operation["checkpoint"] == "serving_verified"
            and identity_matches(operation) and operation["error"] is None and operation["mutation_started"] is True
            and (operation["operator"]["start"]["request_id"] == request_id)
            and sum(event["code"] == "operator_started" for event in events) == 1
            and sum(event["code"] == "migration_intent" for event in events) == 1, "managed_patch_unsettled")
    flags = ("migration_started", "migration_verified", "configuration_committed", "services_verified", "origin_verified")
    require(all(apply[key] is True for key in flags) and apply["hold_owned"] is False
            and protection["hold_owned"] is False and protection["custody_verified"] is True
            and apply["index_digest"] == target_binding["index_digest"]
            and apply["platform_manifest_digest"] == target_binding["manifest_digest"]
            and apply["config_digest"] == target_binding["config_digest"], "managed_receipts_unverified")
    for key in ("migration_receipt_sha256", "runtime_receipt_sha256"):
        require(HEX.fullmatch(apply[key]) is not None, "managed_receipt_identity_unverified")
    archive = Path("/var/lib/wayfindr-updater/protection") / operation["operation_id"] / "archive.tar.gz"
    archive_sha = digest(archive)
    archive_size = archive.stat().st_size
    require(archive_sha == protection["archive_sha256"] and archive_size == protection["archive_bytes"]
            and archive_size > 0, "protection_archive_unverified")
    return {"migration_receipt_sha256": apply["migration_receipt_sha256"],
            "runtime_receipt_sha256": apply["runtime_receipt_sha256"],
            "archive_sha256": archive_sha, "archive_bytes": archive_size,
            "terminal": "succeeded", "checkpoint": "serving_verified", "hold_released": True,
            "one_start_accepted": True, "one_migration_intent": True}


def exercise(store, receipt):
    receipt_write(receipt, "publication_preflight")
    publication = verify_publications(receipt)
    source = source_distribution(publication["helpers"]["source"])
    sys.path.insert(0, str(source / "scripts/self-host"))
    import update_apply
    import update_artifacts
    import updater

    require(updater.VERSION == HELPER and updater.PROTOCOL == 1, "staged_helper_mismatch")
    source_reader, source_chain = read_oci(updater, update_artifacts, SOURCE)
    target_reader, target_chain = read_oci(updater, update_artifacts, TARGET)
    receipt_write(receipt, "configuring_docker")
    host = configure_docker(store)

    receipt_write(receipt, "setting_up_source", host=host)
    source_setup_step("secure_runner_paths", secure_runner_paths)
    source_setup_step("prepare_installation", lambda: prepare_installation(source))
    ca = source_setup_step("private_origin", install_private_origin)
    source_setup_step("start_source", start_source)
    enroll_source(source)
    source_setup_run("overlay_web", OVERLAY + ["up", "-d", "--no-deps", "web"], timeout=120)
    source_setup_run("overlay_wait", OVERLAY + ["up", "-d", "--wait", "--wait-timeout", "120", "--no-recreate"], timeout=150)
    installation = source_setup_step("load_configuration", updater.Configuration.load)
    installation_id = source_setup_step("installation_id", lambda: installation.value["installation_id"])
    observer = source_setup_step("load_observer", lambda: module_at(
        "managed_update_vm", source / "scripts/smoke/managed-update-vm.py"))
    host_observer = source_setup_step("create_observer", lambda: observer.Host(installation_id))
    source_setup_step("helper_provenance", lambda: observer.helper_provenance(
        host_observer, publication, host_observer.observe(), None, None))
    before = source_setup_step("inspect_services", containers)
    source_binding = source_setup_step("source_image_binding", lambda: image_binding(
        update_artifacts, source_reader, source_chain, SOURCE, store, before))
    source_setup_step("origin_probe", lambda: origin_probe(updater, update_apply, before["web"]["Id"], SOURCE))
    receipt_write(receipt, "source_verified", source_oci=source_binding, helper=HELPER,
                  lab_ca_sha256=ca,
                  host_and_php_source_tls=True, authenticated_source_wss=True)

    operator = Operator()
    operator.setup()
    counts_before = data_counts(before["web"]["Id"])
    require(counts_before["users"] == 1 and counts_before["migrations"] > 0, "synthetic_baseline_missing")
    token = operator.reauthenticate()
    require(operator.request("/operator/updates")["managed_execution_available"] is True, "operator_update_ineligible")
    prepared = operator.request("/operator/updates/plan", data={"release_tag": TARGET["tag"], "request_id": str(uuid4())},
                                token=token, expected=202)
    operation_id = prepared["snapshot"]["operation"]["operation_id"]
    require(canonical_uuid(operation_id), "operation_id_unverified")

    def read_status():
        return observer.rpc_status(updater, updater.Configuration.load(), operation_id)

    def prepared_plan(snapshot):
        operation = snapshot["operation"]
        return operation["checkpoint"] == "plan_reported" or operation["phase"] in TERMINAL

    operation = wait_for_status(read_status, prepared_plan, 125, "plan_unsettled")["operation"]
    plan_id = operation["plan_id"]
    require(operation["operation_id"] == operation_id and operation["phase"] == "blocked"
            and operation["checkpoint"] == "plan_reported" and operation["error"] == "execution_not_available"
            and operation["mutation_started"] is False and HEX.fullmatch(plan_id) is not None
            and identity_matches(operation), "plan_identity_mismatch")
    review(operator, operation)
    config_paths = [ENV_FILE, INSTALLATION / "compose.yml", Path("/etc/wayfindr-updater/credential.json")]
    config_before = [digest(path) for path in config_paths]
    token = operator.reauthenticate()
    request_id = str(uuid4())
    receipt_write(receipt, "start_intent", operation_id=operation_id, plan_id=plan_id, start_request_id=request_id)
    start_once(operator, token, operation_id, plan_id, request_id, read_status)
    receipt_write(receipt, "start_response_received")
    final = wait_for_status(read_status, lambda status: status["operation"]["phase"] in TERMINAL,
                            720, "started_operation_unsettled")
    operation = final["operation"]
    receipt_write(receipt, "terminal_observed", terminal_phase=operation["phase"])
    require(final["active_operation"] is None and final["helper_version"] == HELPER
            and final["installation_id"] == installation_id
            and operation["operation_id"] == operation_id and operation["plan_id"] == plan_id
            and operation["phase"] == "succeeded", "operation_did_not_succeed")

    after = containers()
    target_binding = image_binding(update_artifacts, target_reader, target_chain, TARGET, store, after)
    measures = validate_success(operation, request_id, target_binding)
    require(len({item["Id"] for item in after.values()}) == 7 and
            all(after[service]["Id"] != before[service]["Id"] for service in APP), "target_service_not_recreated")
    for service in DEPS:
        require(all(after[service][key] == before[service][key] for key in ("Id", "Image", "RestartCount"))
                and after[service]["State"]["StartedAt"] == before[service]["State"]["StartedAt"]
                and after[service]["State"]["Health"]["Status"] == "healthy", "dependency_changed")
    require([digest(path) for path in config_paths] == config_before, "base_configuration_changed")
    overlay = json.loads((INSTALLATION / "compose.updater.yml").read_text())["services"]
    require(all(overlay[service]["image"] == reference(TARGET) for service in APP + ("storage-init",)),
            "target_overlay_unverified")
    require(data_counts(after["web"]["Id"]) == counts_before, "synthetic_baseline_changed")
    origin_probe(updater, update_apply, after["web"]["Id"], TARGET)
    observed = operator.status(operation_id)
    require(observed["operation_id"] == operation_id and observed["plan_id"] == plan_id
            and observed["phase"] == "succeeded", "post_apply_operator_status_unverified")
    receipt_write(receipt, "verified", result="passed", target_oci=target_binding, apply=measures,
                  host_and_php_target_tls=True, authenticated_target_wss=True, operator_status_reconnected=True,
                  fresh_target_app_services=len(APP), unchanged_dependency_services=len(DEPS),
                  synthetic_owner_and_migration_counts=counts_before)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", choices=("classic", "containerd"))
    args = parser.parse_args()
    os.umask(0o077)
    sys.dont_write_bytecode = True
    try:
        hosted_vm()
        LAB.mkdir(mode=0o700)
    except Exception:
        print("Native AMD64 managed patch stopped before provisioning", file=sys.stderr)
        return 1

    receipt = {"scope": "published_amd64_normal_patch", "schema": 1, "store": args.store, "source": SOURCE,
               "target": TARGET, "started_at": datetime.now(timezone.utc).isoformat(), "result": "incomplete",
               "limits": ["one_disposable_guest", "synthetic_owner_only", "no_failure_or_recovery_drill",
                          "no_browser_broadcast_authorization", "no_archive_export_or_restore", "no_matrix_qualification"]}
    try:
        exercise(args.store, receipt)
    except Exception as error:
        reason = str(error) if isinstance(error, Blocked) else "controlled_command_or_observation_failed"
        receipt_write(receipt, receipt["stage"], result="blocked", reason=reason)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
