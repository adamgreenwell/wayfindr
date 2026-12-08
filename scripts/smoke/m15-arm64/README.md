# Native ARM64 M15 compatibility qualification

This harness proposes one `old_app_new_helper` cell for each native ARM64
Docker image store. It uses two fresh, distinct Ubuntu 24.04 Lima/VZ guests on
Apple Silicon. The runner fails closed if the VZ guest, Lima,
Docker 29.1.3 store, published release binding, or independent restore is not
available. It never falls back to an emulated AMD64 workload or a reused guest.
The boot check accepts the pinned Ubuntu guest's two known Lima cloud-config
field deprecations after cloud-init reports a completed NoCloud boot.

The M15 AMD64 predecessor ([PR #1350](https://github.com/adamgreenwell/wayfindr/pull/1350))
must first merge into main. `materialize.py` checks that its published helper,
old-journal, and schema-2 paths exist before any VM is started. It copies those
scripts into a private ARM64-only harness. The projection also stages the
shared Plan custody guard used by the containerd operator client and maps its
guest paths to ARM64. The source application remains
published `v1.6.0` with official helper 0.11.0, then its idle helper is replaced
through the separately published `v1.7.2` 0.11.1 distribution. The complete
authenticated old operation must remain readable after replacement. A new
reviewed `v1.7.0` Plan and one Start must succeed on the exact ARM64 target.

Source and target index digests match the accepted ARM64 M01 stable-minor
reports. Their ARM64 platform manifest/config digests are pinned separately in
`materialize.py`. The independently published SeaweedFS 4.55 ARM64 binary is
verified at SHA256 `ced87c09a2a5e87c7c94fd25e36c421670b97fded064026738a69f13ee8c7b96`;
the Ubuntu cloud image is pinned in `lima.yaml`. No host directory is mounted
into the guest.

The source, target, post-archive erasure, and distinct-VM ordinary restore must
pass all nine run-keyed invariants. Signed HTTPS, private WSS, support flow,
five image-bound roles, archive custody, replayed erasure, and a changed restore
boot ID are required. Only the explicitly selected bounded public receipts are
uploaded; credentials, keys, journals, attachments, and the private archive
stay in the VM/workflow's private temporary directory. The source VM is
destroyed before the restore VM starts.

The projected predecessor must probe the updated target's authenticated
private WSS subscription and published nonce after the target serves. The ARM64
runner exports that bounded receipt; the projected schema-2 builder validates
it and hashes its exact bytes into the target-serving evidence. The restore
VM's own WSS check remains separate.

The GitHub Actions workflow dispatches from main. For a local run, use a
fresh, clean checkout of the current upstream main commit on an Apple Silicon
Mac with Lima and Bash 4 or newer on your PATH. Choose one store per run.

```sh
export WAYFINDR_M15_ARM64_DIR="$(mktemp -d)"
WAYFINDR_M15_ARM64_STORE=classic bash scripts/smoke/m15-arm64/run-two-vms.sh --local
```

Use `containerd` and a fresh output directory for the second run. Local runs
use anonymous public release metadata and can fail when GitHub's API quota
is exhausted. The bounded report records the execution source and harness
commit. Public receipts are written under the output directory's `public/`
directory.

A successful run proposes evidence. The cell must still pass local validator
exit 2 with zero issues for that cell, independent review, an evidence PR, and
green merged-main CI. `new_app_old_helper` remains blocked by the absence of
a published pre-0.4.0 helper artifact.
