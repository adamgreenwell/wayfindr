# AMD64 M07 request qualification harness

The main-only workflow `m07-amd64-requests-qualification.yml` proposes four
M07 cells: `duplicate_requests` and `conflicting_operations` on classic and
containerd. Each cell starts with a fresh Ubuntu 24.04 AMD64 KVM source VM,
installs the exact published `v1.7.0` release, enrolls the published helper,
and updates to published `v1.7.1`. It reuses the M01 source fixture, observer,
offsite protective archive, independent fresh restore VM and cold-boot checks.

The default `store: both` and `kind: all` dispatch runs all four store/request
combinations. Choosing `kind: conflict` with both stores runs the two missing
conflicting-operation cases with fresh guests. Selecting `store: classic` or
`store: containerd` limits either kind choice to that store, so `kind: conflict`
with one store dispatches one qualification job. The main-only guard and all
evidence checks are unchanged. In
[the first four-case run](https://github.com/adamgreenwell/wayfindr/actions/runs/47734210297),
both duplicate jobs passed and were independently audited in
[PR #1387](https://github.com/adamgreenwell/wayfindr/pull/1387). That evidence
was proposed pending its separate merged-main CI. Both conflict jobs
failed before a public case at the hidden pull gate. The
[gate repair in PR #1386](https://github.com/adamgreenwell/wayfindr/pull/1386)
and conflict-only selector were merged. A [fresh conflict-only run](https://github.com/adamgreenwell/wayfindr/actions/runs/47754062493)
on main `ad977f2d03973f2435ea415a41147db3e9415df9` failed in both stores
before Start at `M07_GATE_PREFLIGHT helper_original_exec`: the copied Docker
binary was visible and byte-matched in the helper's namespace, but execution
from the runtime directory failed. Neither run produced a public case; no
conflict cell is counted. Retry only the missing cases after this executable
path repair passes separate merged-main CI.

The next [classic conflict run](https://github.com/adamgreenwell/wayfindr/actions/runs/47802927943)
on exact five-check-green main `ab4de1e77b47b9be89f5b4f0ff43e469ff1f1c0c`
passed Plan and armed the pull gate, but the published Start review returned
`503 metadata_rate_limited` before Start was accepted. It uploaded no case and
adds no cell. On a fresh conflict run, the guest now checks the same source web
container's anonymous GitHub core budget after observer adoption removes the
scoped token and before the first Plan. It makes one GET to the fixed public
`v1.7.2` release endpoint, discards the body, and requires at least 44 core
requests remaining after that probe: 24 reserved for M07 Plan and Start
verification and 20 for other users of the shared egress. A low budget permits
one wait for a verified reset within 65 minutes and one reprobe; contradictory,
unknown, or still-low quota stops before Plan. The check does not supply
metadata to the published planner or retry an operator Plan or Start. Concurrent
users can still spend the shared bucket after the check, so a later refusal
remains a failed case.

The duplicate probe replays one Plan request, starts and cancels that operation
with a replayed Cancel identity, and proves that no archive or migration was
created. It then prepares a new operation, replays its Plan identity, completes
one update, and replays its Start identity after terminal success. The conflict
probe holds the published helper at its exact target-image Docker pull on the
disposable source guest. It submits a different Plan identity after the original
Start is accepted, observes `409 helper_refused:operation_busy`, verifies the
still-serving source, then releases the unchanged pull and restores the original
Docker binary so the accepted operation can finish. The gate receipt records
the exact published image reference, the held checkpoint, and the binary
restoration. Both probes verify source role IDs, nine run-keyed invariants,
configured HTTPS, support flow and private WSS during refusal.
They require one accepted Start, backup, migration intent, migration
verification and archive for the successful operation.

The duplicate probe carries the first successful password proof and its private
session cookie into the subsequent Plan and Start requests. The published server
checks that proof on every write. A bounded local expiry marker renews the proof
only near its 300-second limit; extra reauthentication during a fast replay
would exhaust the operator's shared one-minute throttle bucket.

The published helper's systemd unit has `PrivateTmp=true`, so the root-only
pull gate lives at `/run/wayfindr-updater/m07-pull-gate`. The byte-checked
original Docker binary lives in the helper's existing executable code directory
at `/usr/local/lib/wayfindr-updater`. The harness verifies the wrapper's bytes
while making its inode root-owned with mode 0500 before mounting it over Docker.
Before Start, the harness checks the mounted wrapper's ownership, mode, and
checksum, the exact expected image reference, and the original binary's bytes
in the helper's own mount and root namespace. It runs `--version` on the
original and through the mounted wrapper with the helper's user and group,
empty capabilities, and restricted environment. Both commands must return the
same Docker version. It also verifies that the gate is writable there. A failed
preflight emits only a fixed stage code and refuses to send Start.

The [next classic run](https://github.com/adamgreenwell/wayfindr/actions/runs/47812489505)
on main `051b727e6491f71289e55ed273ec3a8eaf0a6be1` passed the budget check and
admitted Start. The held probe timed out with the wrapper and gate visible, no
pull marker, and the bounded helper state `other/other/other`. It produced no
artifact or cell. The harness had preserved the upload user's ownership on the
bound wrapper. The published helper requires root ownership on Docker before
the download, and the original preflight checked the wrapper's bytes without
checking its owner or executing it. The bounded job output does not establish
the exact terminal helper state.

If the source never observes the held pull, the guest emits one fixed diagnostic
line with host/helper Docker wrapper visibility, helper access to the gate,
and bounded helper phase, checkpoint and error codes. These codes do not by
themselves establish whether the target pull was attempted. The diagnostic
does not change the helper or retry the update.
The operation ID, image reference, raw helper state and mount paths stay in the
disposable guest.

The [classic rerun](https://github.com/adamgreenwell/wayfindr/actions/runs/47828622839)
on main `9d73f0975b46fb53c6a35ee0e935ae6d01d3374f` held the target pull,
observed the authenticated conflict refusal and healthy
source, and finished the accepted update through target verification. It
then failed the final requests step before restore, with no public artifact
or accepted cell. Its public log does not identify the failed assertion.
The conflict final check now reads the host helper's status and history and
inspects archive custody without loading operator cookies or reauthenticating.
The authenticated conflict refusal and the duplicate lane's final Start replay
still run as before. If the final host proof fails, the source runner exports
only its fixed stage label.

The next [classic conflict run](https://github.com/adamgreenwell/wayfindr/actions/runs/47871203223)
on exact main `f2ca17b8c4a2cbe6cbc25b7774883b958a597165` passed observer
adoption, then stopped with `M07_METADATA_BUDGET budget_unverified` before
Plan. It produced no public artifact or matrix cell. The roughly 14-minute
interval is consistent with the existing single reset wait. The bounded log
cannot distinguish an invalid second probe from a valid result below the
reserve. The harness now reports fixed codes for invalid context, an invalid
first probe, a failed reset wait, an invalid second probe, or a budget still
below the reserve after the wait. The existing web-container probe retains the
44-request reserve, one optional bounded wait, and at most two GETs.

Only bounded JSON receipts are uploaded. Operator credentials, cookies, full
helper state and the archive remain inside the disposable run. The workflow
produces proposed schema-2 cases; no matrix cell is accepted until a main-only
KVM run and independent evidence review.
