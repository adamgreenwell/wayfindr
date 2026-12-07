# AMD64 M06 disposable VM harness

The main-only `m06-amd64-failure-qualification.yml` workflow runs four separate
published-artifact drills: `disk_failure` and `backup_failure` on each Docker
image store. Each drill starts with a fresh Ubuntu 24.04 AMD64 KVM source guest,
then restores the clean recovery operation's exact retained archive on a
distinct fresh guest. The private handoff, keys, logs, and source disks stay
inside the disposable workflow. Only allowlisted JSON receipts are uploaded.

The default dispatch runs all four store/fault combinations. To bound public
metadata pressure, choose one `store` (`classic` or `containerd`) and one
`fault` (`disk` or `backup`) for a fresh one-job canary. Either selector can
remain at its default to run both values. The main-only guard, fresh guests,
artifact names, and evidence checks are identical for a selected job.
The [first four-job run](https://github.com/adamgreenwell/wayfindr/actions/runs/47733464423)
stopped each job at `operator_start (rate_limited)` after fault capture. It
published no case, and the bounded marker does not identify an HTTP status.
Those failed operations are not retried; a selected dispatch starts a fresh VM.
The [single classic/disk canary](https://github.com/adamgreenwell/wayfindr/actions/runs/47755407429)
also stopped at clean `operator_start (rate_limited)` after fault capture,
one-off cleanup, and a separate clean Plan. It uploaded no public artifact.
The Start diagnostic now exposes only a fixed step, HTTP status, and refusal
reason when a future fresh run fails; the original canary's private log did
not establish which request was limited.
The [diagnostic classic/disk run](https://github.com/adamgreenwell/wayfindr/actions/runs/47766766287)
confirmed `reauthenticate/429/other` before clean review or Start. Numeric
operator throttles on the published source share one signed-in user bucket:
the fault Plan and Start, then clean Plan, spend six requests inside a minute.
M06 now waits until 61 seconds after the completed fault Start before beginning
the separate clean Plan. Its Plan and Start spend four requests in the new
window; no refused Start is retried. The failed run uploaded no case or restore
evidence and adds no matrix cell.

The [next classic/disk run](https://github.com/adamgreenwell/wayfindr/actions/runs/47785158208)
passed that pacing, clean Plan, and clean Start, then the clean operation ended
`failed_safe`. It uploaded no case or restore evidence. The terminal phase alone
does not establish why it failed. On a future fresh run, the M06 clean terminal
classifier prints only the published helper's fixed phase, checkpoint, error,
apply, protection, mutation, and hold codes from the status already polled for
that operation. The full status stays in the disposable guest, and the
diagnostic does not repeat Plan or Start.

After adoption removes the scoped Actions token, the M06 source guest makes
an anonymous GET to the exact `v1.7.1` release API endpoint and discards its
body. It requires at least 44 remaining core requests after that probe: 24 for
the two real Plan/Start operations and 20 for other users of the public egress.
If the budget is low, it waits only until a verified reset plus five seconds
(at most 65 minutes), checks once more, and otherwise stops before either Plan.
The probe never provides metadata to the published planner or retries an
operation. Concurrent users can still consume the shared quota; a later
planner refusal remains a failed qualification.

The [classic/backup run](https://github.com/adamgreenwell/wayfindr/actions/runs/47865817527)
on exact main `42862fe6660d3b28079713e56885622ce9a77983` passed observer
adoption, the metadata-budget gate, and source-role capture, then stopped at
`m06_ordinary_backup_before (unknown, exit 1)` before the fault Plan or Start.
It uploaded no public artifact and adds no matrix cell. That marker cannot
identify whether the published backup command, local archive copy, offsite
readback, or manifest check failed. A future run emits only a fixed failing
stage from those existing checks; backup output, keys, archive paths, and
offsite details remain in the disposable guest. This diagnostic does not
retroactively explain the failed run or change the backup and restore gates.
The [containerd/backup run](https://github.com/adamgreenwell/wayfindr/actions/runs/47867434216)
on exact main `55e1b2a5a9cce39dd93db001757f58224b8cb43a` stopped at the same
stage and uploaded no artifact.

The [fresh classic/backup run](https://github.com/adamgreenwell/wayfindr/actions/runs/47883465280)
on exact main `a27f40521d869ce88bb2e51a1c15c576446a4d6e` passed the S3 gateway
setup, observer adoption, metadata budget, and source-role gate. Its fixed
`M06_ORDINARY_BACKUP_STAGE backup_command` marker locates exit 1 in the
published ordinary backup command before the verifier copy, fault, or restore.
The public marker identifies the step. The underlying cause is unknown. The
published v1.7.0 and v1.7.1 images use identical backup command, service, and
Laravel backup disk code.

The dedicated M06 gateway setup now runs the M03-tested Laravel backup disk
stream probe after the bucket check. It requires the exact M06 bucket, backup
disk, measured gateway endpoint, path-style mode, and installation prefix,
then writes, finds, reads back, and removes one fresh 4 KiB probe object.
Public output contains only fixed verdicts. If the published backup command
fails, the original guest log supplies a fixed `M06_BACKUP_REASON` code alongside
the stage marker.

The backup harness sets its guest files to owner-only permissions. After
`docker cp`, the verifier copies are owned by root inside the web container,
where the published PHP CLI runs as `wayfindr`. Both the ordinary and
protective offsite checks now make the copied PHP code readable before
invoking it as the web user. The copies contain only verifier code. The
specific assertion that stopped each earlier run remains unknown.

The disk drill mounts a measured 16 MiB tmpfs only over helper protective
custody after a reviewed Plan. The backup drill proves an ordinary offsite
backup, stops only a separate backup S3 gateway for one Start, restores that
gateway, and proves another ordinary backup. Both require `failed_safe /
previous_serving_verified`, no migration or configuration commit, the same five
source containers, signed HTTPS, authenticated private WSS, support, and all
nine run-keyed invariants. A separate Plan and Start then complete the published
`v1.7.0` to `v1.7.1` patch. The backup drill also compares the clean protective
archive with its exact offsite bytes.

After fault capture and source checks, the harness inspects all five Compose
roles and removes only the fault operation's exited backup one-off. It refuses
extra, changed, or running containers, then rechecks the source roles and the
fault and backup custody files before the clean Plan. A bounded cleanup receipt
is included in the public evidence. If fault capture fails, the workflow emits
only a fixed capture stage while the detailed log remains on the guest.

The schema-2 report is built from those observed receipts and validated locally.
The uploaded `report.json` marks its one case as **proposed**. No matrix cell is
accepted until the evidence is independently reviewed, merged, and passes
separate main CI. A passing local validator still reports the incomplete
100-cell matrix and the outstanding independent human acceptance.
