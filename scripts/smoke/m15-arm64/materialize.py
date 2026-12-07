#!/usr/bin/env python3
"""Make an ARM64-only copy of the published M15 guest harness.

The source harness is the merged AMD64 M15 case. This copy is deliberately
private to one run: existing AMD64 qualification scripts are never rewritten.
"""

import argparse
import json
from pathlib import Path
import shutil


SEAWEED_AMD64 = "f156c609eeaf9e5fcfeea33fd70411222005f83760aa95893c9d58eff006b45c"
SEAWEED_ARM64 = "ced87c09a2a5e87c7c94fd25e36c421670b97fded064026738a69f13ee8c7b96"
SOURCE_MANIFEST = "sha256:94e16130e91107648493bb5b570c6115b8d5e4374a2556bc25ca9b1fd80c9f75"
SOURCE_CONFIG = "sha256:516f83caa0a9039117220c0fee546ac22ee868648780be20437d3fb1f791014f"
TARGET_MANIFEST = "sha256:5d7c5a2884552eb6d0f79d6bf52b166c9dd79131bd951b61f552b8e2413f4322"
TARGET_CONFIG = "sha256:106c958e2684e9128e7984dba2ef275f3d09a6037d672e98796eb27ba816a853"
SOURCE_INDEX = "sha256:c47f6b4e7b19fe803face94d41f6a0cbbf5cf68603261634d79c1cc82f63b7bf"
TARGET_INDEX = "sha256:d7e7903b0cbfcc6e7f5c29f72cd673e73baca136c4940c049083f7aa6e2c2840"


def require_m15_source(root: Path) -> tuple[Path, Path]:
    m01 = root / "scripts/smoke/m01-amd64"
    m15 = root / "scripts/smoke/m15-amd64"
    required = {
        m01 / "run-source.sh": ("m15_old_journal_before", "m15_helper_provenance",
                                "|| $release_span == m15 ]]; then",
                                'run_step updated_wss bash "$harness/verify-restored-wss.sh" updated_source'),
        m01 / "run-two-vms.sh": ("m15-old-journal-before.json", "--span m15"),
        m01 / "build-schema2-patch.py": ("old_app_new_helper", "m15-helper-provenance.json",
                                             "verified_target_wss",
                                             "bind_m15_target_wss(root, scenario, scenario_receipts, sha_many)"),
        m01 / "release-config.sh": ("release_span == m15",),
        m01 / "upgrade-helper-skipped.sh": ("m15-upgrade-complete.json",),
        m15 / "journal.py": ("old_journal_readable",),
        m15 / "helper-proof.py": ("published_helper_binding_verified",),
    }
    for path, markers in required.items():
        if not path.is_file() or any(marker not in path.read_text() for marker in markers):
            raise ValueError(f"M15 predecessor not merged: {path.relative_to(root)}")
    _, found, source_receipts = (m01 / "run-two-vms.sh").read_text().partition("source_receipts=(")
    if not found:
        raise ValueError("M15 predecessor not merged: source receipt list")
    _, found, m15_receipts = source_receipts.partition("elif [[ $span == m15 ]]; then")
    if not found:
        raise ValueError("M15 predecessor not merged: M15 source receipt list")
    m15_receipts = m15_receipts.split("\nelif [[", 1)[0]
    if "updated-source-wss.json" not in m15_receipts:
        raise ValueError("M15 predecessor not merged: updated target WSS receipt")
    return m01, m15


def materialize(root: Path, output: Path) -> None:
    source_m01, source_m15 = require_m15_source(root)
    custody = root / "scripts/smoke/m13-amd64/plan_failure.py"
    if not custody.is_file():
        raise ValueError("M15 predecessor not merged: M15 Plan custody guard")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(mode=0o700, parents=True)
    try:
        for source, label in ((source_m01, "m01-arm64"), (source_m15, "m15-arm64")):
            target = output / label
            shutil.copytree(source, target, ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", "test_*.py", "run-two-vms.sh"))
        # The AMD64 runner stages this shared import separately. The ARM64
        # runner gets all its guest scripts from this private projection.
        shutil.copyfile(custody, output / "m15-arm64/plan_failure_custody.py")
        for path in output.rglob("*"):
            if not path.is_file() or path.suffix not in {".sh", ".py", ".php", ".json"}:
                continue
            text = path.read_text()
            text = (text.replace("amd64", "arm64")
                        .replace("AMD64", "ARM64")
                        .replace("x86_64", "aarch64")
                        .replace(SEAWEED_AMD64, SEAWEED_ARM64))
            path.write_text(text)
        m01 = output / "m01-arm64"
        pairs_path = m01 / "release-pairs.json"
        pairs = json.loads(pairs_path.read_text())
        minor = pairs["minor"]
        if minor["source_index"] != SOURCE_INDEX or minor["target_index"] != TARGET_INDEX:
            raise ValueError("published M15 source/target index drift")
        minor.update(source_arm64_manifest=SOURCE_MANIFEST, source_arm64_config=SOURCE_CONFIG,
                     target_arm64_manifest=TARGET_MANIFEST, target_arm64_config=TARGET_CONFIG)
        pairs_path.write_text(json.dumps(pairs, sort_keys=True, indent=2) + "\n")
        setup = m01 / "setup-source-patch.sh"
        text = setup.read_text()
        old = 'if [[ $version == source && $release_span == long ]]; then'
        if text.count(old) != 1:
            raise ValueError("source image pin seam changed")
        setup.write_text(text.replace(old, 'if [[ $version == source && $release_span == m15 ]]; then'))
        required = {
            "download-s3.sh": ("linux_arm64.tar.gz", SEAWEED_ARM64),
            "setup-source-patch.sh": ("linux/arm64", "source_arm64_manifest"),
            "release-config.sh": ("target_arm64_manifest", "target_arm64_config"),
            "build-schema2-patch.py": ("old_app_new_helper", "linux/arm64", "m15-helper-provenance.json",
                                       "bind_m15_target_wss"),
            "run-source.sh": ("/root/m15-arm64/journal.py", "/root/m15-arm64/helper-proof.py",
                              "|| $release_span == m15 ]]; then"),
            "run-restore.sh": ("aarch64", "seaweedfs-4.55-linux-arm64.tar.gz"),
        }
        for name, markers in required.items():
            text = (m01 / name).read_text()
            if any(marker not in text for marker in markers):
                raise ValueError(f"ARM64 port check failed: {name}")
        for path in (m01 / "run-source.sh", m01 / "run-restore.sh", m01 / "setup-source-patch.sh",
                     m01 / "build-schema2-patch.py"):
            if "linux/amd64" in path.read_text() or "x86_64" in path.read_text():
                raise ValueError(f"AMD64 execution identity remains: {path.name}")
    except Exception:
        shutil.rmtree(output)
        raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    materialize(args.source_root.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
