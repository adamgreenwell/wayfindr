# Disposable VM Evidence

[Back to Home](Home)

Use disposable VM evidence when a clean install, upgrade, backup/restore,
rollback, or reboot claim needs proof from a fresh self-hosted environment.

The latest stable release is [`v1.7.1`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.7.1)
at `c47a3d6f`, published December 3, 2026. It needs no operator action,
migration or configuration change; read its [tagged changelog](https://github.com/adamgreenwell/wayfindr/blob/v1.7.1/CHANGELOG.md).
The tagged source includes host helper `0.11.0` for explicit opt-in
enrollment. Replacing an installed helper remains a separate root-only
upgrade; an application image update preserves it. Two ordinary
`v1.7.0` → `v1.7.1` patch updates passed on separate fresh ARM64 guests
using Docker's classic and containerd image stores, with published images,
trusted HTTPS origin and authenticated private realtime checks. A further
populated ARM64/containerd patch update and independent source-archive
restore passed the [second schema-2 case](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-patch-arm64-containerd-schema2.json).
A separate populated `v1.6.0` → `v1.7.0`
ARM64/containerd minor update and independent source-archive restore passed
the [first schema-2 case](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json).
The [full acceptance matrix](https://github.com/adamgreenwell/wayfindr/issues/1115)
is **2/100**; managed updates remain **not qualified for production use**.

## October 2026 checkpoint

At the October 12 checkpoint, the latest public release was [`v1.4.4`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.4),
at `8ce37cb4`, dated October 12, 2026. Exact-main CI and the guarded publisher
passed. Separate root and independent audits verified Release/assets, the source
archive, both architecture OCI chains and static baked identities, and stable
aliases. Helper `0.10.0` checks the serving source's trusted configured origin
before maintenance ownership. It remains a separate administrator upgrade;
application image updates preserve the installed helper. No operator action or
migration is required for the application; standing notices remain. See
[Releases](Releases) and the [public receipt](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-10-12-v1.4.4-publication.json).
The October 13 fresh AMD64/classic `v1.4.3` → `v1.4.4` attempt passed separate
helper 0.10 installation and pre-Start continuity checks. One ordinary HTTPS
Start returned 202, then native captures found `recovery_required` /
`runtime_verification_failed` after mutation. Saved Docker layout/readiness
checks pass for all five target roles, but configuration promotion and runtime
verification remain incomplete. The [dated failure receipt](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-10-13-v1.4.4-runtime-verification.json)
retains the limits; uncaptured runtime/origin/realtime paths and the original
refusal cause remain unknown.

A later connection from the target web container to its own public HTTPS
endpoint timed out at TCP, with zero TLS attempts. A read-only policy capture
supports a current firewall inference: same-bridge traffic bypasses public-port
DNAT and reaches local INPUT without an allow before default DROP. No packet
trace or historical first-cause proof was captured. Before Start on a separately
approved additional fresh pair, check configured public HTTPS and external
S3/object-store reachability from web and managed migration contexts, then normal
TLS and client access. Scope any lab rules to that VM's own application bridge
and exact endpoints while retaining the SSH restriction. Restore keeps its own
CA/bundle outside attachment restore scope; Source fixture/object evidence does
not establish container access or external-object transfer.

The October 13 Source and Restore holds and all older held operations were
preserved at that checkpoint, without recovery or Source keys/archive/ledger
handoff to Restore.
Managed updates remain **not qualified for production use**, with **0/100**
scenarios qualified. At that checkpoint, development source was
`1.5.0-dev`; that reset published no release.

The earlier public release, `v1.2.0` at `56374e95`, was published October 9 EDT
(October 10 UTC). Its public Release, manifest, both platform image chains and
aliases verified independently. ARM64 never-started baked identity verification
passed. Actual ARM64 official installation/enrollment, idle helper restart and
autonomous idle guest reboot also passed, with PostgreSQL/production Redis,
private WebSocket nonce and authenticated API/operator checks repeated after
reboot. The same eight container IDs and credential/config/source fingerprints
survived with a new helper generation and no operations. The run used private
HTTP; TLS and user-session broadcasting authorization were not tested.

The [sanitized source and ordinary-recovery receipt](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-10-10-published-source-and-ordinary-restore.json)
records those results plus actual ordinary archive/restore on a separate clean,
unenrolled guest without force. The retained effective key preceded first start;
the real nonempty post-archive erasure ledger preceded restore. Exact positive
SYSTEM replay, survivor rows/local binary/settings/decryption, ticket scrubbing
and sequence/new API contact checks passed. One current key and no previous
keys were present, so rotation was not exercised. Erasure used the production
service, not dashboard confirmation. This is ordinary recovery, not managed
protective custody.
The Docker 29 correction and a real newer target were published in 1.3.0.
At that earlier checkpoint, managed protection/apply and active-operation
reboot still required separate native qualification with the supported
installed-helper upgrade.
An already-enrolled 1.2.0 host also needs a supported helper upgrade path or a
new published source enrolled with the fixed helper; an application image
update alone does not replace host helper code.
U8/#1115 and U9/#1116 remain open; managed scenarios remain zero. Use the
[managed qualification contract](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/managed-update-qualification.md)
and [dated evidence index](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/README.md)
for that separate lane.

The earlier hosted public-artifact runs cover a `v1.1.1`
[clean install](https://github.com/adamgreenwell/wayfindr/actions/runs/36969131572)
and a [`v0.2.0` upgrade with a custom backup queue](https://github.com/adamgreenwell/wayfindr/actions/runs/36969207425).
Both matched the published image digest, completed the support loop,
backup/restore and stack restart, and read `v1.1.1` from authenticated
`/operator` before and after restore.

Earlier hosted public-artifact clean-install and upgrade results for `v1.1.0`,
`v1.0.0`, `v0.11.0`, `v0.10.0` and `v0.9.0` are recorded on
[Releases](Releases). The August 2026 `v0.3.2` hosted and bare-metal matrix
below remains evidence for that artifact; it does not establish a newer artifact's
bare-metal reboot or rollback path.

The authoritative contract lives in
[Disposable VM Evidence Contract](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/disposable-vm-evidence.md).
It defines the minimum VM matrix, isolation rules, public-artifact rules,
scenario checklists, redaction rules, and report template.

## Short Version

- Use at least two fresh Ubuntu Server 24.04 LTS VMs for the current cycle:
  one clean install VM and one upgrade VM.
- Prove public artifacts, not local checkouts or leftover Docker state.
- Do not reuse volumes, generated `.env` files, images, backups, or databases
  between evidence runs.
- Record release tag, manifest URL, commit SHA, image tag, image digest,
  commands, exit statuses, and dated observations.
- Redact secrets, provider identifiers, private infrastructure names, and real
  support data.
- Mark partial evidence as partial; do not stretch a clean-install pass into an
  upgrade or restore claim.

## Public-Artifact Evidence Workflow

The repository has a manual
[Disposable VM evidence workflow](https://github.com/adamgreenwell/wayfindr/actions/workflows/disposable-vm-evidence.yml)
for fresh GitHub-hosted Ubuntu 24.04 x64 runs. Use it to collect repeatable
public-artifact evidence for clean install, supported upgrade, and recovery
skew-restore/image-rollback scenarios, then copy the sanitized result summary
into the relevant issue. The hosted skew-restore path uses
`recovery-latest-synthetic-skew-restore`: latest public release install, real
backup archive, synthetic older manifest identity, forced restore, migration,
and post-restore support-loop proof. The recorded August 2026 hosted image
rollback/retry path used `recovery-latest-v0.3.1-image-rollback-retry`:
`v0.3.2` install, rollback to its schema-compatible `0.3.1` image, support-loop
proof, retry of the original image, and support-loop proof again. A later
release needs its own rollback compatibility evidence.

For a real disposable VM reboot check, run the evidence installer with a
persistent `WAYFINDR_EVIDENCE_TARGET_DIR`, fixed synthetic credentials, and
`WAYFINDR_EVIDENCE_KEEP=1`; reboot the VM; then run
`scripts/smoke/public-artifact-reverify.sh` with the same target directory,
project name, app URL, site key, and synthetic agent credentials.

The repo also includes
[`scripts/smoke/disposable-vm-evidence-runner.sh`](https://github.com/adamgreenwell/wayfindr/blob/main/scripts/smoke/disposable-vm-evidence-runner.sh)
for bare-metal disposable VMs. It wraps the install and post-reboot reverify
scripts, keeps the stack running, stores synthetic reverify credentials on the
VM, tees a local command log, and writes a Markdown report skeleton that can be
reviewed and sanitized before posting to GitHub.

The bare-metal wrapper needs Bash, curl, Docker Engine with the Compose plugin,
grep, OpenSSL, sed, and tee. Host PHP is not a prerequisite because its PHP
checks execute inside the Wayfindr container. Generated synthetic addresses use
a bounded run-ID prefix, so even long upgrade scenario names remain valid.

That workflow is helpful but deliberately bounded: it does not replace a
bare-metal VM reboot, rollback drill, real DNS/TLS, mail delivery, offsite
backup, or production restore posture. If the workflow proves only part of a
claim, record it as partial and keep the issue open.

## August 2026 Hosted Evidence — v0.3.2

- August 11, 2026:
  [`clean-install-latest` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31535388323)
  against the then-latest public release, `v0.3.2`. The run installed from public
  artifacts, resolved image digest
  `sha256:3fe112ca3d3f83efb1f4d00c401b8bf43cc706ec5bfddb05244be01b2fd8e660`,
  verified healthy services, ran migrations, completed the support loop, took
  and restored a backup, completed the support loop again after restore, and
  restarted the stack.
- August 11, 2026:
  [`upgrade-v0.2.0-latest-custom-backup-queue` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31535924025).
  The run started from `v0.2.0`, set `BACKUP_QUEUE=evidence-backups`, upgraded
  to `v0.3.2`, verified the support loop before and after upgrade, observed the
  backups-queue advisory during upgrade guidance, confirmed the advisory retired
  after the worker was observed, and completed backup/restore plus post-restore
  smoke checks.
- August 11, 2026:
  [`upgrade-v0.1.0-latest` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31536143352).
  The run upgraded directly from `v0.1.0` to `v0.3.2`, then completed runtime,
  support-loop, backup/restore, post-restore smoke, and restart checks.
- August 11, 2026:
  [`upgrade-v0.1.0-v0.2.0-latest` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31536145475).
  The run upgraded from `v0.1.0` to `v0.2.0`, then to `v0.3.2`, with runtime
  verification and support-loop smoke after each upgrade, followed by
  backup/restore, post-restore smoke, and restart checks.
- August 11, 2026:
  [`recovery-latest-synthetic-skew-restore` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31537984956).
  The run installed the then-latest public release, `v0.3.2`, and resolved image
  digest
  `sha256:3fe112ca3d3f83efb1f4d00c401b8bf43cc706ec5bfddb05244be01b2fd8e660`,
  took a real backup, rewrote a copy of the backup manifest to simulate an
  archive from `v0.2.0`, asserted the `Version skew:` restore warning, ran
  migrations after restore, completed the support loop after recovery, then
  completed the normal backup/restore and restart checks. This proves the hosted
  warning/recovery path, not arbitrary cross-version archive compatibility.
- August 11, 2026:
  [`recovery-latest-v0.3.1-image-rollback-retry` passed](https://github.com/adamgreenwell/wayfindr/actions/runs/31539581605).
  The run installed the then-latest public release, `v0.3.2`, and resolved image
  digest
  `sha256:3fe112ca3d3f83efb1f4d00c401b8bf43cc706ec5bfddb05244be01b2fd8e660`,
  rolled the stack back to `ghcr.io/adamgreenwell/wayfindr:0.3.1` at digest
  `sha256:36cdaf94f29372eab5b60a48eccc3ca40c3664afb9f3df01137a0a26a8941a8f`,
  verified runtime and support-loop health, retried the original `v0.3.2`
  image, verified runtime and support-loop health again, then completed the
  normal backup/restore and restart checks. This proves the `v0.3.2` to `0.3.1`
  schema-compatible hosted image rollback/retry path, not arbitrary downgrade
  safety.
- The hosted matrix remains partial on its own. The owner-operated matrix below
  adds real bare-metal guest creation and reboot proof; neither matrix proves
  DNS/TLS, mail delivery, offsite backups, or production restore posture.

## August 2026 Bare-Metal Evidence — v0.3.2

On August 12, 2026, the owner ran the public-artifact contract on disposable
Ubuntu 24.04.4 x86_64 guests created on an owner-operated Hyper-V host. The
guests used fresh virtual disks, isolated synthetic identities, Docker Engine
29.1.3, Docker Compose 2.40.3, and a private local-only network. Reports were
copied off each guest before destruction; private addressing, secrets, support
codes, and host identifiers are not published.

- Clean installation was repeated on two independently created guests. Both
  pinned `v0.3.2` at commit `47a65ca330920630596bc84f08451d498894ae04`
  and image digest
  `sha256:3fe112ca3d3f83efb1f4d00c401b8bf43cc706ec5bfddb05244be01b2fd8e660`.
  The final clean run started with empty Docker state and no host PHP, completed
  setup, verified web, queue, backup queue, scheduler, Reverb, Postgres, Redis,
  migrations, the upgrade guard, and zero failed jobs, then passed the synthetic
  support loop, database-plus-attachment backup/restore, post-restore support
  loop, and full service restart.
- A real guest reboot changed the kernel boot ID. Docker restarted the entire
  stack without manual intervention; the public reverify runner then confirmed
  the same release/digest, healthy services, migrations, zero failed jobs,
  schedule, clear upgrade guard, and another complete support loop.
- The upgrade guest installed public `v0.2.0` with its own installer, used a
  non-default `BACKUP_QUEUE`, upgraded to public `v0.3.2`, observed the
  backups-worker advisory and its retirement, preserved the synthetic support
  path, restored the exact database marker and attachment bytes, and passed a
  real reboot reverify.
- A forced public-release discovery outage made the upgrade preflight refuse
  with exit `78` and HTTP `000` before mutation. The web container ID, image
  digest, migration-status digest, `/up` response, and zero-failed-job state
  stayed unchanged, and the previous release completed the support loop after
  refusal.
- The first clean attempt exposed an undocumented host-PHP dependency in the
  evidence preflight; [PR #707](https://github.com/adamgreenwell/wayfindr/pull/707)
  moved that work into the application container. The independent repeat then
  exposed the same assumption in the support-loop parser;
  [PR #708](https://github.com/adamgreenwell/wayfindr/pull/708) added the
  container PHP adapter. The passing final repeat used public `main` after both
  fixes, so these are closed findings rather than waived prerequisites.

The version-skew restore warning and `0.3.2` to `0.3.1` image rollback/retry are
covered by the hosted recovery runs above. The combined matrix does not claim a
destructive-schema downgrade, arbitrary archive compatibility, real DNS/TLS,
real mail delivery, offsite-backup durability, or a production restore.

## Related Pages

- [Installation](Installation)
- [Upgrading](Upgrading)
- [Backup, Restore, and Rollback](Backup-Restore-and-Rollback)
- [Runtime and Operations](Runtime-and-Operations)
- [Security and Privacy](Security-and-Privacy)
