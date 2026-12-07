# AMD64 M15 published helper compatibility

This main-only workflow proposes the positive `old_app_new_helper` cell on each
AMD64 Docker image store. A fresh published v1.6.0 app with its official 0.11.0
helper prepares a real v1.7.0 Plan. That Plan ends at
`blocked / plan_reported / execution_not_available` before Start; this is the
normal reviewed-plan state, **not** a helper incompatibility refusal or an
accepted M15 case. It leaves an actual 0.11.0 journal record with no active
operation and no application mutation.

The source then uses the supported, separately published v1.7.2 distribution
to upgrade the idle helper to 0.11.1 while the app remains v1.6.0. The old
operation's ID, request, plan, phase, checkpoint, error, revision, and record
hash must match before and after the upgrade. An authenticated operator status
read and root helper history must both find it. The observer independently
binds the v1.6.0 app, v1.7.2 helper release, installed five-module bytes, and
completed upgrade receipt before a **new** v1.7.0 Plan and one authenticated
Start. The published minor update must reach `succeeded / serving_verified`.

The normal M01 fixture, source/target image identity, nine data invariants,
signed HTTPS, private WSS, support flow, post-archive erasure, private handoff,
ordinary restore on a separate empty VM, and changed restore boot ID are still
required. Only bounded hashes, fixed codes, release identities, and synthetic
operation IDs leave the guests. Passwords, sessions, raw journals, helper
credentials, keys, attachments, and the archive stay private.

The updated source must prove an authenticated private WSS subscription and
published nonce after the target is serving. Its bounded receipt is validated
and hashed into both the M15 scenario and target-serving evidence. The restore
VM's separate WSS proof remains required.

The default `store: both` dispatch runs fresh classic and containerd jobs.
Choosing `store: containerd` runs only the missing containerd lane on fresh
source and restore guests, without replaying an earlier operation or reusing
another job's artifact. In the first
[AMD64 run](https://github.com/adamgreenwell/wayfindr/actions/runs/47733514135),
classic produced a proposed schema-2 case recorded by
[PR #1378](https://github.com/adamgreenwell/wayfindr/pull/1378); its separate
main CI determines acceptance. Containerd attempt 1 stopped at
public helper metadata unavailability and attempt 2 stopped at an unclassified
old Plan failure. Neither attempt produced a public case. After the bounded
Plan diagnostic in [PR #1389](https://github.com/adamgreenwell/wayfindr/pull/1389)
passes its separate main CI, dispatch `containerd` and independently review
its new artifact.

The next containerd-only [run](https://github.com/adamgreenwell/wayfindr/actions/runs/47792890357)
passed the old published Plan, helper upgrade, journal preservation, observer
adoption, and helper provenance, then the newer operator Plan settled at
`blocked/prepare_started/prepare_failed` before Start. It produced no public
artifact or countable cell. On that exact unstarted failure, the containerd
guest now checks the new operation, v1.6.0 source roles, configuration, and
the old Plan journal before and after one separate read-only published CLI
observation. Only a fixed `M15_PLAN_PROBE` code leaves the guest. The original
operator Plan and Start are never resubmitted; a fresh run is needed to learn
the reason or collect an accepted receipt.

The next [containerd run](https://github.com/adamgreenwell/wayfindr/actions/runs/47858046653)
on `03ddf283aa8c44b1e5fcf2214153db02c2168733` failed at `m15_old_plan`
with `blocked/prepare_started/prepare_failed`. It stopped before the old
journal receipt, helper upgrade, and newer Plan, with no public artifact or
matrix cell. For that exact terminal, unstarted failure, the AMD64/containerd
guest now checks the pinned v1.6.0 image, 0.11.0 helper and executor, operation
custody, configuration, and five serving roles around one read-only CLI Plan
for v1.7.0. A fixed `M15_OLD_PLAN_PROBE` code describes the separate
observation. The harness returns the original Plan failure.

`new_app_old_helper` remains blocked. Every published app with a managed
updater contract through v1.7.2 requires protocol 1 and helper 0.4.0 or newer;
0.4.0 is the first published helper. A synthetic 0.3.0 helper, hand-replaced
files, or an app without managed enrollment cannot establish that cell.

Local tests and a passing job alone do not accept a matrix cell. Review the
schema-2 report, independent restore and separate main CI first.
