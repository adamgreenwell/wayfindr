# Managed-update failure and recovery qualification

This is the execution plan and evidence boundary for [U8 / #1115](https://github.com/adamgreenwell/wayfindr/issues/1115).
It extends the [disposable-VM evidence contract](disposable-vm-evidence.md)
for the [independent host updater](managed-updater.md). It does not record a
completed managed VM qualification. The managed source-to-target matrix below
remains **unqualified**. Individual failed or partial attempts retain their
stated limits. Actual source and ordinary-recovery observations are recorded
separately. Bounded cases alone do not complete the matrix.

## Current accepted checkpoint — December 8, 2026 UTC

The accepted bounded matrix is **88/100** distinct scenario/platform/store
cells. Independent evidence review and five green checks on each evidence PR's
exact merged-main commit accepted these additions after the 54-cell checkpoint:

| Evidence PR | Newly accepted cells | Merged-main CI | Running total |
| --- | --- | --- | --- |
| [#1373](https://github.com/adamgreenwell/wayfindr/pull/1373) | M08 `long_jobs` / classic | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47732070789) | **55/100** |
| [#1378](https://github.com/adamgreenwell/wayfindr/pull/1378) | M08 `long_jobs` / containerd; M15 `old_app_new_helper` / classic | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47738662803) | **57/100** |
| [#1379](https://github.com/adamgreenwell/wayfindr/pull/1379) | M12 `interrupted_migration` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47740245966) | **59/100** |
| [#1380](https://github.com/adamgreenwell/wayfindr/pull/1380) | M13 `broken_realtime` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47740291071) | **61/100** |
| [#1387](https://github.com/adamgreenwell/wayfindr/pull/1387) | M07 `duplicate_requests` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47741643113) | **63/100** |
| [#1381](https://github.com/adamgreenwell/wayfindr/pull/1381) | M13 `broken_origin` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47743212868) | **65/100** |
| [#1406](https://github.com/adamgreenwell/wayfindr/pull/1406) | M10 `helper_restart` / containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47779663917) | **66/100** |
| [#1422](https://github.com/adamgreenwell/wayfindr/pull/1422) | M10 `helper_restart` / classic | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47799745607) | **67/100** |
| [#1438](https://github.com/adamgreenwell/wayfindr/pull/1438) | M13 `stale_services` / classic | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47846441939) | **68/100** |
| [#1445](https://github.com/adamgreenwell/wayfindr/pull/1445) | M13 `stale_services` / containerd, M06 `disk_failure` / classic, M04 `unsupported_ownership` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47866647285) | **72/100** |
| [#1453](https://github.com/adamgreenwell/wayfindr/pull/1453) | M06 `disk_failure` / containerd, M14 `authorization` and `protocol_boundary` / classic and containerd, M15 `old_app_new_helper` / containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47879222637) | **78/100** |
| [#1454](https://github.com/adamgreenwell/wayfindr/pull/1454) | M05 `metadata_failure` and `pull_failure` / classic, M06 `backup_failure` / classic, M07 `conflicting_operations` / classic and containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47904464880) | **83/100** |
| [#1458](https://github.com/adamgreenwell/wayfindr/pull/1458) | M06 `backup_failure` / containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47911866843) | **84/100** |
| [#1465](https://github.com/adamgreenwell/wayfindr/pull/1465) | M05 `metadata_failure` and `pull_failure` / containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47959361923) | **86/100** |
| [#1475](https://github.com/adamgreenwell/wayfindr/pull/1475) | M15 `old_app_new_helper` on ARM64/classic and ARM64/containerd | [Five green checks](https://github.com/adamgreenwell/wayfindr/actions/runs/48117027099) | **88/100** |

The #1406 acceptance is bound to its exact merged-main commit
`412f174af37a20a68fdd0bf842f7f30b2a988581` and the separate push CI above.
The #1422 acceptance is bound to its exact merged-main commit
`ab4de1e77b47b9be89f5b4f0ff43e469ff1f1c0c` and the separate push CI above.
The #1438 acceptance is bound to its exact merged-main commit
`9ae11bd38942b6d6d33e1002835dec9965c0d522` and the separate push CI above.
The #1445 acceptance is bound to its exact merged-main commit
`55e1b2a5a9cce39dd93db001757f58224b8cb43a` and the separate push CI above.
The #1453 acceptance is bound to its exact merged-main commit
`2da61faf73c5f5b7fbb20e33047dcebb5955c233` and the separate push CI above.
The #1454 acceptance is bound to its exact merged-main commit
`400ab6b1321e75371f6eea8ea5ad7cb0bd130364` and the separate push CI above.
The #1458 acceptance is bound to its exact merged-main commit
`567e4403df78563591b0ee8ff44127ee0afdbe7d` and the separate push CI above.
The #1465 acceptance is bound to its exact merged-main commit
`0734c6c56aaf779d5cf15155d68e17899571974f` and the separate push CI above.
The #1475 acceptance is bound to its exact merged-main commit
`fce21c0b91c3a5779260952e1b463028ce297fb2` and the separate push CI above.

The M06 and M07 reports in #1454 and the containerd reports in #1458 and
#1465 retain
`evidence_review_pending: true` and `managed_update_cases_added: 0`. The
older M05 report contains `managed_update_cases_added: 2` and omits
`evidence_review_pending`. All six immutable reports retain
`full_matrix_complete: false`.

The twelve remaining U8 cells require published artifacts. They cover
M02 `major_actions` and `below_floor` and M15 `new_app_old_helper` across
the four native platform/store combinations. Independent non-author U9
enrollment, reconnect, and recovery acceptance also remain open. Managed
updates remain **unqualified for production**. The sections below retain
their dated proposal states and historical totals.

## Proposal — December 8 ARM64 M15 old app with new helper

Two local native ARM64 runs exercised `old_app_new_helper` on classic
`overlay2` and containerd. Published v1.6.0 with helper 0.11.0 wrote an old
Plan journal, the published v1.7.2 helper upgrade installed 0.11.1 and kept
that journal readable, and one new authenticated Plan and Start completed the
published v1.7.0 app update. Each run also passed independent ordinary restore,
erasure replay, and a restore cold boot with a changed boot ID. The
[evidence index](evidence/managed-update/README.md#proposal--december-8-2026-arm64-m15-old-app-with-new-helper)
records the exact harness, case hashes, and validator results.

The captured reports each propose one cell and retain
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The capture-time accepted count was
**86/100**. The checkpoint above records the subsequent independent review
and merged-main CI that accepted both cells.

## Proposal — December 8 AMD64/containerd M05 metadata and pull failures

The successful [hosted M05 job](https://github.com/adamgreenwell/wayfindr/actions/runs/47945205960/job/147072593730)
on exact harness `1159a1e840fe398bff356485a25ac566247ae0fb`
produced the `metadata_failure` and `pull_failure` refusal cases. Each left the
original serving source with zero mutations. A separate clean operation
succeeded, and its retained source archive restored on a distinct empty VM;
the restore passed original certificate, proxy, role, data, and service checks
after a cold boot with a changed boot ID. The [schema-2 case](evidence/managed-update/2026-12-08-m05-metadata-and-pull-failure-amd64-containerd-schema2.json)
and [bounded report](evidence/managed-update/2026-12-08-m05-metadata-and-pull-failure-amd64-containerd-run-detail.json)
are unchanged files from [hosted artifact 16118793164](https://github.com/adamgreenwell/wayfindr/actions/runs/47945205960/artifacts/16118793164).
The [evidence provenance](evidence/managed-update/README.md#proposal--december-8-2026-amd64containerd-m05-metadata-and-pull-failures)
records the ZIP and file hashes, pinned versions, reconstruction, and
validator's four expected global limitations.

The report proposes two cells but retains `evidence_review_pending: true`,
`managed_update_cases_added: 0`, and `full_matrix_complete: false`.
The capture-time checkpoint was **84/100**. The acceptance row above records
the subsequent review and merged-main CI. Managed updates remain unqualified
for production.

## Historical six-cell proposal — December 7 AMD64 M06, M14, and M15

M06 containerd preserved the source after a custody-space refusal and
completed a separate clean update. M14 verified operator authorization and
helper protocol boundaries before one authenticated update on each store.
M15 containerd verified that the old journal stayed readable after the
published helper upgrade and completed the published app update. Each
hosted run verified an independent ordinary restore and a changed boot ID.
[M06 evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64containerd-m06-disk-failure) ·
[M14 classic evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64classic-m14-authorization-and-protocol-boundary) ·
[M14 containerd evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64containerd-m14-authorization-and-protocol-boundary) ·
[M15 evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64containerd-m15-old-app-with-new-helper)

The accepted ledger had reached **72/100** before #1453 merged. Independent
review and five green checks on the exact evidence merge accepted six
distinct cells, bringing the matrix to **78/100**.
[Evidence PR #1453](https://github.com/adamgreenwell/wayfindr/pull/1453) ·
[Merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47879222637)

## Historical four-cell proposal — December 7 AMD64 M13, M06, and M04

M13 containerd stopped the target queue and recovered the held operation. M06
classic verified safe refusal under a custody-space constraint and completed a
separate clean update.
The two M04 cases used six complete Docker owner pairs and one shared
Docker-free host-PHP pair, assembled locally from checksummed receipts from
two runs. Each case includes independent ordinary restore and a cold boot
with a changed boot ID.
[M13 evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64containerd-m13-stale-services) ·
[M06 evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64classic-m06-disk-failure) ·
[M04 evidence](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64-m04-unsupported-ownership)

The matrix was **68/100** when these cases were proposed. Independent review
and five green checks on the exact evidence merge accepted four distinct
cells, bringing the matrix to **72/100**.
[Evidence PR #1445](https://github.com/adamgreenwell/wayfindr/pull/1445) ·
[Merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47866647285)

## Historical sixty-eighth-cell proposal — December 7 AMD64/classic M13 stale services

The classic KVM job on `9a6cad6176d58c4610078e65e10c50c0a0a69655` held the
update on a stale target queue and recovered the same operation. The exact
source archive restored on a distinct empty VM, where the cold boot changed
the boot ID and passed postboot verification. The final builder then raised
`NameError: name 'HEX' is not defined`. The failed job preserved 24 bounded
receipts in artifact `16067997985`. The schema-2 case and recovery detail were
reconstructed offline with the #1436 matcher correction, and the validator
recognized the single `stale_services` case with only matrix-wide issues.
[Evidence provenance and hashes](evidence/managed-update/README.md#historical-proposal--december-7-2026-amd64classic-m13-stale-services)

The matrix was **67/100** when this case was proposed. Independent review
and five green checks on the exact evidence merge accepted one distinct cell,
bringing the matrix to **68/100**.
[Evidence PR #1438](https://github.com/adamgreenwell/wayfindr/pull/1438) ·
[Merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47846441939)

## Historical sixty-seventh-cell proposal — December 7 AMD64/classic M10 helper restart

The [fresh classic run](https://github.com/adamgreenwell/wayfindr/actions/runs/47793794760)
on exact main `54b9f66885415a6ceeca753f851a1605dde2910e` passed. Public
artifact `16048793019` has ZIP SHA-256
`46cc4522f1385b001fd460049568c9a1ecb481bf8b1ff6d617ed5b9a59b4cbb3`.
The uploaded [schema-2 case](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-classic-schema2.json)
has SHA-256 `5840da6d92d66546c5374bd9fef50edf15c28f3f32293f981c39e9bb1ad8901f`;
the [bounded detail](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-classic-detail.json)
and [captured report](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-classic-report.json)
retain the distinct operations and independent restore receipts.

Preparation reconciled without mutation, protected pre-migration recovered to
the source, and the single migration one-off recovered to the published target.
The exact source archive was ordinarily restored on a different empty classic
VM. Nine source-matched invariants, five roles, original TLS, private WSS,
support, and a changed-boot-ID cold boot passed; the local case issues are empty.
The generated report preserves `evidence_review_pending: true`,
`managed_update_cases_added: 0`, and `full_matrix_complete: false`.
The target had no pending DDL, and browser broadcast authorization and
independent non-author acceptance remain open. At this proposal checkpoint,
independent evidence review and five green checks on the evidence PR's exact
merged-main commit were still required, and the accepted matrix was **66/100**.
Those gates passed for [#1422](https://github.com/adamgreenwell/wayfindr/pull/1422)
and its [merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47799745607),
so this classic cell brought the accepted matrix to **67/100** at that time.
Managed updates remain **unqualified for production**.

## Historical 65-cell proposal — December 7 AMD64/containerd M10 helper restart

The [native run](https://github.com/adamgreenwell/wayfindr/actions/runs/47772821555)
on exact main `385646ad22881df6eec075d0b0097c64041454f2` passed only the
containerd job. Its artifact `16039866566` has ZIP SHA-256
`27152f64e7b1ac15776c2e0e280a9526372f307618fedeb6a4fbe4d7fab3eb7b`;
the [schema-2 case](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-containerd-schema2.json)
has SHA-256 `8ef7295bbcb5eb3f909980416b8e912121dfd45cb8646b571b4b4897bd4e0d71`.
The [bounded detail](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-containerd-detail.json)
and [run report](evidence/managed-update/2026-12-07-m10-helper-restart-amd64-containerd-report.json)
retain the three interruption, custody, and distinct-VM restore receipts.
The classic job failed at Plan with `metadata_rate_limited` before Start and
contributes no cell.

Preparation reconciled to blocked without mutation; protected pre-migration
recovered to the original serving source; and the migration one-off recovered
the same operation to a verified published target without a duplicate run.
The exact source archive was restored on a different empty VM. Its cold boot
changed the boot ID. Before reboot, the restore verified nine data invariants,
source roles, original TLS, private WSS, and support. The postboot check
verified five running roles, Caddy, S3 readiness, HTTPS with the original TLS
leaf, and nine invariants. The generated report records zero local case issues,
but preserves `evidence_review_pending: true`, `managed_update_cases_added: 0`,
and `full_matrix_complete: false`. The target had no pending DDL; browser
session broadcast authorization and independent non-author acceptance remain
open. At this proposal checkpoint, independent review and five green checks on
the evidence PR's exact merged-main commit were still required, and the accepted
matrix was **65/100**. Those gates passed for [#1406](https://github.com/adamgreenwell/wayfindr/pull/1406)
and its [merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47779663917),
so this containerd cell is included in the **66/100** current checkpoint above.
The classic M10 cell remains absent; managed updates remain **unqualified for
production**.

## Previous 54-cell checkpoint

At the preceding checkpoint, the accepted bounded baseline was **54/100**.
The two M03 cells in
[PR #1355](https://github.com/adamgreenwell/wayfindr/pull/1355) passed
[five merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47719151910),
advancing the count from **48/100** to **50/100**. Four M09/M11 cells in
[PR #1363](https://github.com/adamgreenwell/wayfindr/pull/1363) then passed
[five separate merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47724380832),
bringing it to **54/100**. At that checkpoint, the M08 AMD64/classic case
was proposed as the fifty-fifth cell; the first containerd replay failed and
contributed no cell.
The previous 46 counted both distinct ARM64/containerd M14 cells in the
[merged report](evidence/managed-update/2026-12-05-m14-authorization-protocol-arm64-containerd-schema2.json),
accepted through [PR #1280](https://github.com/adamgreenwell/wayfindr/pull/1280)
and its [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47529361209).
The two AMD64 M02 cases below were retained by [PR #1314](https://github.com/adamgreenwell/wayfindr/pull/1314).
Their [two-job KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47635099049)
and separate [five green merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47638158123)
passed. Independent review matched both uploaded cases and detail reports to
their committed bytes. Historical numbered sections retain their dated counts.

Evidence boundary and recheck: the six AMD64 M01/M02 cells below originally
used a restore wrapper that could print `handoff_check passed` after a failed
destination-side checker. That line alone did not prove checker success.
[PR #1352](https://github.com/adamgreenwell/wayfindr/pull/1352) made these
failures explicit; its [five main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47704889968)
passed. Fresh source and distinct restore VMs then rechecked all six cells on
exact main `bf2c39d6ccb8163ba2fcf980d25c57284805e19e`:

- M01 stable patch: [classic, attempt 2](https://github.com/adamgreenwell/wayfindr/actions/runs/47706945676/attempts/2) and [containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47706953210).
- M01 stable minor: [classic](https://github.com/adamgreenwell/wayfindr/actions/runs/47706958435) and [containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47706964482).
- M02 published skipped span: [classic and containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47706970307).

Independent review matched each bounded public report to its schema-2 case
hash. Each job explicitly passed the corrected destination `handoff_check`,
archive restore, source-matched data and roles, TLS, private WebSocket, support,
and postboot checks on the distinct VM. Case-local validator issues were empty.
The [first patch/classic attempt](https://github.com/adamgreenwell/wayfindr/actions/runs/47706945676/attempts/1)
failed before restore at Plan (`blocked/prepare_started/prepare_failed`); its
bounded output does not reveal the cause. Attempt 2 passed. These are rechecks
of existing cells, so those six remain counted in the **48/100** pre-M03
baseline; the full matrix and independent non-author acceptance remain open.

## December 6 AMD64/classic M08 long jobs — proposed fifty-fifth of 100

The [main-only KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47723839673)
on `f75fc1a29efcc160db6f6818e9e905511bb4ca0f` passed after that commit's
[five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47722516205).
It used published `v1.7.1` and `v1.7.2` images and helper 0.11.1 on a fresh
Ubuntu 24.04 AMD64/classic source VM. A distinct empty classic VM ordinarily
restored the exact source archive. The [schema-2 case](evidence/managed-update/2026-12-06-m08-long-jobs-amd64-classic-schema2.json)
and [bounded report](evidence/managed-update/2026-12-06-m08-long-jobs-amd64-classic-detail.json)
are byte-for-byte copies from public artifact `16018617950`.

A real PostgreSQL transaction remained active past the 120-second drain
deadline. The helper held maintenance and stopped the source roles without a
force kill, refused backup with exit 79, created no archive, and never started
migration. After the writer committed, explicit recovery returned the same
five source roles at `failed_safe / previous_serving_verified`. The harness
verified and removed only that stopped backup one-off before another Plan. A
second 70-second transaction was still active after drain and committed before
backup; its single reviewed Start finished `succeeded / serving_verified`
with five target roles and two committed probe rows.

The independent restore replayed a post-archive erasure, matched all nine
source invariants, recovered original keys and TLS/proxy identity, five source
roles, configured HTTPS, private WSS, support, and both writer rows. Its cold
boot changed the boot ID and passed S3 readiness and all nine invariants again.
The seven scenario checks are true and the case-local updater validator has
zero issues. The full validator still exits `2` for missing matrix coverage;
user-session broadcast authorization and independent non-author acceptance
remain open. The separate [containerd replay](https://github.com/adamgreenwell/wayfindr/actions/runs/47723848237)
failed before a public case was produced, so this proposal covers classic only.

## December 6 AMD64 M09 network loss and M11 VM reboot — fifty-first through fifty-fourth of 100

Three [GitHub-hosted KVM runs](https://github.com/adamgreenwell/wayfindr/actions/runs/47718706275)
on pinned main `149328d5d4209f487d193bd5bae79d35c95b03fc` completed four
bounded AMD64 cells. Each used a fresh Ubuntu 24.04 source VM and a distinct
fresh restore VM with Docker 29.1.3 and Compose 5.8.1. Both classic `overlay2`
and containerd image stores were exercised. Independent review matched each
uploaded public report to its exact schema-2 case bytes. Each case has zero
local scenario issues; its full validator exits `2` for the still incomplete
matrix, rather than for M09 or M11.

| Cell | Published source to target | Public case and bounded report |
| --- | --- | --- |
| M09 AMD64/classic | `v1.7.0` to `v1.7.1` | [Schema 2](evidence/managed-update/2026-12-06-m09-browser-network-loss-amd64-classic-schema2.json), [report](evidence/managed-update/2026-12-06-m09-browser-network-loss-amd64-classic-detail.json) |
| M09 AMD64/containerd | `v1.7.0` to `v1.7.1` | [Schema 2](evidence/managed-update/2026-12-06-m09-browser-network-loss-amd64-containerd-schema2.json), [report](evidence/managed-update/2026-12-06-m09-browser-network-loss-amd64-containerd-detail.json) |
| M11 AMD64/classic | `v1.7.1` to `v1.7.2` | [Schema 2](evidence/managed-update/2026-12-06-m11-vm-reboot-amd64-classic-schema2.json), [report](evidence/managed-update/2026-12-06-m11-vm-reboot-amd64-classic-detail.json) |
| M11 AMD64/containerd | `v1.7.1` to `v1.7.2` | [Schema 2](evidence/managed-update/2026-12-06-m11-vm-reboot-amd64-containerd-schema2.json), [report](evidence/managed-update/2026-12-06-m11-vm-reboot-amd64-containerd-detail.json) |

In the [M09 two-store run](https://github.com/adamgreenwell/wayfindr/actions/runs/47718706275),
one reviewed Start was accepted before the client reset its connection without
reading the HTTP response. Host progress advanced while disconnected. A fresh
operator login reopened the same operation, Plan, host generation, and Start
identity through console, status, events, and history reads without another
mutation. The journal retained one start, protective backup, and migration
intent. Both targets reached `succeeded / serving_verified` with five fresh
pinned roles, nine fixture invariants, signed HTTPS, private WSS, and support.

In the M11 [classic](https://github.com/adamgreenwell/wayfindr/actions/runs/47718720256)
and [containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47718725921)
runs, the enrolled helper was upgraded while idle from 0.11.0 to 0.11.1. The
same source guest rebooted at `restarting / target_restart_intent` after one
verified migration intent and before target creation. Its boot ID changed;
Docker and the updater returned under systemd, while maintenance and archive
holds remained. The helper reported `recovery_required` at the retained
checkpoint and refused automatic resume. An explicit `recover-apply` completed
the same operation at `succeeded / serving_verified` with verified target
roles, signed origin, private WSS, support, and nine invariants.

All four cases retained an archive, replayed the post-archive erasure on a
distinct restore VM, and verified the nine source-matched invariants, both
attachment stores, five source roles, original TLS/proxy identity, private
WSS, and support. Each restore VM then cold booted and passed S3 readiness and
the invariant check again. The [evidence index](evidence/managed-update/README.md)
records the exact public hashes and artifact IDs. Private handoffs, credentials,
and VM disks remain outside this repository. Browser user-session broadcast
authorization, the rest of the matrix, and independent non-author acceptance
remain open. Managed updates remain unqualified for production.

## December 6 AMD64 M03 recorded identity conflict — forty-ninth and fiftieth of 100

The [two-store GitHub-hosted KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47709199798)
used distinct fresh AMD64 source and restore guests for classic `overlay2`
and containerd, each with Docker 29.1.3 and Compose 5.8.1. A deliberately
conflicting recorded commit against the running published `v1.7.1` image made
the published `v1.7.2` Plan report `identity_conflict` with both identity
blockers. The helper blocked at `plan_reported / identity_unverified` before
mutation; authenticated Review and Start refused with `409 / plan_not_ready`.
The original five roles, signed HTTPS, private WSS, support flow, and nine
populated invariants stayed intact. This covers an **unverified recorded
source identity**, not a genuinely old unsupported running image.

After refusal, each source made an ordinary manual backup, verified exact
offsite bytes, and erased one synthetic visitor. Each private handoff passed
the destination-side checker on a distinct empty guest. Caddy archive hash
custody, original keys, ordinary source restore, both attachment stores,
post-erasure invariants, five original roles, TLS/proxy identity, signed HTTPS,
private WSS, and support passed. A cold boot changed each restore boot ID and
passed S3 readiness and invariant verification again. [PR #1353](https://github.com/adamgreenwell/wayfindr/pull/1353)
repaired the archive-root check; its separate
[five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47707194730)
passed before the VM run.

The [classic schema-2 case](evidence/managed-update/2026-12-06-m03-legacy-identity-amd64-classic-schema2.json)
and [detail](evidence/managed-update/2026-12-06-m03-legacy-identity-amd64-classic-detail.json)
have case SHA-256 `b45bf12b5fb041664edb58ed622c9673dd2ffa94abf218f5f7bd1e9b5b578039`
and uploaded artifact digest
`sha256:a70cd3f2118df19f14fa359721b5ef24e6bc83844337b05ee44b6f764436ee56`.
The [containerd schema-2 case](evidence/managed-update/2026-12-06-m03-legacy-identity-amd64-containerd-schema2.json)
and [detail](evidence/managed-update/2026-12-06-m03-legacy-identity-amd64-containerd-detail.json)
have case SHA-256 `c9e609bd77a7305006961223442e38828b16e12bc0b5cb2205c4fe5f645300cf`
and uploaded artifact digest
`sha256:fd817d0e262fbc11da28490f44268b27dcf86cc56ac573d4dcb814468e9d6b0c`.
Both local `legacy_identity` cases have zero issues. The full validator exits
`2` for the remaining scenarios and platform/store cells. The wider matrix
and independent non-author acceptance remain open.
[PR #1355](https://github.com/adamgreenwell/wayfindr/pull/1355) and its
[five green merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47719151910)
raised the accepted count from **48/100** to **50/100**.

## December 6 AMD64/containerd M02 published skipped span — forty-eighth of 100

Separate fresh Ubuntu 24.04 AMD64/containerd guests exercised a direct,
published `v1.7.0` to `v1.7.2` managed update. The actual skipped `v1.7.1`
release and image were checked without being applied. The enrolled helper was
upgraded while idle through the supported published `v1.7.2` distribution to
0.11.1. One authenticated Plan and Start reached `succeeded /
serving_verified`; the five fresh target roles, signed HTTPS, private WSS,
support flow, and nine populated invariants passed. A visitor erasure followed
the protective archive.

A distinct empty guest validated the private handoff and ordinarily restored
the `v1.7.0` archive without force. It replayed the erasure and verified both
attachment stores, nine post-erasure invariants, original TLS/proxy identity,
five source roles, private WSS, and support flow. A cold boot changed its boot
ID and passed S3 readiness and the one-shot invariant check. The [schema-2
AMD64/containerd skipped-span case](evidence/managed-update/2026-12-06-m02-skipped-span-amd64-containerd-schema2.json)
has zero local M02 issues. This is one accepted bounded cell. The full matrix
and independent non-author human acceptance remain open; managed updates remain
unqualified for production.

## December 6 AMD64/classic M02 published skipped span — forty-seventh of 100

Separate fresh AMD64/classic `overlay2` guests ran the same actual published
`v1.7.0` to `v1.7.2` direct span after verifying skipped `v1.7.1` and
upgrading the idle helper from 0.11.0 to 0.11.1. One authenticated Plan and
Start reached `succeeded / serving_verified` with five target roles, signed
HTTPS, private WSS, support flow, and nine populated invariants. After a real
post-archive erasure, a distinct empty guest ordinarily restored the private
hash-checked handoff, replayed the erasure, and verified both attachment
stores, nine invariants, original TLS/proxy identity, five source roles,
private WSS, and support flow. A cold boot changed its boot ID and retained
the data and serving checks after S3 readiness.

The [schema-2 AMD64/classic skipped-span case](evidence/managed-update/2026-12-06-m02-skipped-span-amd64-classic-schema2.json)
has zero local M02 issues. This is one accepted bounded cell. The full matrix
and independent non-author human acceptance remain open.

## December 6 AMD64/containerd M01 published stable minor — forty-fifth of 100

Fresh Ubuntu 24.04 AMD64 guests with Docker 29.1.3 and the containerd image
store exercised published `v1.6.0` to `v1.7.0` with the source release's
official helper 0.11.0. One authenticated Plan and Start reached `succeeded /
serving_verified`; all five replacement roles used the verified AMD64 image.
Signed HTTPS, authenticated private WSS, the support loop, and nine populated
synthetic invariants passed. A visitor erasure followed the protective archive.

A distinct empty guest validated the private handoff and ordinarily restored
the `v1.6.0` archive. Nine source-matched post-erasure invariants, both
attachment stores, the original TLS/proxy identity, five roles, private WSS,
and support flow passed. A cold boot changed the restore boot ID; a bounded
read-only S3 readiness probe preceded the one-shot nine-invariant verifier,
and runtime, TLS, and data checks passed again. The [schema-2 AMD64/containerd
stable-minor case](evidence/managed-update/2026-12-06-m01-stable-minor-amd64-containerd-schema2.json)
has zero local M01 issues. The full matrix and independent non-author human
acceptance remain open; managed updates remain unqualified for production.

## December 6 AMD64/classic M01 published stable minor — forty-fourth of 100

Fresh Ubuntu 24.04 AMD64 guests with Docker 29.1.3 and classic `overlay2`
exercised the published `v1.6.0` to `v1.7.0` minor span with the source
release's official helper 0.11.0. The authenticated managed update reached
`succeeded / serving_verified`; five target roles, signed HTTPS, private WSS,
and nine populated invariants passed. After a post-archive visitor erasure,
a distinct empty guest ordinarily restored the private handoff and verified
the nine post-erasure invariants, original TLS/proxy identity, five roles,
support loop, and private WSS. A cold boot changed the restore boot ID and
retained the serving checks.

The [schema-2 AMD64/classic stable-minor case](evidence/managed-update/2026-12-06-m01-stable-minor-amd64-classic-schema2.json)
has zero local M01 issues. [PR #1309](https://github.com/adamgreenwell/wayfindr/pull/1309)
merged at `e7acbe680fb0923c77b35c2577e7e687576352c7`, and
[all five separate main CI checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47623857816)
passed. Accepted bounded coverage is **44/100**. The AMD64/containerd minor
cell, wider matrix, updater-reboot case, and independent non-author acceptance
remain open; managed updates remain unqualified for production.

## December 6 AMD64/containerd M01 published stable patch — forty-third of 100

Fresh Ubuntu 24.04 AMD64 guests with Docker 29.1.3 and the containerd image
store exercised the published `v1.7.0` to `v1.7.1` patch with official helper
0.11.0. Five fresh target roles, signed HTTPS, authenticated private WSS, and
all nine populated synthetic invariants passed. A real post-archive visitor
erasure was followed by a hash-checked private handoff and ordinary restore
on a distinct fresh guest. The nine post-erasure invariants, source TLS and
proxy identity, five roles, support flow, and private WSS passed; a cold boot
changed the restore boot ID and retained the serving checks.

The [schema-2 AMD64/containerd case](evidence/managed-update/2026-12-06-m01-stable-patch-amd64-containerd-schema2.json)
has zero local M01 issues and binds the actual containerd image descriptors
and platform manifests. [PR #1306](https://github.com/adamgreenwell/wayfindr/pull/1306)
merged at `19447b976286c63a2dfbff79f96ce9793c621546`, and
[all five separate main CI checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47615632738)
passed. Accepted bounded coverage is **43/100**; managed updates remain
unqualified for production while the wider matrix and independent non-author
acceptance remain open.

## December 6 AMD64/classic M01 published stable patch — forty-second of 100

Fresh Ubuntu 24.04 AMD64 guests with Docker 29.1.3 and classic `overlay2`
exercised the published `v1.7.0` to `v1.7.1` patch and official helper 0.11.0.
The source retained five healthy application roles, verified all nine synthetic
invariants before and after the managed update, and recorded signed HTTPS and
authenticated private WebSocket delivery. After a real post-archive visitor
erasure, a distinct fresh guest ordinarily restored the private handoff,
matched all nine post-erasure invariants, and passed the same service, TLS,
and WebSocket checks after a cold boot.

The [schema-2 AMD64/classic M01 case](evidence/managed-update/2026-12-06-m01-stable-patch-amd64-classic-schema2.json)
has zero local case issues. [PR #1304](https://github.com/adamgreenwell/wayfindr/pull/1304)
merged at `f827a7ab898b22b6396c8e93553ffff557b3588d`, and
[all five main CI checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47609848417)
passed. This brings accepted bounded coverage to **42/100**. The remaining
platform/store cells and independent non-author acceptance stay open;
managed updates remain unqualified for production.

## December 5 ARM64/classic M04 unsupported ownership — forty-first of 100

Fresh Ubuntu 24.04 ARM64 guests with Docker 29.1.3 and classic `overlay2`
exercised manual Compose, a clean public source build, and Portainer CE
2.39.0. Each owner refused managed execution through both CLI and
authenticated operator Plans without changing the populated synthetic
fixture. The host-PHP owner has no Docker image store; its separately
recorded ARM64/containerd M04 source and restore proof is reused here, with
no second host-PHP run claimed.

Each classic-store Docker owner produced a local/remote-matched ordinary
backup, erased one synthetic visitor, and restored on a distinct fresh VM.
All nine post-erasure invariants, original TLS/proxy identity, seven runtime
services, separate attachment and backup S3, signed HTTPS, and authenticated
private WebSocket delivery passed after a cold boot. The fresh Portainer
restore's empty database password was aligned with its sealed source
configuration before Portainer finished reconciling the stack and the
published archive restore succeeded. The source build's `1.7.1-dev` version
does not establish release identity; its clean public checkout and baked
commit were checked separately.

The [schema-2 ARM64/classic M04 report](evidence/managed-update/2026-12-05-m04-ownership-arm64-classic-schema2.json)
has zero local M04 issues. [PR #1288](https://github.com/adamgreenwell/wayfindr/pull/1288)
merged at `f68cbfa945362c4075b0fa780615be33df9fb169`, and its
[five main CI checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47561681033)
passed. This brings the accepted bounded matrix to **41/100**. The two
native AMD64 M04 lanes, other missing cases, and independent non-author
acceptance remain open. Managed updates remain unqualified for production.

## December 5 ARM64 M04 unsupported ownership — fortieth of 100

Four separate fresh ARM64 guests exercised manual Docker Compose,
source-build Compose, Portainer-managed Docker Standalone, and host PHP-FPM
from public `v1.7.1` sources. The three Docker guests used the containerd
image store; the host-PHP guest used PHP 8.4, PostgreSQL, Redis, and Caddy
with Docker absent. All served signed HTTPS,
reported their actual owner, refused managed eligibility and execution for a
read-only `v1.7.2` plan, kept the helper unenrolled, and gave matching manual
guidance. Portainer CE 2.39.0 created the exact published-image stack, which
was read back through its API. Authenticated synthetic operator Plans on all
four refused with HTTP `503 installation_ineligible` before helper dispatch.
Container/volume/configuration snapshots on the Docker guests and
config-hash/service-PID/migration-count snapshots on host PHP matched before
and after each planner and operator call. Updater paths remained absent. The
source build's baked public commit was verified in the running image; it
served `/up` after a cold restart.
The Portainer owner was then populated with two people, two conversations,
two tickets, local and remote attachments, and current and previous key
material. All nine source invariants passed before and after both refusal
surfaces. A normal `wayfindr:backup` produced a 25,210-byte archive; its
local and remote bytes shared SHA-256
`56ad172055e574a8699cd0284b58605863416b6792e38a5dddd11cfa3968cdbb`.
After synthetic erasure, a distinct fresh VM validated all 19 private
handoff files, ran the ordinary restore, reapplied the erasure, and matched
all nine post-erasure source invariants, including the original TLS leaf and
proxy configuration. A cold boot changed the restore VM boot ID. Portainer
still reported the owned stack; seven application services, both S3 services,
signed HTTPS `/up`, and authenticated private WebSocket delivery passed.
The fresh lab required its empty database role password aligned with the
source configuration, writable erasure-ledger directory, and application CA
trust for the private WebSocket probe. These corrections preceded the final
restore checks. The credential-bearing handoff stays private; the separate
allowlisted receipt archive has SHA-256
`7d271cb3c95e6caae12017e72c708f457e6362f1cfe9d58f611ce1f3a9559361`.

The external-Docker owner was then populated with the same bounded synthetic
fixture. Both refusal surfaces again left host snapshots and all nine
invariants unchanged. Its ordinary backup produced a 25,213-byte local and
remote byte match (SHA-256
`f1c2cb74dc488cf8326ca9c4b32a121cb620e5d13a8e99d705ee6483ab1f2f8d`).
After erasure, a distinct fresh VM validated all 20 handoff files and restored
the ordinary archive without force. Erasure replay, all nine source-matched
invariants, original TLS leaf and proxy, and signed HTTPS passed. A cold boot
changed the restore boot ID while seven application services, both S3 services,
and authenticated private WebSocket delivery remained healthy. The separate
credential-free receipt archive has SHA-256
`c4ef82e3c54396e3dbde5ab8c2f1d858f49694ad4f768e474e621b145a65ed43`.
The source handoff with keys, archive, and S3 data remains private. The restored
lab needed a writable erasure-ledger directory and application CA trust for
the private WebSocket probe before final verification.

The source-build owner used the same synthetic fixture and again refused both
managed Plan surfaces without changing its nine invariants. Its 25,222-byte
ordinary archive matched local and remote SHA-256
`0361dbdbf72bf32ced397fbf267697204e7ba3bafb5cf596d15c1b198b364575`.
After erasure, a distinct fresh VM checked 20 handoff files, rebuilt the exact
public source commit, and completed the ordinary restore. All nine
post-erasure invariants and the original TLS leaf and proxy matched. Seven app
services, both S3 services, signed HTTPS, and authenticated private WebSocket
delivery survived a cold boot. The restore command warned that `1.7.1-dev`
on both sides cannot establish a release identity; the checkout and baked
commit were checked separately. The lab checkout initially had private-umask
read permissions that blocked the non-root entrypoint; normal public-code
read permissions were restored before the successful rebuild. Its private
handoff remains sealed; the allowlisted receipt archive has SHA-256
`9babd03903b796be9d3552d2b6452f0de3bb69aef271096107a07631d1107596`.

The host-PHP owner also passed the populated fixture, refusal snapshots, and
nine invariants. Its 25,214-byte ordinary backup matched local and remote
SHA-256 `a6108a7ec8e63106486981667712b396d77086b142432c660a78aeeab154cd56`.
A distinct fresh VM with Docker absent validated 19 handoff files, installed
the public source on PHP 8.4, restored the archive, and replayed erasure. All
nine source-matched invariants, including host Caddy and TLS, passed. Caddy,
PHP-FPM, PostgreSQL, Redis, both S3 services, and signed HTTPS survived a
cold boot; the restored host still refused managed execution. The host-PHP
proxy invariant checks its actual Caddyfile, PHP-FPM socket, public root, and
configured origin. The allowlisted receipt archive has SHA-256
`34edb07560f465b41b782a2c3d717316b2028d2dba02e6430814b04aa6483221`.

The [bounded observation](evidence/managed-update/2026-12-05-m04-ownership-arm64-observation.json)
retains those hashes. The [schema-2 M04 report](evidence/managed-update/2026-12-05-m04-ownership-arm64-containerd-schema2.json)
binds all four owner refusals to separate source/restore VM identities, the
ordinary backup and restore, four-stage run-keyed nine-invariant checks, and
the exact public source/target chain verified in the earlier M02 report. The
owner-specific fields also retain Portainer stack readback, the public source
build's baked commit, and the host-PHP runtime after cold boot. Its
M04 case has zero local validator issues. The target was not pulled or applied
by an unsupported owner. The source-build restore's `1.7.1-dev` warning is
recorded as release identity unverified. [PR #1286](https://github.com/adamgreenwell/wayfindr/pull/1286)
and its [main CI run](https://github.com/adamgreenwell/wayfindr/actions/runs/47553692586)
accept this ARM64/containerd case, bringing the matrix to **40/100**. The
other three platform/store lanes and independent non-author acceptance remain
open. The full validator exits 2 for the missing matrix, not for this local
M04 case.

The report's `manual_owner_refusal_ordinary_restore_v1` profile uses each
owner's documented installation route, then runs
`php artisan wayfindr:update-plan --ref=v1.7.2 --json` in that application's
normal CLI context and submits one authenticated Plan through the operator
console. Record the owner, refusal, helper absence, and host snapshots on both
sides of each read-only call. Populate synthetic data and separate attachment
and backup S3, then run ordinary `php artisan wayfindr:backup` and verify local
and remote archive bytes. After a real post-archive erasure, transfer the
integrity-checked private handoff to a different fresh VM and run
`php artisan wayfindr:restore <archive>` without `--force`. Compare all nine
run-keyed digests with the post-erasure source, then cold boot the restore VM
and repeat runtime, signed-origin, and owner checks. The archive, effective
keys, S3 credentials, and raw receipts stay outside this repository.

## December 5 ARM64/containerd M02 skipped patch — thirty-ninth of 100

A fresh published `v1.7.0` source on Docker's containerd image store used
populated synthetic data, separate attachment and backup S3, and nine verified
invariants. Its official helper 0.11.0 was enrolled and normally upgraded
while idle to the published 0.11.1 bundle. The source, skipped `v1.7.1`
intermediate, and direct `v1.7.2` target each had a fresh pinned ARM64 image
pull and verified published source files. One authenticated, reviewed direct
Plan was followed by one Start. The operation reached `succeeded /
serving_verified` revision 23 with its complete migration receipt, five fresh
target roles, signed origin, private WSS, support flow, user-session broadcast
authorization with guest refusal, and nine unchanged invariants.

After synthetic visitor erasure, a distinct fresh VM validated all 15 private
handoff file hashes and ordinarily restored the `v1.7.0` source archive
without force. It rehydrated remote attachment bytes, replayed erasure, and
passed nine source-matched invariants, original TLS, five pinned source roles,
support, and private WSS before and after a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m02-skipped-span-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m02-skipped-span-arm64-containerd-detail.json)
have zero local `skipped_span` validator issues. [PR #1281](https://github.com/adamgreenwell/wayfindr/pull/1281)
and its [five-check main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47532280624)
bring the accepted matrix to **39/100**. The M02 `major_actions` and
`below_floor` cases still lack qualifying published managed-image spans.
Visual browser acceptance and independent non-author human acceptance remain
open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M14 authorization and protocol boundary — thirty-seventh and thirty-eighth of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, separate attachment and backup S3, five pinned source roles,
signed HTTPS, private WSS, support, and nine synthetic-data invariants. One
reviewed Plan was `blocked / plan_reported` at revision 4 before Start.
Operator HTTP probes refused missing and naturally expired reauthentication,
wrong password, missing CSRF, non-operator role, required MFA enrollment,
stale plan, cross-operation request-id reuse, and forbidden Plan and Start
fields. Native socket probes refused protocol and installation mismatches,
expired, malformed and replayed nonces, wrong credential or MAC, wrong peer
UID, a root-only action from the client UID, and forbidden command, path and
image fields. The operation stayed unchanged through the refusals.

One authenticated Start for the reviewed published `v1.7.2` target finished
at `succeeded / serving_verified` revision 23. Five target roles, signed
origin, private WSS, support, nine unchanged invariants, user-session
broadcast authorization, and guest refusal passed. After synthetic visitor
erasure, a distinct fresh VM validated the private handoff and ordinarily
restored the source archive without force. Remote attachment bytes, erasure
replay, nine source-matched invariants, original TLS, five source roles,
support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m14-authorization-protocol-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m14-authorization-protocol-arm64-containerd-detail.json)
have zero local `authorization` and `protocol_boundary` validator issues.
[PR #1280](https://github.com/adamgreenwell/wayfindr/pull/1280) and its
[five-check main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47529361209)
bring the accepted matrix to **38/100**. Visual browser
acceptance and independent non-author
human acceptance remain open. Managed updates remain **unqualified for
production**.

## December 5 ARM64/containerd M13 broken realtime — thirty-seventh of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. Before one authenticated Start targeting the
exact published `v1.7.2` image, a narrow Caddy fault returned TLS-verified
HTTP `503` only on `/app/*`. Normal `/up` stayed `200`, but the private-channel
nonce probe refused with `managed_apply_realtime_unverified`. The helper
reached `recovery_required / apply_release_intent` at revision 18 with
`runtime_verification_failed`, even though all five target roles were running.
Both holds, the archive, and migration receipt remained. The held normal
origin returned TLS-verified `503`.

Restoring the exact original Caddy configuration and explicitly recovering
the same operation reached `succeeded / serving_verified` at revision 29.
Five pinned roles, signed origin, private WSS, support, nine unchanged
invariants, user-session broadcast authorization, and guest refusal passed.
After a synthetic visitor erasure, a distinct fresh VM validated the handoff
and ordinarily restored the source archive without force. Remote attachment
bytes, erasure replay, nine source-matched invariants, original TLS, five
source roles, support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m13-broken-realtime-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m13-broken-realtime-arm64-containerd-detail.json)
have zero local `broken_realtime` validator issues, raising the bounded matrix
to **37/100** after [PR #1279](https://github.com/adamgreenwell/wayfindr/pull/1279)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47525644635). Visual
browser acceptance and independent non-author human acceptance remain open.
Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M13 broken origin — proposed thirty-sixth of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated Start targeted the exact
published `v1.7.2` image. Only the signed target `/up` route returned cached
HTTP `200` without the challenge proof; the normal origin returned
TLS-verified HTTP `503`. Although all five target app roles were running, the
helper refused success at `recovery_required / apply_release_intent` with
`origin_verification_failed`. It retained both holds and the protected source
archive. Restoring the exact original Caddy configuration and invoking one
explicit `recover-apply` finished the same operation at `succeeded /
serving_verified`. The complete migration receipt, five pinned roles, signed
origin, private WSS, support flow, nine unchanged invariants, user-session
broadcast authorization, and guest refusal passed.

After a synthetic visitor erasure, a distinct fresh VM validated the handoff
and ordinarily restored the source archive without force. Remote attachment
bytes, erasure replay, nine source-matched invariants, original TLS, five
source roles, support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m13-broken-origin-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m13-broken-origin-arm64-containerd-detail.json)
have zero local `broken_origin` validator issues, raising the bounded matrix
to **36/100** after [PR #1278](https://github.com/adamgreenwell/wayfindr/pull/1278)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47524085352).
Visual browser acceptance and independent non-author human acceptance
remain open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M13 stale service — thirty-fifth of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated Start targeted the exact
published `v1.7.2` image. A narrow watcher stopped only the newly started
target queue during runtime verification. The other four target roles stayed
running, yet the helper refused success at `recovery_required /
apply_release_intent` with `runtime_verification_failed`, retaining both
holds and the source archive. The configured origin returned verified TLS
with HTTP `503`. The same target queue container was restarted, then one
explicit `recover-apply` finished the same operation at `succeeded /
serving_verified`. Its container ID and migration receipt were unchanged.
Five pinned roles, signed origin, private WSS, support, nine invariants,
user-session broadcast authorization, and guest refusal passed.

After a synthetic visitor erasure, a distinct fresh VM validated the handoff
and ordinarily restored the source archive without force. Remote attachment
bytes, erasure replay, nine source-matched invariants, original TLS, five
source roles, support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m13-stale-services-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m13-stale-services-arm64-containerd-detail.json)
have zero local `stale_services` validator issues, raising the bounded matrix
to **35/100** after [PR #1277](https://github.com/adamgreenwell/wayfindr/pull/1277)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47520585631).
Later bounded cases are recorded above; visual browser acceptance and
independent non-author human
acceptance remain open.
Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M12 interrupted migration — thirty-fourth of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated Start targeted the published
`v1.7.2` image. After protected archive custody, a PostgreSQL relation lock
held the actual named migration command at `migration_intent`. The helper
restarted while that container was running; its generation changed, and the
same operation remained `recovery_required` with both holds owned. Releasing
the lock let the original migration container exit zero without a restart.
The journal stayed held until explicit `recover-apply` completed the same
operation at `succeeded / serving_verified`. The complete migration receipt,
five pinned target roles, signed origin, private WSS, support, and nine data
invariants passed.

After a synthetic visitor erasure, a distinct fresh VM validated the handoff
and ordinarily restored the source archive without force. Remote attachment
bytes, erasure replay, nine source-matched invariants, original TLS, five
source roles, support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m12-interrupted-migration-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m12-interrupted-migration-arm64-containerd-detail.json)
have zero local `interrupted_migration` validator issues, raising the bounded
matrix to **34/100** after [PR #1276](https://github.com/adamgreenwell/wayfindr/pull/1276)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47518719218).
The published target had no pending
DDL, so this observed the real migration command boundary. The report's
held-operation fields are a documented projection of the captured checkpoint
and terminal identity. Browser session broadcast authorization and independent
non-author human acceptance remain open. Managed updates remain
**unqualified for production**.

## December 5 ARM64/containerd M11 VM reboot — thirty-third of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated Start targeted the exact
published `v1.7.2` image. After the migration command and its receipt were
verified, the actual guest rebooted at `target_restart_intent` with both
update holds owned. The boot ID and helper generation changed. Docker, Caddy,
both S3 services, and the helper started, while the app roles stayed stopped.
The same operation remained at `recovery_required`, retaining its archive and
unchanged migration receipt; it did not resume automatically. An explicit
`recover-apply` completed that operation at `succeeded / serving_verified`.
Five pinned target roles, signed origin, private WSS, support, and nine
source-matched invariants passed. The journal recorded one migration intent.

After a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the source archive without force. Remote
attachment rehydration, erasure replay, nine invariants, original TLS, five
source roles, private WSS, and support survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m11-vm-reboot-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m11-vm-reboot-arm64-containerd-detail.json)
have zero local `vm_reboot` validator issues, raising the bounded total to
**33/100**. Browser session broadcast authorization and independent
non-author human acceptance remain open. Managed updates remain
**unqualified for production**.

## December 5 ARM64/containerd M10 helper restart — thirty-second of 100

A fresh published `v1.7.1` source on Docker's containerd image store used
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. Three distinct reviewed operations restarted
the helper at preparation, after protected archive custody but before
migration, and during the named migration one-off. Each retained its operation
identity through a changed helper generation. Explicit reconciliation blocked
preparation without mutation; explicit recovery of the pre-migration branch
returned to the unchanged source. The migration branch retained its fences
and archive until explicit recovery verified the same operation on the exact
published `v1.7.2` target. Five pinned roles, signed origin, private WSS,
support, and all nine invariants passed.

After a synthetic visitor erasure, a distinct fresh VM ordinarily restored
the source archive without force. It rehydrated remote bytes and passed nine
source-matched invariants, original TLS, five source roles, private WSS, and
support before and after a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m10-helper-restart-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m10-helper-restart-arm64-containerd-detail.json)
have zero local `helper_restart` validator issues, raising the bounded total
to **32/100**. The target had zero pending DDL, so this covered durable intent
and the migration command boundary, not interrupted DDL. Browser session
broadcast authorization and independent non-author human acceptance remain
open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M08 long jobs — thirty-first of 100

On a separate fresh published `v1.7.1` source, a PostgreSQL writer held a
transaction past the drain deadline during one authenticated Start. The
helper retained its fence at `recovery_required / drained` without archive
or mutation. After that writer committed, explicit recovery failed safely
to the unchanged source. A new reviewed Start with a separate long writer
waited for its commit, then completed on the exact published `v1.7.2` target
with retained source archive, five pinned roles, signed origin, private WSS,
support, and nine unchanged fixture checks. After a synthetic visitor erasure,
a distinct fresh VM ordinarily restored the source archive without force;
remote bytes, erasure replay, nine source-matched checks, TLS, five source
roles, private WSS, and support survived a cold boot.

The [schema-2 report](evidence/managed-update/2026-12-05-m08-long-jobs-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m08-long-jobs-arm64-containerd-detail.json)
have zero local `long_jobs` validator issues, raising the bounded total to
**31/100**. The HTTP sampler saw `502` after app drain; it did not establish
a `503` response contract. Browser session broadcast authorization and
independent non-author human acceptance remain open. Managed updates remain
**unqualified for production**.

## December 5 ARM64/containerd M09 network loss — thirtieth of 100

On a separate fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image
store, a published `v1.7.0` source with helper 0.11.0 served a populated
synthetic installation. The authenticated operator client wrote one reviewed
`v1.7.1` Start request, then closed its connection before reading a response.
The first independent helper status read found that same operation, Plan, and
Start request in `downloading`. It reached `succeeded / serving_verified` with
one start, backup, and migration intent. A fresh operator login then reopened
the saved operation through console, status, events, and history GETs, without
replaying a mutation. Those reads showed the same terminal operation and
progress, while helper history contained only one operation. Five new pinned
target roles, signed origin, nine fixture checks, private WSS, support, and a
retained offsite source archive passed.

After a synthetic visitor erasure, a distinct fresh VM validated the 15-file
private handoff and ordinarily restored the source archive without force.
Remote attachment rehydration, erasure replay, nine source-matched invariants,
original TLS, five source image roles, private WSS, and support survived a cold
boot. The [schema-2 report](evidence/managed-update/2026-12-05-m09-browser-network-loss-arm64-containerd-schema2.json)
and [bounded reconnect detail](evidence/managed-update/2026-12-05-m09-browser-network-loss-arm64-containerd-reconnect.json)
have zero local `browser_network_loss` validator issues, raising the accepted
total to **30/100**. Browser session broadcast authorization, other matrix
cells, and independent human acceptance remain open. Managed updates remain
**unqualified for production**.

## December 5 ARM64/containerd M07 duplicate requests — twenty-ninth of 100

On a separate fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image
store, a published `v1.7.0` source served a populated synthetic installation
with helper 0.11.0. An authenticated operator replayed the same Plan request
and received the same operation. One Start followed by two requests with the
same Cancel identity ended at `cancelled / previous_serving_verified` before
mutation. The original five role IDs, nine fixture checks, private WSS, and
support survived. A new Plan request was also replayed with stable operation
and Plan identity. One Start succeeded on the exact published `v1.7.1` target;
a replay after terminal success returned that same operation. The helper
history contains exactly the cancelled and successful operations, with one
start, backup, migration intent, and migration verification event in the
successful journal. Five fresh target roles, retained offsite archive, signed
origin, nine fixture checks, private WSS, and support passed.

After a synthetic visitor erasure, a distinct fresh VM validated the 15-file
private handoff and ordinarily restored the source archive without force.
Erasure replay, nine source-matched invariants, original TLS, five source image
roles, support, and private WSS survived a cold boot. The
[schema-2 report](evidence/managed-update/2026-12-05-m07-duplicate-requests-arm64-containerd-schema2.json)
and [bounded replay detail](evidence/managed-update/2026-12-05-m07-duplicate-requests-arm64-containerd-replay.json)
have zero local `duplicate_requests` validator issues, raising the accepted
total to **29/100**. Other matrix cells and independent human acceptance
remain open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M07 conflicting operations — twenty-eighth of 100

On a fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image store, a
published `v1.7.0` source with helper 0.11.0 served a populated synthetic
installation. One reviewed `v1.7.1` Plan led to one accepted Start. A
differently identified Plan submitted during that operation returned
`409 helper_refused:operation_busy`; the original operation and Plan were
preserved. That operation reached `succeeded / serving_verified` on the
exact published target, with verified migrations, five fresh roles, signed
origin, nine fixture checks, private WSS, support, and a retained source
archive uploaded offsite. A later synthetic visitor erasure committed.

A distinct fresh VM validated the 15-file private handoff and ordinarily
restored the source archive without force. Seven restore checks, nine
post-erasure invariants, original TLS, five source roles, private WSS, and
support passed. A cold boot changed the boot ID and preserved those checks.
The [schema-2 report](evidence/managed-update/2026-12-05-m07-conflicting-operations-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m07-conflicting-operations-arm64-containerd-detail.json)
have zero local `conflicting_operations` validator issues, raising the
accepted total to **28/100**. Other matrix cells and independent human
acceptance remain open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M06 backup failure — twenty-seventh of 100

On a fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image store, the
published `v1.7.0` source, helper 0.11.0, separate attachment and backup S3
gateways, and populated synthetic installation passed an ordinary offsite
backup. After one reviewed `v1.7.1` Plan, only the backup gateway was stopped.
One Start reached `failed_safe / previous_serving_verified` with
`backup_failed` before migration or service replacement. The original five
source IDs, HTTPS/TLS, nine fixture checks, private WSS, and support remained
intact. An ordinary offsite backup passed again after the gateway restarted.

A new Plan and one Start succeeded on the exact published target, including
verified migrations, signed origin, five target roles, and a retained source
archive uploaded offsite. A later synthetic visitor erasure committed. A
different fresh VM validated the 15-file private handoff, ordinarily restored
the source archive without force, and passed seven restore checks, nine
post-erasure invariants, original TLS, five source roles, private WSS, and
support. A cold boot changed the boot ID and preserved those checks.

The [schema-2 report](evidence/managed-update/2026-12-05-m06-backup-failure-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m06-backup-failure-arm64-containerd-detail.json)
have zero local `backup_failure` validator issues, raising the accepted total
to **27/100**. Other matrix cells and independent human acceptance remain
open. Managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M06 disk failure — twenty-sixth of 100

On a fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image store, the
published `v1.7.0` source and helper 0.11.0 served a populated synthetic
installation. After one reviewed `v1.7.1` Plan, a dedicated **16 MiB tmpfs**
constrained only the helper's protective-custody directory. One Start reached
`failed_safe / previous_serving_verified` with `custody_failed` at the archive
reservation. Migration and target service replacement never began. The
original five source IDs, signed HTTPS origin, original TLS, nine fixture
checks, private WSS, and visitor-to-agent support remained usable. A transient
operator `502` during recovery did not prompt a Start replay.

After removing the quota, a separate Plan and one Start succeeded on the
exact published target. Its retained source archive, migrations, target roles,
and signed origin passed. A later synthetic visitor erasure committed. A
different fresh VM checked the 15-file private handoff, ordinarily restored
that archive without force, and verified the original source image, five
roles, TLS, seven restore checks, nine post-erasure invariants, private WSS,
and support. A cold boot changed the boot ID and preserved those checks.

The [schema-2 report](evidence/managed-update/2026-12-05-m06-disk-failure-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m06-disk-failure-arm64-containerd-detail.json)
have zero local `disk_failure` validator issues, raising the accepted total
to **26/100**. The source had no offsite backup service; a verified private
handoff supplied independent archive custody. Other matrix cells and
independent human acceptance remain open. Managed updates remain
**unqualified for production**.

## December 5 ARM64/containerd M05 metadata and pull failures — twenty-fourth and twenty-fifth of 100

On a fresh Ubuntu 24.04 ARM64 VM using Docker's containerd image store, the
published `v1.7.0` source and helper 0.11.0 served a populated synthetic
installation. Denying `api.github.com` **inside the web container**, where the
Plan executes, made one authenticated `v1.7.1` Plan stop at `blocked /
prepare_failed` before mutation. A host-only mapping was first tried as a
control; it did not affect the web container and produced an ordinary Plan.
That control was never started. After clearing the effective metadata fault,
a different reviewed Plan led to one Start with an uncached target and a
Docker-daemon-only refusing HTTPS proxy. A direct Docker pull confirmed the
denial. The operation ended `failed_safe / previous_serving_verified` at
artifact verification, before migration or protective archive capture. The
operator status route briefly returned `503`; the Start was not replayed.

The five original source container IDs, their selected ARM64 manifests,
signed origin, nine synthetic invariants, and support flow remained intact.
After clearing the proxy, a **new** ordinary Plan and one Start reached
`succeeded / serving_verified` on the exact published target. Migrations,
five target roles, signed origin, private WSS, support flow, and the retained
protective archive passed. A later synthetic visitor erasure committed.

A separate fresh VM verified the private handoff and ordinarily restored the
exact `v1.7.0` source archive without force. Seven restore checks, original
TLS, five source roles with the selected ARM64 manifest, private WSS, support
flow, and all nine post-erasure invariants passed before and after a cold boot
with a changed boot ID. The [schema-2 report](evidence/managed-update/2026-12-05-m05-metadata-and-pull-failure-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m05-metadata-and-pull-failure-arm64-containerd-detail.json)
have zero local `metadata_failure` or `pull_failure` validator issues. These
raise the accepted total to **25/100**. The source had no offsite backup
service; the retained archive was copied through the verified private handoff
to the independent restore VM. Other matrix cells and independent human
acceptance remain open; managed updates remain **unqualified for production**.

## December 5 ARM64/containerd M03 unverified identity — twenty-third of 100

A fresh Ubuntu 24.04 ARM64 VM with Docker's containerd image store installed
the exact published `v1.7.1` source, enrolled helper 0.11.1, and populated the
synthetic fixture. The selected ARM64 manifest and OCI index were checked for
all five source roles. Changing only the recorded release commit to the
published `v1.7.0` commit made the `v1.7.2` Plan report `identity_conflict`.
The helper blocked at `plan_reported` with `identity_unverified` before
mutation; authenticated Review and Start both returned `409 plan_not_ready`.
The original roles, signed HTTPS origin, private WSS, support flow, and nine
synthetic invariants remained usable.

An ordinary manual backup made **after** the refusal passed archive and
offsite byte checks. A later visitor erasure committed. A separate fresh VM
verified the 16-file private handoff and ordinarily restored that exact source
archive without force. Seven restore checks, original TLS, five source roles
with the selected ARM64 manifest, private WSS, support flow, and all nine
post-erasure invariants passed before and after a cold boot with a changed
boot ID. The published `v1.7.2` target index was also pulled and inspected
without replacing the source.

The [schema-2 report](evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-containerd-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-containerd-detail.json)
have zero local `legacy_identity` validator issues, raising the accepted total
to **23/100**. This proves an **unverified recorded source identity**, not a
genuinely old unsupported running image. The full matrix and independent
human acceptance remain open; managed updates remain **unqualified for
production**. Private receipts, credentials, and VM disks stay outside this
repository.

## December 5 ARM64/classic M03 unverified identity — twenty-second of 100

A fresh Ubuntu 24.04 ARM64/classic VM installed the exact published `v1.7.1`
image, enrolled helper 0.11.1, and populated the synthetic fixture. The
controlled fault changed only the recorded release commit to the published
`v1.7.0` commit; the running `v1.7.1` image, version, and five source roles
stayed intact. A published `v1.7.2` Plan reported `identity_conflict` with
`source_state_identity_mismatch` and `release_identity_conflict`. Its helper
operation blocked at `plan_reported` with `identity_unverified` before mutation.
Authenticated Review and Start each returned `409 plan_not_ready`; no managed
protection or target service replacement began. The operator must reconcile
the recorded deployment identity with the running image before using this
installer-managed installation's terminal update path. The manual path also
reported that its prerequisites were not clear.

The original source roles, signed HTTPS origin, private WSS, support flow, and
nine synthetic invariants remained usable. An **ordinary manual backup after
the refusal** was validated and read back from offsite storage. A later
synthetic visitor erasure committed. A separate fresh VM checked the 16-file
private handoff and ordinarily restored the exact source archive without
force. Seven restore checks, the original TLS leaf, five source roles,
private WSS, support flow, and all nine post-erasure invariants passed. They
passed again after a cold boot with a changed boot ID. The exact published
`v1.7.2` ARM64 image was also freshly pulled and checked without disturbing
the source.

The [schema-2 report](evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-classic-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m03-legacy-identity-arm64-classic-detail.json)
have zero local `legacy_identity` validator issues. This covers an **unverified
recorded source identity**, not a genuinely old unsupported running image.
It raises the accepted total to **22/100**. The full matrix, other
platform/store combinations, and independent human acceptance remain open;
managed updates remain **unqualified for production**. Private receipts,
credentials, and VM disks stay outside this repository.

## December 5 ARM64/classic M13 stale services — twenty-first of 100

A fresh Ubuntu 24.04 ARM64/classic VM installed the exact published `v1.7.1`
source, upgraded its enrolled helper from 0.11.0 to 0.11.1, populated the
synthetic fixture, and reviewed one published `v1.7.2` Plan. A disposable
fault watcher stopped **only the newly started target queue container** during
runtime verification. One authorized Start protected the data and verified
migrations, then held at `recovery_required / apply_release_intent` with
`runtime_verification_failed`. The target queue was exited while the other
four target roles ran; the normal `/up` returned `503`, the runtime receipt
was absent, and both update holds remained owned.

Restarting that same target queue and explicitly recovering the **same**
operation reached `succeeded / serving_verified` with both holds released.
All five original target container IDs ran with verified processes. The signed
origin, private WSS, real browser-session broadcast authorization, support
flow and nine data checks passed. A post-archive erasure committed.

A separate fresh VM verified the 15-file private handoff and ordinarily
restored the exact `v1.7.1` source archive without force. Seven restore checks,
five source roles, private WSS, the original TLS leaf, support flow and all
nine post-erasure invariants passed. Those checks passed again after a cold
boot with a changed boot ID. The [schema-2 report](evidence/managed-update/2026-12-05-m13-stale-services-arm64-classic-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m13-stale-services-arm64-classic-detail.json)
have zero local `stale_services` validator issues. This raises the accepted
total to **21/100**. The full matrix, other platform/store combinations and
independent human acceptance remain open; managed updates remain
**unqualified for production**. The three M13 fault cases now have one
ARM64/classic observation each.

## December 5 ARM64/classic M13 broken origin — twentieth of 100

A fresh Ubuntu 24.04 ARM64/classic VM installed the exact published `v1.7.1`
source and helper 0.11.1, populated the synthetic fixture, and reviewed one
`v1.7.2` Plan. A disposable proxy forwarded source signed `/up` proofs but
returned a cached `200` without challenge proof for the target image. One
authorized Start verified the protective archive and migration, then held at
`recovery_required / apply_release_intent` with `origin_verification_failed`.
All five target roles were running, while ordinary `/up` returned `503` and
the signed route returned the cached `200`. Both update holds remained owned.

Restoring the original Caddy route and explicitly recovering that same
operation reached `succeeded / serving_verified` with both holds released.
The signed target origin, private WSS, browser-session broadcast authorization,
support flow and nine data checks passed. A post-archive erasure committed.

A separate fresh VM verified the 15-file private handoff and ordinarily
restored the exact `v1.7.1` source archive without force. Seven restore checks,
five source roles, private WSS, the original TLS leaf, support flow, and all
nine post-erasure invariants passed. They passed again after a cold boot with
a changed boot ID. The [schema-2 report](evidence/managed-update/2026-12-05-m13-broken-origin-arm64-classic-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-05-m13-broken-origin-arm64-classic-detail.json)
have zero local `broken_origin` validator issues. This raises the accepted
total to **20/100**. The full matrix, other platform/store combinations and
independent human acceptance remain open; managed updates remain
**unqualified for production**. The M13 `stale_services` case remains open.

## December 4 ARM64/classic M02 skipped patch — nineteenth of 100

A fresh Ubuntu 24.04 ARM64/classic source installed the exact published
`v1.7.0` image and enrolled helper 0.11.1. It reviewed a direct `v1.7.2`
Plan, with published `v1.7.1` identified as the skipped intermediate artifact.
One authorized Start reached `succeeded / serving_verified`; the target's five
replacement roles, migration and runtime receipts, signed origin, private WSS,
support flow and nine synthetic invariants passed. A protective archive had
verified offsite custody, and a post-archive visitor erasure committed.

A separate fresh VM verified all 15 handoff file hashes and ordinarily
restored the exact `v1.7.0` source without force. Seven fixture checks, nine
post-erasure invariants, the original TLS leaf, five source image roles, private
WSS and support passed. After a cold boot changed the boot ID, the data,
erasure, WSS and support checks passed again. The
[sanitized schema-2 report](evidence/managed-update/2026-12-04-m02-skipped-span-arm64-classic-schema2.json)
and [bounded detail](evidence/managed-update/2026-12-04-m02-skipped-span-arm64-classic-detail.json)
have zero local `skipped_span` validator issues. This raises the accepted total
to **19/100**. The full validator still exits `2` for the remaining cells,
platform/store combinations and the update-reboot gate; managed updates remain
**unqualified for production**. The M02 `major_actions` and `below_floor`
cases lack a qualifying published managed-image artifact and remain open.

## December 4 ARM64/classic M13 broken realtime — eighteenth of 100

A fresh Ubuntu 24.04 ARM64/classic VM installed the exact published `v1.7.1`
image and upgraded the enrolled helper from published 0.11.0 to 0.11.1. Its
populated fixture and configured browser WSS path passed before a reviewed
`v1.7.2` Plan. A disposable Caddy fault then returned `503` only on `/app/*`:
the signed HTTPS `/up` route still returned `200`, while the actual private
channel nonce probe failed with `managed_apply_realtime_unverified`.

One authorized Start reached `recovery_required / apply_release_intent` at
revision 18 with `runtime_verification_failed`, after archive custody and
migration. The app and protection holds remained owned, the runtime receipt
was absent, and the held `/up` route returned `503`. Restoring the original
proxy configuration and explicitly recovering the **same** operation reached
`succeeded / serving_verified` at revision 29. The updated source passed nine
data checks, private WSS delivery, a visitor and agent support flow, and real
user-session `/broadcasting/auth` on a private agent channel; an unauthenticated
request was refused.

After the protective archive, a synthetic erasure committed. A separate fresh,
unenrolled VM checked all 15 handoff file hashes, performed an ordinary unforced
`v1.7.1` source restore, and replayed that erasure. Its nine invariants, original
TLS leaf, five source image roles, private WSS and support flow passed before and
after a cold boot with a changed boot ID.

The [sanitized schema-2 report](evidence/managed-update/2026-12-04-m13-broken-realtime-arm64-classic-schema2.json)
and [bounded run detail](evidence/managed-update/2026-12-04-m13-broken-realtime-arm64-classic-detail.json)
have zero local `broken_realtime` validator issues. The full validator still
exits `2` for the remaining matrix cells, platform/store combinations and the
update-reboot gate. This raises the accepted total to **18/100**. The M13
`stale_services` case remains open; managed updates remain
**unqualified for production**.

## December 4 ARM64/classic M14 authorization and protocol — sixteenth and seventeenth of 100

A new, isolated Ubuntu 24.04 ARM64/classic source installed the exact
published `v1.7.1` image, enrolled the published 0.11.0 host helper, then
replaced it with the verified published 0.11.1 bundle. A populated synthetic
fixture included current and previous keys, local and external attachments,
two people, conversations and tickets. The source support flow passed before
Plan.

The operator probe exercised unauthenticated access, recent and naturally
expired reauthentication, wrong password, missing CSRF, forbidden Plan and
Start fields, stale Plan, revoked role, required MFA and a cross-operation
request ID. It retained hashes and redaction checks for the HTTP refusal
bodies and the required-MFA redirect path. A separate native-socket probe
refused protocol and installation mismatches, expired, malformed and replayed
nonces, wrong credential and MAC, wrong peer UID, a client-UID root action,
and forbidden command, path and image fields. Both probes observed the same
immutable `blocked / plan_reported` operation at revision 4, without mutation.
They are two distinct M14 scenario observations, not two update Starts.

**Before Start**, the same source VM passed its support flow again, a private
WSS nonce, five pinned source roles, verified HTTPS origin, and nine run-keyed
checks while the operation remained blocked. One subsequently authorized
Start reached `succeeded / serving_verified` at revision 23 on published
`v1.7.2`; five target roles, signed origin, private WSS, support flow and the
nine checks passed. The protective archive was hashed and retained before a
synthetic erasure committed its ledger.

A different fresh, unenrolled VM verified the independent handoff's 15 file
hashes, the three archive members and two effective key fingerprints. Its
ordinary unforced source restore replayed the erasure and matched all nine
post-erasure invariants. Original TLS, five source roles, private WSS and the
support flow passed, then passed again after a cold boot with both S3
gateways started automatically.

The [sanitized schema-2 M14 report](evidence/managed-update/2026-12-04-m14-authorization-protocol-arm64-classic-schema2.json)
and [bounded refusal detail](evidence/managed-update/2026-12-04-m14-authorization-protocol-arm64-classic-detail.json)
retain separate observations for both identifiers. The report has **zero local
issues** for `authorization` and `protocol_boundary`. The
full validator exits `2` for the other missing scenarios, platform/store
combinations, and update-reboot gate. This raises the accepted total to
**17/100**. Managed updates remain **unqualified for production**.

## December 4 ARM64/classic M14 repeat — bounded, not counted

A fresh published `v1.7.1` source and 0.11.0 helper, upgraded to the
published 0.11.1 bundle, repeated the M14 operator and native-socket probes.
This time the probe retained the complete immutable `blocked / plan_reported`
operation at revision 4 before Start. It also audited the public response
bodies for secrets and stack traces, and captured the MFA redirect destination
(`/dashboard/profile`). The native protocol refusals left that operation
unchanged. One authorized Start of the same operation then reached
`succeeded / serving_verified` on the published `v1.7.2` image.

The updated source passed its five pinned role, signed-origin, private-WSS,
support-flow, and nine synthetic checks. Erasure committed. A separate fresh
VM verified the protective archive and independent handoff, performed an
ordinary unforced source restore with the latest erasure ledger, and passed
the original TLS, five source roles, private WSS, support flow, and nine
run-keyed invariants. Those checks passed again after a cold boot with both
S3 gateways started by systemd.

The [bounded repeat observation](evidence/managed-update/2026-12-04-m14-authorization-protocol-arm64-classic-repeat-observation.json)
does **not** add either M14 case. We omitted a complete support-flow probe on
the source VM after refusals and before Start. The later updated-source and
independent restored-source support flows cannot establish that exact
refusal-time serving posture. A repeat must retain that probe before the
authorized Start. At that checkpoint the accepted total was **15/100**;
managed updates remained **unqualified for production**.

## December 4 ARM64/classic M14 authorization and protocol observation — not counted

A fresh published `v1.7.1` source with the public 0.11.1 helper exercised
operator authorization through the configured HTTPS origin before a reviewed
`v1.7.2` Plan and Start. Guest access, stale reauthentication, wrong password,
missing CSRF, forbidden request fields, a stale Plan, a reused Plan request ID
with a different target, an expired reauthentication window and a revoked role
were refused. Enabling required MFA redirected both status and Plan requests;
the probe retained the raw `302` status but not the destination. The native
socket refused version and installation mismatches, expired/replayed/malformed
nonces, invalid credentials/MAC, an untrusted peer UID, a client-UID request for
a root-only action, and forbidden command/path/image fields. The helper journal
preserved one `blocked` event at revision 4 before Start, and protocol probes
did not change the operation.

One subsequently authorized Start reached `succeeded / serving_verified` with
five pinned target roles, signed HTTPS origin, private WSS, support flow and
nine synthetic checks. A later erasure was verified. A different fresh VM
validated and ordinarily restored the exact source archive with its effective
keys and latest erasure ledger. Nine run-keyed invariants, original TLS, source
roles, private WSS and support passed. A cold boot initially exposed that the
disposable S3 gateway units had not been enabled. After enabling them, a second
cold boot automatically started both gateways and all restored checks passed.

The [bounded native observation](evidence/managed-update/2026-12-04-m14-authorization-protocol-arm64-classic-observation.json)
is **not an accepted M14 matrix case**. The probe did not retain a complete
immutable blocked operation snapshot before Start, a public response-body
redaction audit or the MFA redirect destination. Those gaps need a repeat
with explicit receipts for each of M14's two identifiers. At that checkpoint
the accepted total was **15/100**, and managed updates remained **unqualified
for production**.

## December 4 populated ARM64/classic helper restarts — fifteenth of 100

A fresh published `v1.7.1` source with helper 0.11.1 exercised three distinct
managed `v1.7.2` operations on the same disposable ARM64/classic guest. At
`prepare_started`, a helper restart changed its executor generation and left
the same operation in `reconciliation_required`. Explicit reconciliation
settled it as `blocked / interrupted_prepare` before mutation; the source's
nine checks remained intact.

For the pre-migration checkpoint, a PostgreSQL relation lock held the real
named assessment one-off after the protective archive was verified. The helper
restarted at `data_protected` with no mutation, retained both holds and archive
custody, and marked the same operation `recovery_required`. Releasing the lock
let assessment finish without resuming the held journal. Explicit
`recover-apply` settled it as `failed_safe / previous_serving_verified`;
source data and support passed.

For possible migration, a new operation reached durable `migration_intent`
with `mutation_started` while the real named migration one-off waited on a
PostgreSQL relation lock. Restarting the helper changed its generation and
left the same operation in `recovery_required` with holds, archive custody
and unverified migration. The one-off completed after the lock was released,
but the journal remained held until an explicit `recover-apply` finished it
at `succeeded / serving_verified`. The published target had zero pending
schema migrations, so this exercised the migration command and recovery
boundary rather than an interrupted DDL statement. Five pinned target roles,
signed HTTPS origin, private WSS, support and nine data checks passed; a later
erasure changed only the expected tombstone digest.

A distinct fresh, unenrolled VM verified the exact retained source archive
with the effective keys and restored `v1.7.1` without force. It replayed the
post-archive erasure, matched nine source checks, and verified original TLS,
surviving local and independent S3 binaries, five source-image roles, login,
private WSS and support. Data, storage, TLS, WSS and support passed again after
a cold boot. The two preparation setup attempts whose private controller lost
a receipt were reconciled and are not counted as case evidence; two
`systemctl kill` commands returned `1`, while generation and journal reads
independently proved the restarts.

The [schema-2 helper-restart report](evidence/managed-update/2026-12-04-m10-helper-restart-arm64-classic-schema2.json)
and [bounded run detail](evidence/managed-update/2026-12-04-m10-helper-restart-arm64-classic-detail.json)
record the run. The local `helper_restart` validator has no case issues,
making **15/100** accepted cases. Browser session broadcast authorization,
the remaining matrix cells and independent human acceptance remain open;
managed updates remain **unqualified for production**.

## December 4 populated ARM64/classic interrupted migration — fourteenth of 100

A fresh published `v1.7.1` source with helper 0.11.1 began one managed
`v1.7.2` operation. After the protective archive and assessment completed, a
disposable PostgreSQL relation lock held the real named migration one-off at
its database boundary. The helper had durably recorded `migration_intent` and
`mutation_started`; the migration container was running and waiting on the
lock. Restarting the systemd helper changed its generation and left the same
operation in `recovery_required`, with both app and protection holds owned,
the archive in custody and migration unverified. Releasing the lock let the
one-off exit successfully, but the journal stayed held. No automatic retry,
fallback or serving claim followed that ambiguous interruption.

The migration receipt showed the one-off completed with zero pending schema
migrations in this published target. After checking that receipt, custody and
the stopped one-offs, an explicit `recover-apply` finished the **same**
operation at `succeeded / serving_verified`. Five pinned target roles, the
signed origin, private WSS, support flow and nine data checks passed. A later
erasure changed only the expected tombstone digest. This case tests the real
migration command and recovery boundary, not an interrupted DDL statement.

A distinct fresh VM verified the exact retained source archive with the
effective keys, restored `v1.7.1` without force and replayed the erasure from
the latest ledger. The nine run-keyed checks matched across source, target,
post-erasure and restored stages. Original TLS, surviving local and remote
S3 binaries, five source-image roles, private WSS and the visitor-to-agent
support flow passed. The restored guest passed data, storage, TLS, WSS and
support checks again after a cold boot.

The [schema-2 interrupted-migration report](evidence/managed-update/2026-12-04-m12-interrupted-migration-arm64-classic-schema2.json)
and [bounded run detail](evidence/managed-update/2026-12-04-m12-interrupted-migration-arm64-classic-detail.json)
record this run. The local `interrupted_migration` validator has no case
issues, making **14/100** accepted cases. The other matrix cells and
independent human acceptance remain open; managed updates remain
**unqualified for production**.

## December 4 populated ARM64/classic same-guest reboot — thirteenth of 100

A fresh published `v1.7.1` source and helper 0.11.1 began one managed
`v1.7.2` operation. After the protective archive and migration were verified,
the guest's systemd controller requested an ordinary reboot at
`target_restart_intent` while the helper owned the app and protection holds.
The boot ID changed on the same persistent VM. On startup, the helper kept
the operation and immutable migration receipt in `recovery_required`; it did
not resume mutation automatically. Docker, Caddy and both S3 services started,
the archive remained byte intact, and the app write fence stayed in place.

After checking custody and the stopped one-off containers, an explicit
`recover-apply` completed that same operation at `succeeded /
serving_verified`. Five pinned target roles, the signed HTTPS origin, private
WSS, the support loop and all nine synthetic data checks passed. A later
erasure changed only the expected tombstone digest.

A distinct fresh VM verified the exact retained source archive with the
effective keys, restored `v1.7.1` without force and replayed that erasure
from the latest ledger. The nine run-keyed checks matched across source,
target, post-erasure and restored stages; the original TLS material, surviving
local and independent S3 binaries, five source-image roles, private WSS and
visitor-to-agent support flow passed. The restored guest also passed data,
storage, TLS, WSS and support checks after a cold boot.

The [schema-2 reboot report](evidence/managed-update/2026-12-04-m11-vm-reboot-arm64-classic-schema2.json)
and [bounded run detail](evidence/managed-update/2026-12-04-m11-vm-reboot-arm64-classic-detail.json)
record this run. The local `vm_reboot` validator has no case issues, making
**13/100** accepted cases. The other matrix cells and independent human
acceptance remain open; managed updates remain **unqualified for production**.

## December 4 populated ARM64/classic long writer — twelfth of 100

A fresh published `v1.7.1` source with helper 0.11.1 held a real external
PostgreSQL writer through the managed drain. In the timeout branch, a
185-second transaction stayed active beyond the protective-backup deadline.
The helper retained maintenance with `writer_unverified`, made no archive or
schema mutation, and required an explicit `recover-apply` after the writer
settled. It then reached `failed_safe / previous_serving_verified` with the
original five container IDs and nine fixture checks intact.

A second 70-second writer settled within the deadline. The helper captured
the protective archive after that writer committed, then completed migration,
five pinned `v1.7.2` roles, signed HTTPS origin and private WSS at
`succeeded / serving_verified`. The HTTP sample saw normal pre-drain responses
and `502` once the app roles stopped; it did not capture a `503` maintenance
response. No sampled login succeeded during drain. The source's nine run-keyed
checks matched before and after, and a visitor-to-agent support smoke passed.

The retained archive was transferred with private keys, the latest erasure
ledger and original TLS/proxy material to a different fresh, unenrolled VM.
An ordinary no-force `v1.7.1` restore replayed an erasure made after the
archive. The surviving local and independent S3 binaries, decryption, all nine
checks, exact TLS leaf, five source-image roles, login, support and private WSS
passed. Data, S3, HTTPS and WSS also passed after a cold boot. That restore
reboot does not count as the separate managed-update `vm_reboot` case.

The [schema-2 long-jobs report](evidence/managed-update/2026-12-04-m08-long-jobs-arm64-classic-schema2.json)
and [bounded run detail](evidence/managed-update/2026-12-04-m08-long-jobs-arm64-classic-detail.json)
record this run. The local `long_jobs` validator has no issues, making
**12/100** accepted cases. The full matrix and independent human acceptance
remain open; managed updates remain **unqualified for production**.

## December 4 populated ARM64/classic browser network loss — eleventh of 100

On a separate fresh `v1.7.0` ARM64/classic source, an authenticated operator
reviewed a `v1.7.1` Plan. The client saved one Start intent, sent the request,
then deliberately closed its connection before reading the response. It did
not replay Start. The helper independently showed the same operation, Plan
and Start identity while downloading, then completed the update at
`succeeded / serving_verified`. A new operator session used only console,
status, events and history reads to reopen the saved operation. Its journal
contains one accepted Start, one verified backup and one migration intent.
Five fresh target roles, nine fixture checks, signed origin and support passed.

After a synthetic erasure, a separate empty VM validated the exact source
archive, restored it without force and replayed erasure before maintenance
lifted. Nine source-matched invariants, original TLS, five source roles,
normal login, private WSS and support passed before and after a full cold
boot with automatic external S3 gateway startup. The reconnection probe did
not test browser session broadcast authorization or independent U9 human
acceptance.

The [schema-2 network-loss report](evidence/managed-update/2026-12-04-m09-browser-network-loss-arm64-classic-schema2.json)
and [sanitized reconnection detail](evidence/managed-update/2026-12-04-m09-browser-network-loss-arm64-classic-reconnect.json)
record this distinct run. The local `browser_network_loss` validator has no
issues, making **11/100** accepted cases. The full validator remains incomplete
for the other scenarios, native store combinations, separate updater-reboot
gate and explicit qualification limit. Managed updates remain **unqualified
for production**.

## December 4 populated ARM64/classic duplicate requests — tenth of 100

A separate fresh `v1.7.0` ARM64/classic source replayed an authenticated Plan
identity, then started and cancelled that operation. Replaying the Cancel
identity returned the same operation; the cancellation ended before mutation
at `cancelled / previous_serving_verified`. All five original container IDs,
nine fixture checks, original TLS and the support loop survived. A second
reviewed Plan was replayed on the same source, followed by one successful
`v1.7.1` Start. Replaying that Start identity after target serving returned
the same operation and Plan. Its journal shows one accepted Start, one verified
backup and one migration intent. Five new target roles, the nine checks and
the support loop passed.

After a synthetic erasure, a distinct empty VM validated the exact source
archive, performed one no-force restore and replayed the latest erasure before
maintenance lifted. Nine source-matched invariants, original TLS, source
roles, normal operator login, private WSS and support passed before and after
a full cold boot with automatic S3 gateway startup. The cancelled operation
provides idempotency context and is not a second matrix case.

The [schema-2 duplicate report](evidence/managed-update/2026-12-04-m07-duplicate-requests-arm64-classic-schema2.json)
and [sanitized request replay detail](evidence/managed-update/2026-12-04-m07-duplicate-requests-arm64-classic-replay.json)
record the distinct run. The local `duplicate_requests` validator has no
issues, making **10/100** accepted cases. The full validator remains incomplete
for the other scenarios, native store combinations, separate updater-reboot
gate and explicit qualification limit. Managed updates remain **unqualified
for production**.

## December 4 populated ARM64/classic conflicting operations — ninth of 100

A new published `v1.7.0` source with helper 0.11.0 captured its five role IDs
before a reviewed `v1.7.1` update. One authenticated Start was accepted; a
different authenticated Plan request during the active operation received
`409 / helper_refused:operation_busy` without replacing its operation or Plan
binding. The helper retained one protective archive and recorded one operation.
The original update completed `succeeded / serving_verified` with five fresh
target roles, verified migration and signed origin. All nine run-keyed fixture
checks and the live visitor-to-agent support loop passed.

After a synthetic erasure, a distinct clean VM validated the exact handoff
and performed one ordinary, no-force source restore. Erasure replay and the
seven restore checks passed before maintenance ended. The nine invariants,
original TLS, operator login, five source roles, private WSS and support loop
passed; a full cold boot with persistent external S3 gateways preserved them.
The first exploratory run lacked pre-update role IDs and is not counted.

The [sanitized schema-2 conflict report](evidence/managed-update/2026-12-04-m07-conflicting-operations-arm64-classic-schema2.json)
has no local `conflicting_operations` validator issues, making **9/100**
accepted cases. The full validator exits `2` for missing scenarios and native
store combinations, the separate updater-reboot case and explicit qualification
limit. Managed updates remain **unqualified for production**.

## December 4 populated ARM64/classic backup failure — eighth of 100

A fresh published `v1.7.0` source with helper 0.11.0 served two synthetic
people, local and separate S3 attachments, current and previous application
keys, and a signed HTTPS origin on Ubuntu 24.04 ARM64/classic overlay2. Both
the attachment and offsite backup gateways passed write/read/delete checks;
an ordinary offsite backup completed before the fault. After a reviewed
`v1.7.1` Plan, only the backup gateway was stopped. One authenticated Start
ended `failed_safe / previous_serving_verified` at `backup_failed`. No
protective archive gained verified custody, migration began or target
configuration committed. The same five source container IDs and image,
original TLS, all nine run-keyed data checks, a visitor-to-agent support loop
and private WSS passed during the failed-safe window. Once the gateway was
restored, another ordinary offsite backup completed.

A separate clean Plan and Start then completed the published patch and retained
a newly verified source protective archive with an offsite copy. After a
synthetic erasure, a different fresh, unenrolled VM validated the restricted
four-stage handoff, restored the exact `v1.7.0` archive without force, replayed
the erasure, read surviving local and S3 binaries, and matched all nine checks
and original TLS. Operator login, support loop, five source-version roles and
private WSS passed. A real guest reboot preserved the source roles, both S3
gateways, original TLS and the nine checks. The clean patch supplies archive
and restore context; it does not add another `stable_patch` case.

The [sanitized schema-2 backup report](evidence/managed-update/2026-12-04-m06-backup-failure-arm64-classic-schema2.json)
has no local `backup_failure` validator issues, making **8/100** accepted cases.
Its full validator still exits `2` for the other scenarios, image-store matrix,
separate updater-reboot gate and explicit qualification limit. Managed updates
remain **unqualified for production**. The earlier backup attempt described
below remains an unaccepted exploratory drill; its original evidence and CA
correction were not relabeled as this fresh case.

## December 4 populated ARM64/classic disk failure — seventh of 100

A fresh published `v1.7.0` source with helper 0.11.0, local and independent
S3 attachments, both application key states and a signed HTTPS origin ran on
Ubuntu 24.04 ARM64/classic overlay2. A dedicated **16 MiB tmpfs** constrained
only the helper's host custody directory; the guest root filesystem retained
its own headroom. One reviewed `v1.7.1` Plan and authenticated Start fenced and
drained writers, made an application archive, then refused host custody as
`custody_failed` because the separate filesystem could not satisfy the
archive-copy reservation. The operation finished `failed_safe /
previous_serving_verified` with no verified host archive, target migration,
configuration commit or target role replacement. The helper resumed the
original five roles and signed origin; nine run-keyed data checks, the exact
TLS leaf/root/proxy, private WSS and the visitor-to-agent support loop passed.
The disposable quota was removed only after source serving was verified.

A new normal Plan and Start then completed the published patch, retaining the
exact source protective archive. A later synthetic erasure was recorded. A
different fresh, unenrolled VM validated the restricted handoff, restored that
archive without force, replayed the erasure, read the surviving local/S3
binaries, matched all nine checks and the original TLS material, and passed
the operator login, support loop, five source-version roles and private WSS.
A real guest reboot preserved those checks, both S3 gateways and the exact
source TLS leaf. The clean patch supplies archive/restore context and does not
add another `stable_patch` case.

The [sanitized schema-2 disk report](evidence/managed-update/2026-12-04-m06-disk-failure-arm64-classic-schema2.json)
has no local `disk_failure` validator issue, making **7/100** accepted cases.
Its full validator still exits `2` for the other scenarios, image-store matrix,
separate updater-reboot gate and explicit qualification limit.

On the restored VM, a separate backup-dependency drill used a healthy
offsite-only S3 gateway while attachments stayed on another gateway. An
ordinary backup uploaded and read back before the gateway was stopped. The
reviewed Start failed protective upload with
`protective_backup_offsite_failed`, retaining an explicit pre-migration hold
and no verified protective archive. After the gateway returned, the first
supported recovery stayed held because this restore lab lacked the PHP CA
setting used on the source VM. The diagnostic proved only the realtime probe
failed; restoring the already staged CA setting inside the disposable web
container let a second explicit `recover-apply` finish `failed_safe /
previous_serving_verified`. Nine checks, original TLS, five source roles,
private WSS, support loop and ordinary offsite backup passed again. This
earlier exploratory backup attempt is **not** counted as an accepted
`backup_failure` case: no post-failure protective archive and distinct restore
of that source state were completed. The distinct fresh source and restore
above supply the counted case. The setup/recovery limit remains in the private
evidence.
Both guest disks and the restricted handoff remain preserved. Managed updates
remain **unqualified for production**.

## December 4 populated ARM64/classic metadata and pull failures — fifth and sixth of 100

A fresh Ubuntu 24.04 ARM64/classic overlay2 source VM ran published `v1.7.0`
with helper 0.11.0 and a populated synthetic installation. With only
`api.github.com` unavailable, one authenticated Plan operation ended
`blocked / prepare_failed` before mutation. The source image, five serving
roles, signed HTTPS origin, exact TLS/proxy state and nine data HMACs remained
intact. The metadata fault was removed and public metadata access recovered.

A separate reviewed Plan targeted published `v1.7.1`. With a Docker-daemon-only
refusing proxy, one authenticated Start ended `failed_safe /
previous_serving_verified` at `artifact_verification_failed`, before migration,
role replacement or archive capture. A direct Docker pull showed the refused
proxy connection while the helper could still reach public metadata. The five
source role IDs, nine HMACs, signed origin and source support loop passed; the
target image remained uncached. The proxy fault was removed.

A new normal Plan and Start then completed `succeeded / serving_verified` on
the same source. Its exact source protective archive was sealed with effective
keys, original host TLS state and the latest synthetic erasure ledger. A
different fresh, unenrolled VM validated that restricted handoff, restored the
`v1.7.0` archive without force, replayed the erasure, checked surviving local
and independent S3 bytes, and matched all nine HMACs and exact TLS leaf/root/
proxy across four stages. The original operator login, support loop, five
source-version roles and private WSS passed. A clean reboot preserved the
roles, S3 fixture, HTTPS, nine checks and exact leaf. The schema-2 report's
null pre-capture protection field for the pull failure represents no captured
archive; the private helper journal records its intermediate `resuming` state.

The [sanitized schema-2 report](evidence/managed-update/2026-12-04-m05-metadata-and-pull-failure-arm64-classic-schema2.json)
has no local validator issues for either `metadata_failure` or `pull_failure`.
These add two distinct cases, making **6/100**; the clean patch is recovery
context and does not duplicate the existing `stable_patch` case. The full
validator exits `2` with `image_store_matrix_unverified`,
`qualification_limited`, `reboot_unverified` and `scenario_missing`. The
restore reboot does not exercise the separate `vm_reboot` update case.
Browser-session authorization, offsite archive custody and the other fault
cases remain open. The private handoff and both VM disks remain preserved;
managed updates remain **unqualified for production**.

## December 4 populated ARM64/classic stable-minor case — fourth of 100

A fresh Ubuntu 24.04 ARM64/classic overlay2 source VM completed one published
`v1.6.0` → `v1.7.0` Start on a populated synthetic installation. Helper 0.11.0
reached `succeeded / serving_verified`, with the exact published OCI chain,
verified migrations, five fresh target app roles, retained protective archive,
signed HTTPS origin, nine fixture HMACs and the updated support loop. One later
synthetic erasure was retained.

A different fresh, unenrolled VM validated the restricted handoff and restored
the exact `v1.6.0` source archive once without force. It replayed the erasure,
verified surviving local/S3 attachments and both application key states,
matched all nine HMACs at four stages, and retained the exact original host TLS
leaf, root and Caddyfile before and after restored serving. The original
operator login, visitor-to-agent support loop, five source-version app roles
and private WSS passed. A clean reboot verified the roles, S3 fixture, HTTPS,
nine checks and the same original TLS leaf.

The [sanitized schema-2 report](evidence/managed-update/2026-12-04-m01-stable-minor-arm64-classic-schema2.json)
was checked against the preserved source, handoff and restore receipts. Its
`stable_minor` case has no local validator issues. This adds the fourth
accepted case, making **4/100**. The full report exits `2` with
`image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified` and `scenario_missing`. The ordinary restore reboot does
not satisfy the separate `vm_reboot` update scenario. Browser-session
broadcast authorization, offsite custody and failure recovery remain open.
The private handoff and both guest disks remain preserved; managed updates
remain **unqualified for production**.

## December 4 populated ARM64/classic stable-patch case — third of 100

A fresh Ubuntu 24.04 ARM64/classic overlay2 source VM completed one published
`v1.7.0` → `v1.7.1` Start on a populated synthetic installation. The helper
reached `succeeded / serving_verified`, with the exact target OCI chain, five
new app roles, retained protective archive, nine invariant checks and the
visitor-to-agent support loop. One later synthetic erasure was retained.

A different fresh, unenrolled VM received the bounded private handoff and
restored the exact `v1.7.0` source archive without force. It replayed the
erasure, verified both key states and surviving local/S3 attachments, matched
all nine fixture HMACs and the exact host TLS leaf/root/proxy at four stages,
and passed the original operator login, support loop, five source app roles
and configured HTTPS/private WSS. A subsequent clean boot verified the roles,
synthetic S3 fixture, nine checks and exact original TLS leaf. The fixture S3
unit needed boot enablement; the final reboot tested that configuration.

The [sanitized schema-2 report](evidence/managed-update/2026-12-04-m01-stable-patch-arm64-classic-schema2.json)
was checked against source, handoff and restore receipts. Its `stable_patch`
case has no local validator issues. This adds the third accepted case, making
**3/100**. The full report still exits `2` with
`image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified` and `scenario_missing`. The reboot of an ordinary restore
does not satisfy the separate `vm_reboot` update scenario. Browser-session
broadcast authorization, offsite custody and failure recovery remain open.
The private handoff and fresh guest disks remain preserved; managed updates
remain **unqualified for production**.

## December 4 earlier populated ARM64/classic patch source — incomplete case

A fresh Ubuntu 24.04 ARM64 guest with Docker 29.1.3/classic overlay2 and
published helper 0.11.0 completed one published `v1.7.0` → `v1.7.1` Start.
The [sanitized source receipt](evidence/managed-update/2026-12-04-m01-stable-patch-arm64-classic-source.json)
records `succeeded / serving_verified`, distinct source and target IDs for
all five application roles, the observed target image, a passed support loop,
and retained protective archive custody. Private source snapshots and the
archive are preserved separately.

That first source's ordinary archive restore and data checks passed on a
separate guest. Caddy renewed the near-expiry leaf on restore startup, so the
strict exact-source-leaf check failed. This first pair does not qualify a
second `stable_patch` case. The fresh complete case above is the accepted one.

## December 4 native AMD64 normal-patch smoke — no additional matrix cases

Two separate fresh GitHub-hosted Ubuntu 24.04 AMD64 guests completed the
published `v1.7.0` → `v1.7.1` normal patch under Docker 29.1.3 classic and
containerd stores. The [classic receipt](evidence/managed-update/2026-12-04-native-amd64-classic-patch-smoke.json)
and [containerd receipt](evidence/managed-update/2026-12-04-native-amd64-containerd-patch-smoke.json)
bind the public source/target commits and OCI identities to one Start,
`succeeded / serving_verified`, five freshly created target app roles, two
unchanged dependencies, protective archive custody, configured-origin TLS,
private WSS and authenticated operator readback. Both downloaded receipts
matched their run artifact SHA-256 sidecars; the evidence README records the
run links and exact hashes.

The smoke installed only a synthetic owner and migration baseline. It did not
test populated local/S3 attachments, rotated keys or erasure replay; it did
not export or restore the archive on an independent VM. Neither result is an
accepted U8 schema-2 case. At that checkpoint the matrix was **4/100**, and
the missing AMD64 populated-data and recovery cases remain open. The successful
containerd run used unauthenticated public metadata; the read-only rate-limit
fallback added by [PR #1242](https://github.com/adamgreenwell/wayfindr/pull/1242)
was not exercised in that run.

## December 3 native M01 stable-patch observation — second of 100 cases

A fresh Ubuntu 24.04 ARM64/containerd guest completed one ordinary published
`v1.7.0` → `v1.7.1` Start on a populated synthetic installation. Helper
`0.11.0` reached `succeeded / serving_verified` with five distinct target
service IDs and a retained protective archive. The exact published OCI index,
ARM64 manifest and config identities, signed HTTPS origin, private WSS probe
and authenticated support loop were observed. All nine run-keyed fixture
invariants survived the update.

A different fresh guest restored the exact `v1.7.0` source archive with the
source TLS custody and independent S3 service. The restore replayed the
post-archive synthetic erasure; all nine invariants matched the source
post-erasure snapshot. The original operator credential worked, all five
source-version app roles ran, and a private WSS nonce passed over the restored
origin. The [sanitized schema-2 case report](evidence/managed-update/2026-12-04-m01-stable-patch-arm64-containerd-schema2.json)
was checked against the private source, handoff and restore receipts. Its
`stable_patch` case has no local validator issues.

This adds one case, making **2/100 native cases**. The full report still exits
`2` with `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified` and `scenario_missing`. The restore guest was restarted
after its initial snapshot to retrieve the original synthetic operator
credential; that restart does not exercise the separate `vm_reboot` update
scenario. The protective archive remained local and excluded host Caddy
private state; the integrity-checked separate handoff carried that state.
Offsite custody, browser-session authorization and failure recovery remain
open. Managed updates remain **unqualified for production**.

## December 3 native M01 stable-minor observation — one of 100 cases

A fresh Ubuntu 24.04 ARM64/containerd guest completed one ordinary published
`v1.6.0` → `v1.7.0` Start on a populated synthetic installation. The helper
reached `succeeded / serving_verified` with five fresh target app roles, six
additive migrations and a retained protective archive. The source and target
OCI chains, configured-origin HTTPS/WSS, support loop, and nine run-keyed data,
key, TLS and proxy checks passed. A separate guest restored the exact source
archive without force, replayed one post-snapshot erasure and verified the
surviving local/S3 bytes, serving state and support loop. The actual
four-stage HMACs, helper status and image observations were independently
matched to the [sanitized receipt](evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd.json)
and [schema-2 case report](evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json).

The corrected schema-2 validator reports no local `stable_minor` case issues.
At that checkpoint this accounted for **1/100 native cases**. The full report still exits `2`:
other scenarios, the reboot gate and the remaining native combinations are
unverified. Managed updates remain **unqualified for production**. The
protective archive was local and excluded host Caddy private state; the
separate restore handoff carried integrity-checked Caddy material. Offsite
custody, browser-session authorization, interruption and failure recovery
remain open. No historical held operation was touched.

## October 14 native checkpoint — failed-safe preservation and ordinary restore

The [fresh AMD64 checkpoint](evidence/managed-update/2026-10-14-helper010-failedsafe-amd64.json)
records a normal public helper 0.9 → 0.10 exchange and one v1.4.3 → v1.4.4
Start that ended `failed_safe` / `previous_serving_verified` before application
mutation, migration or protective backup. The original services, configured
origin and source data were verified. Its exact historical refusal cause
remains unresolved.

A separate ordinary v1.4.3 backup, production erasure and restore drill passed
one normal `RestoreService(path, false)` call and two fresh verifiers. It does
not establish a successful managed upgrade or protective-archive recovery.
After the results and private archive were accepted, these two fresh VMs and
their temporary copies were deleted. Older VMs and held operations, including
the October 13 attempt below, remain preserved. Managed qualification remains
**0/100**. The helper 0.11 correction in [PR #1162](https://github.com/adamgreenwell/wayfindr/pull/1162)
is unpublished and has not undergone native qualification.

## Earlier October 13 native observation — v1.4.4/helper 0.10

The fresh AMD64/classic public v1.4.3 → v1.4.4 attempt used the separately
installed public helper 0.10. Before Start, paired native audits rechecked the
source fixture, normal host HTTPS trust and the original unstarted Plan after
the helper and SSH processes restarted within the same guest boot. One ordinary
HTTPS Start then returned HTTP 202. The local observer stopped on a filesystem
save error after 156 saved HTTP records; it did not establish a poll timeout or
save a terminal result. Start was not replayed.

Separate read-only native captures found revision 18, `recovery_required` /
`runtime_verification_failed`, with `mutation_started: true` and the hold owned.
All five target v1.4.4 roles were running with the expected image and operation
identity and zero recorded restarts. The private apply stage remains
`restart_intent`; the runtime receipt is null and configuration promotion has
not completed. The catch-path `apply_release_intent` checkpoint does not locate
the original refusal. Its historical subcause remains unknown.

An offline replay of the published helper's `check_target`,
`target_layout(processes=False)` and role-readiness checks passes for all five
roles using the saved Docker evidence. The readiness replay uses an explicit
projection of the saved process arguments. Uncaptured writer, dependency,
settlement, application-receipt, held-origin and realtime paths remain unknown;
no application verification command was rerun on the held guest.

A subsequent read-only diagnostic in the exact target web container attempted
one connection to its configured public HTTPS endpoint. TCP establishment timed
out with errno 110; zero TLS negotiations occurred. Paired raw-output audits
accepted that observation and the unchanged failed operation/hold. This proves
a current container-to-public-endpoint reachability blocker. It does not test
certificate trust or reconstruct the original helper refusal. Host HTTPS trust
alone does not establish that the container can reach and verify that endpoint.

A separate read-only network capture retained routes, firewall rules, listeners
and the owned Docker network. Its policy shows that HTTPS DNAT excludes the
same bridge, the published port has a local Docker proxy listener, and UFW's
incoming default is DROP with only the Mac's SSH allow. The inferred route
therefore reaches host INPUT without an allow for the container's new HTTPS
connection, consistent with the observed timeout. This is a current policy
inference, not a packet trace or proof of the helper's historical first refusal.
One bridge-netfilter sysctl query was unavailable; its nonzero result and nft's
stderr remain in the evidence. No firewall change or second connection was made.

The [dated failed-attempt receipt](evidence/managed-update/2026-10-13-v1.4.4-runtime-verification.json)
binds the pre-Start, native and private-export audits. A read-only export retained
the operation's stable private trees, before/after journal, installed helper
identities and bounded Docker evidence. Migration and protective archive hashes
match the journal. The public archive verifier accepted the source SQL, two
local attachment bodies and declared key fingerprints. This does not verify
post-migration target data, external objects, delivery, erasure or restore.

No post-Start trust change, recovery, helper replacement or hold release occurred.
The separate Restore VM remains writer-held without Source keys, archive or
ledger handoff. All older VMs and held operations remain untouched. **Zero of
100 scenarios are qualified.**

## Previous native observation — v1.4.3/helper 0.9

The fresh AMD64/classic public v1.4.2 → v1.4.3 attempt used the separately
upgraded public helper 0.9. One ordinary HTTPS Start was accepted; the bounded
observer then received maintenance responses and timed out without replaying
Start. Its last reachable API status was revision 8, `protecting` /
`target_verified`. Separate read-only native captures found revision 18,
`recovery_required` / `origin_verification_failed`, with schema mutation begun.
All five target v1.4.3 roles were running, but runtime verification and
configuration promotion had not completed. The web health check returns an
unhealthy result while the owned hold returns HTTP 503; that alone does not
diagnose the failure.

The guest's normal HTTPS trust rejected the private lab issuer with certificate
verification error 20. Repeating the read-only `/up` probe using the exact
independently captured lab CA, with hostname and chain verification enabled,
returned HTTP 503 and a valid operation/key/release-bound v1.4.3 proof. This
establishes a host trust prerequisite missed by the lab setup. It does not
reconstruct the suppressed historical exception stack or prove complete serving.

The [dated failed-attempt receipt](evidence/managed-update/2026-10-12-v1.4.3-origin-trust.json)
binds the independent partial API, native and TLS audits. The private apply and
protection directories, archive, migration receipt and journal were exported
read-only. Archive and migration hashes match the journal. An independent replay
of the public archive verifier accepted the source SQL, two local attachment
bodies and declared key fingerprints. External object bodies, archive restore
and post-migration data verification remain unaccepted.

No certificate installation, Start replay, recovery, helper replacement or hold
release occurred on that failed VM. Its Restore peer remains writer-held without
Source keys, archive or ledger handoff. All older VMs and held operations remain
untouched. Published [v1.4.4/helper 0.10](helper-0.10-candidate.md) checks the
serving source origin before fencing, and repeats that admission before explicit
recovery of a pre-protection refusal. Its [public readback receipt](evidence/managed-update/2026-10-12-v1.4.4-publication.json)
verifies the Release/assets, complete source archive and both architecture image
identities. Native helper replacement, complete application upgrade and ordinary
separate-VM restore remain separate gates. **Zero of 100 scenarios are qualified.**

## Previous native observation — v1.4.2/helper 0.8

The public v1.4.2/helper 0.8 release chain, source and image aliases passed
independent audits; the publication receipt's baked-file gate remains incomplete.
A [subsequent static OCI-layer readback](evidence/managed-update/2026-10-12-v1.4.2-registry-baked-identity.json)
verified the four baked identity files for both public architectures, including
all later layers that could affect those paths. This separate registry-content
proof leaves native image-probe and runtime qualification gates unchanged.
The separate administrator helper exchange passed its actual-output audits.
The fresh AMD64/classic public v1.4.1 → v1.4.2
attempt then failed with `recovery_required` / `runtime_verification_failed`.
Its private stage is `restart_intent`: target web and queue are running,
backup-queue is created, and source scheduler/reverb remain stopped. The
runtime receipt is null and configuration promotion has not completed.

The [dated failed-attempt receipt](evidence/managed-update/2026-10-12-v1.4.2-compose-command-escaping.json)
separates the bounded HTTPS observer timeout from native revision 17. Separate
saved-output audits prove one Start and no POST replay. An unchanged-public-code
replay isolates the backup worker's Compose JSON dollar escaping; the other
layout predicates pass. [Issue #1150](https://github.com/adamgreenwell/wayfindr/issues/1150)
tracks the correction, distinct helper delivery and fresh native qualification.

No retry, recovery, active helper replacement, creation-intent clearing or hold
release occurred. The second VM remains empty, unenrolled and writer-held; no
Source keys, ledger or archive were handed over. Older held operations remain
untouched. Target data/archive verification, delivery, post-archive erasure and
ordinary restore remain unaccepted. **Zero of 100 scenarios are qualified.**
The publication and historical observations below retain their dated scope.

## Publication and execution gates

There are three separate results:

1. **Local contract tests** exercise journal, protocol, backup and apply logic
   with controlled dependencies. They cannot prove systemd, Docker UID mapping,
   Unix-socket mounts, a guest reboot, or data survival on an installed VM.
2. **Pre-publication rehearsal** runs candidate code on an isolated VM and
   records the candidate commit and artifact identities. It can find integration
   defects before release. It does not qualify a published upgrade span.
3. **Published qualification** repeats the supported matrix with exact public
   release assets and images, then independently verifies the resulting data,
   services, origin, reboot and restore behavior.

Public [`v1.4.0`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.0)
is frozen at `0f4312f8f7bfae7dae556ea547fccda2cf66f43e`.
All five [exact-main CI jobs](https://github.com/adamgreenwell/wayfindr/actions/runs/38086965749)
and the [guarded publisher](https://github.com/adamgreenwell/wayfindr/actions/runs/38098816963)
passed. Independent public verification and a separate raw-evidence audit passed
for the Release, manifest/digest assets, exact source declarations, both
amd64/arm64 OCI platform/config/RootFS chains and `1.4.0`/`1.4`/`latest` aliases.
The release notes retain October 10, the release commit's date; public artifact
verification completed October 11 UTC (October 10 EDT).

The [publication receipt](evidence/managed-update/2026-10-10-v1.4.0-publication.json)
also binds helper `0.6.0` and its normal, legacy-recovery and active-operation
administrator CLIs. Published source `v1.2.0` remains at
`56374e9574ed84616aae430d06589cfe2f0b33a0`.

The real `v1.2.0` → `v1.4.0` minor pair is available for native testing.
Publication does not qualify managed protection/apply, reboot, fault recovery
or separate-VM restore. Managed updates remain **not qualified for production
use**, with zero of 100 managed scenarios qualified. U8/#1115, U9/#1116,
#1140 and epic #1107 remain open.

Development source now identifies the next line as `1.5.0-dev`. The
required-action declaration remains empty, standing notices and the retained
1.4.0 history remain intact. This housekeeping does not publish another release
or choose its feature scope.

**Installed Docker 29 compatibility is still a native gate.** The 1.2.0 helper
`0.4.0` assumes the local image ID equals the public configuration digest.
Docker 29/containerd instead exposed the OCI index as local image `.Id` and
container `.Image` on the observed ARM64 guest. Published helper `0.5.0`
separates those identities and verifies the selected platform manifest, full
Config and rootfs. A newer application image cannot replace the installed host
helper. Use the [supported exact-byte helper upgrade](managed-updater.md#upgrading-the-installed-helper)
and bind its actual completed transaction when adopting an older application
with the newer helper. Manual helper overwrite, marker deletion, store switching
and silent enrollment overwrite cannot establish this path.

The earlier [source and ordinary-restore receipt](evidence/managed-update/2026-10-10-published-source-and-ordinary-restore.json)
proves ARM64 published 1.2.0 installation/enrollment, idle helper restart and
actual autonomous idle guest reboot. It also records a separate clean,
unenrolled ordinary restore without force, using a fixed pre-erasure archive,
the real latest nonempty ledger and retained current encryption key. Positive
SYSTEM replay, survivor rows/local binary/settings/decryption, scrubbed tickets
and sequence checks passed. Those private-HTTP observations did not exercise
TLS, user-session broadcasting authorization, remote storage or rotated keys.
They do not qualify managed protection/apply or active-update recovery.

The [earlier candidate recovery receipt](evidence/managed-update/2026-10-10-docker29-helper-recovery.json)
and [merged-helper lifecycle rehearsal](evidence/managed-update/2026-10-10-helper-lifecycle-rehearsal.json)
remain dated evidence of unpublished-code trials. The latter passed normal
replacement and explicit same-transaction recovery after kernel-confirmed
atomic exchange and SIGKILL on ARM64/containerd, preserving the published
application, enrollment and seeded data. It proves same-kernel process-crash
recovery before parent-directory fsync, not power-loss or reboot durability.
Its historical `published: false` field remains unchanged; the later 1.3.0
publication is recorded separately above.

The older `v1.1.0` → `v1.1.1` [blocked gate](evidence/managed-update/README.md)
also remains valid: those immutable tags lack the managed updater contracts.
A success span needs two compatible published releases and supported base
Compose bytes; one release cannot supply both ends. The 1.2.0 → 1.3.0 minor
pair now exists, while other matrix cases still require their actual published
prerequisites. Keep each missing case blocked. Publication, helper tests and
source-only observations cannot fill the 100-case native matrix. U8/#1115,
U9/#1116, #1131 and epic #1107 remain open; this document records zero qualified
managed scenarios.

Release/tag creation, registry publication, implementation merges, production
changes and arbitrary image downgrades are separate actions. This qualification
plan authorizes none of them. Do not relabel a local image as an official public
release or bypass enrollment checks to turn a rehearsal into release evidence.

## Disposable installation boundary

Use fresh Ubuntu Server 24.04 LTS guests with systemd and rootful Docker Engine
and Compose. Record the guest architecture; an amd64 result does not qualify
arm64. Rootless Docker, user namespace remapping and external deployment owners
are refusal cases for this executor.

The managed installation must use the canonical `wayfindr-self-hosting` Compose
project, the reviewed unmodified base `compose.yml`, directly mapped host
UID:GID `1000:1000`, trusted root-owned installation paths, and the exact stable
official application image. Enrollment records private identity and file hashes.
After enrollment, use the activated `compose.updater.yml` alongside the base
file when inspecting or operating the application. The helper has one fixed
host service and state directory; use a separate VM for each independent
installation rather than several enrolled projects on one guest.

The existing public-artifact harness uses customizable `wayfindr-evidence-*`
projects and base Compose commands. Its successful install, restart or restore
does not prove managed enrollment. Its earlier reports remain evidence for the
commands and public artifacts they actually ran.

Before any injected interruption or reboot, bind the run to an explicit
disposable-installation confirmation, canonical installation directory,
installation UUID, boot ID, source identity, operation UUID and selected
checkpoint. Refuse absent or mismatched bindings. Retain an out-of-band guest
console, a bounded timeout and a way to reconnect. Record which actor requested
each mutation. A local developer Docker daemon, shared VM or production origin
must never become an implicit fallback target.

### Configured-origin trust before Start

Admit the configured public browser endpoint from the **web container** as well
as from the host. First establish TCP reachability, including the route from a
Docker bridge back to that VM's published HTTPS port. Then check normal PHP
peer and hostname verification with no application bootstrap or authenticated
traffic. A TCP timeout leaves certificate trust untested. PHP's
[certificate search locations](https://www.php.net/manual/en/function.openssl-get-cert-locations.php)
and [SSL context options](https://www.php.net/manual/en/context.ssl.php) describe
the container's own trust configuration; installing an issuer on the host does
not populate the image's trust store. Record these admissions separately before
Start. The published helper 0.10 host-origin check does not establish this
container connection.

Verify the enrolled HTTPS origin from the **guest host**, using its normal
system trust store, before starting a managed update. A browser on another
machine or a client supplied with a private CA does not establish host trust.
The helper's bounded network probe uses normal system trust and strips custom
process environment; passing `SSL_CERT_FILE` to an unrelated shell is insufficient.

Use a publicly trusted certificate, or explicitly install a reviewed private
issuer into that disposable host's operating-system trust store during lab
setup. Authenticate the issuer against the certificate exported through the
trusted guest/container connection and record its fingerprint before installation.
On Ubuntu, an approved PEM CA with a `.crt` suffix belongs in
`/usr/local/share/ca-certificates/`; `sudo update-ca-certificates` refreshes the
system store. Trust only the public issuer certificate, never a private key.
Do not use `--insecure`, an unverified SSL context or a helper-code patch.

Record a successful host-default HTTPS chain and hostname check, a fresh signed
source-release proof and the still-serving source state before Start. Preserve
the separate browser/client trust and TLS material checks. Correcting lab trust
does not convert an earlier failed operation into a successful upgrade or
authorize recovery of an existing held VM.

No procedure below requires a test-only bypass in the shipped helper. A fault
controller operates outside the helper, within the explicitly disposable guest,
and records the intervention and the resulting observations. Privileged
procedures are plans until the corresponding command has been exercised on that
guest; this document does not provide unexecuted privileged shell snippets.

## Evidence to freeze before the first operation

Record the run ID, guest/environment ID, UTC timestamps, OS, kernel,
architecture, Python/Docker/Compose versions, boot ID and helper version/protocol.
Record the published source and target tag, commit, release-manifest hash,
migration-history hash, OCI index digest, platform-manifest digest and image
configuration digest separately. A tag, image ID and multi-platform index digest
are different identities.

Freeze a synthetic used-install dataset before preparing the update:

- conversations, messages, tickets and their relationships;
- local attachment metadata and downloaded binary bytes;
- remote attachment metadata and downloaded binary bytes on a dedicated
  disposable S3-compatible dependency;
- encrypted settings plus values written under the effective current and
  previous application keys;
- an erasure recorded after the archive's snapshot point, with the latest
  separate ledger preserved;
- installation identity, proxy configuration and certificate material.

Compare logical data and retrieved bytes rather than a raw database dump whose
encoding or row order can change. Use run-keyed logical digests for sensitive
values and configuration, with the digest key retained privately. Public reports
must not contain application keys, credential tokens, secret fingerprints,
cookies, sessions, customer content, private endpoints or full Docker inspect
output. Verify decryption through the application; equal encrypted database
bytes alone do not establish usability. Record local and remote attachment
checks separately; an external-storage count does not prove that a remote binary
is retrievable.

The evidence contract names these invariants `conversations`,
`local_attachments`, `remote_attachments`, `encrypted_settings`,
`application_key`, `erasure_tombstones`, `installation_identity`,
`tls_certificates` and `proxy_configuration`. Missing before/after/restored
observations leave the corresponding claim unproved.

Schema-2 reports also record `post_erasure` for each invariant. The pre-update
and post-update digests must match. A real erasure after the protective archive
must change the `erasure_tombstones` digest, and the independent restore must
match that changed digest after replaying the latest ledger. The other eight
digests must remain equal across all four stages so a deleted synthetic victim
cannot hide damage to surviving data, keys, TLS or proxy configuration. An
ordinary `stable_patch` or `stable_minor` success records
`injection_observed: false`; fault scenarios must prove their intervention.
Earlier schema-2 partial reports without `post_erasure` remain readable, but
cannot satisfy the post-snapshot erasure gate.

Here, `installation_identity` and its run-keyed digest describe the preserved
logical application/site identity. Record the helper's host enrollment UUID
separately. A second restore VM must have its own host authority; matching
application identity does not require copying the original helper UUID,
credential, journal or enrollment marker onto another host.

## Required matrix

Evidence schema `2` repeats every scenario below for each supported native
combination: Linux amd64 and arm64, each with the classic and containerd image
store. These are 25 scenario identifiers across four combinations, or 100
separately observed cases. A containerd image index is not a config digest:
record the public index/platform/config digests, observed local ID and
descriptor, immutable version-plus-digest selector and explicit platform.
Containerd container observations must identify the selected platform manifest;
classic container observations may report null for `platform_manifest_digest`.
Successful schema-2 cases require helper `0.5.0` or later; the application protocol stays
`1`. Older schema-1 reports remain readable but cannot qualify this expanded
image-binding matrix. Synthetic fixtures exercise report consistency only.
The schema-2 `unsupported_ownership` case has a distinct shape: it records
four source owners and four independent restore VMs, without inventing a
helper operation or Docker on the host-PHP VMs. Each owner must prove the
pre-dispatch refusal, unchanged host state, ordinary backup and restore,
post-archive erasure, and matching run-keyed invariants. The host-PHP owner
has no Docker image store; its result is associated with a native lane only
to complete that lane's four-owner refusal set. The M04 case's public-chain
reference may come from an independent exact published-artifact observation;
it does not claim a target pull on an unsupported installation.

The scenario identifiers below are the evidence contract identifiers. A grouped
row requires separate observations for each identifier; one successful operation
does not pass every scenario in the row. The four ARM64 M01 cases, two
ARM64/classic M05 cases, two distinct ARM64/classic M06 failure cases, the
two ARM64/classic M07 cases, and one each of ARM64/classic M08, M09, M10,
M11, M12 and the ARM64/classic M14 authorization and protocol cases above are
the accepted cases so far, alongside all three ARM64/classic M13 fault cases,
the M02 skipped patch case, the ARM64/classic and ARM64/containerd M03
unverified identity cases, and the ARM64/containerd M05 metadata and pull
failures, the ARM64/containerd M06 disk and backup failures, and the
ARM64/containerd M07 conflicting-operations and duplicate-requests cases,
plus the ARM64/containerd M09 network-loss, M08 long-jobs, M10 helper-restart,
M11 VM-reboot, M12 interrupted-migration, all three M13 fault cases, and
M14 authorization and protocol cases, **38/100** after [PR #1280](https://github.com/adamgreenwell/wayfindr/pull/1280)
and its [main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47529361209).
The ARM64/containerd M02 skipped-patch case above brings the accepted matrix
to **39/100** after [PR #1281](https://github.com/adamgreenwell/wayfindr/pull/1281)
and its [main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47532280624).
The four-owner ARM64/containerd M04 case above brings it to **40/100** after
[PR #1286](https://github.com/adamgreenwell/wayfindr/pull/1286) and its
[main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47553692586).

| Group | Scenario identifiers | Procedure and required observation |
| --- | --- | --- |
| M01 | `stable_patch`, `stable_minor` | Run exact published supported patch and minor spans on used installations. Prove the requested tag/commit and all three OCI digests, completed guards and migrations, fresh target service IDs, configured-origin proof, synthetic-data survival and retained backup custody. |
| M02 | `major_actions`, `skipped_span`, `below_floor` | Use actual published release metadata that requires an operator action, an intermediate step or a minimum source. Prove the relevant refusal occurs before prohibited mutation and that the source remains usable. For `major_actions`, retain independent refusal evidence bound to the target manifest/actions, complete the real action, and then prove a verified target success; refusal alone is incomplete. Identify actual published intermediate artifacts for `skipped_span`. A metadata fixture is contract-test evidence only. |
| M03 | `legacy_identity` | Begin with an unsupported or unverified source identity. Prove preparation/start refuse and offer the appropriate external update guidance, without inferring identity from a displayed version or relabeling an image. |
| M04 | `unsupported_ownership` | Inspect external Docker, source/host-PHP and deployment-managed installations. Prove managed execution remains unavailable and that no enrollment/host mutation occurs. A single owner type does not cover the others. |
| M05 | `metadata_failure`, `pull_failure` | Deny metadata transport or an uncached target-image pull within the disposable guest. Record the exact denied transport and checkpoint. Prove no target migration/recreation occurred; report `failed_safe` only if the previous origin and services were independently verified. |
| M06 | `disk_failure`, `backup_failure` | Constrain a dedicated disposable filesystem/quota or deny the disposable backup dependency at a measured stage. Record the affected storage and actual error. Prove no migration admission without a verified fresh protective archive, and preserve either verified source serving or the explicit held recovery state. |
| M07 | `duplicate_requests`, `conflicting_operations` | Replay the same preparation/start/cancel request identity through the actual authenticated surface, and attempt another run with a different identity while ownership is active. Prove one accepted mutation, stable operation/plan binding, appropriate busy/conflict refusals and no duplicate migration or backup. |
| M08 | `long_jobs` | Keep a synthetic real job/request or PostgreSQL transaction active through drain. Prove new writes are fenced, no force-kill or premature snapshot occurs, and timeout retains uncertainty until the writer settles. After explicit recovery, independently verify the intended source or target serving state. |
| M09 | `browser_network_loss` | Disconnect the operator browser or drop its connection after an accepted request. Reconnect, reload and reopen from a saved operation. Prove the same host run continues, last-confirmed progress remains identifiable, and reconnection emits reads without replaying a mutation. |
| M10 | `helper_restart` | Interrupt the enrolled systemd helper at separately recorded preparation, drained/pre-migration and possible-migration checkpoints. Observe the changed executor generation and retained journal/hold. Use only the recovery action valid for that operation type; prove restart does not silently restart work. |
| M11 | `vm_reboot` | Reboot the actual guest with an owned operation and repeat post-reboot verification on that same persistent installation. Record the boot ID changing, systemd service startup, retained ownership/custody, Docker state and explicit recovery result. A stack restart or hosted-runner restart is insufficient. |
| M12 | `interrupted_migration` | Hold a synthetic migration at a deterministic database boundary and interrupt execution after durable migration intent. Observe the named migration container, immutable completion receipt if one exists, retained mutation flags and held origin. Prove ambiguous execution is not rerun or automatically downgraded; a proven completed target may finish verification through explicit recovery. |
| M13 | `stale_services`, `broken_origin`, `broken_realtime` | Separately leave a stale role/container, break the configured origin route, and break the actual realtime path. Prove neither a healthy web container nor a cached `/up` response grants success. The candidate executor requires authenticated private-channel delivery over the configured browser WebSocket endpoint while held, using a temporary channel and nonce. Independently test real delivery and user-session `/broadcasting/auth` after release; fixture checks do not prove the public transport or browser authorization on a VM. |
| M14 | `authorization`, `protocol_boundary` | Exercise actual operator sessions with valid/expired reauthentication, missing MFA where required, wrong role/actor, stale plan and cross-operation request IDs. Test socket peer UID, invalid credential/MAC, replay/expired nonce and forbidden path/image/command fields. Prove refusals precede dispatch and public output remains redacted. |
| M15 | `old_app_new_helper`, `new_app_old_helper` | Use actual compatible/incompatible published app/helper combinations. Prove unsupported combinations refuse before service interruption, and that supported old journal versions remain readable. Replacing helper files by hand is not an implemented upgrade workflow and cannot establish supported helper replacement. |
| M16 | All successful and recovered scenarios; independent restore | Repeat the logical-data and binary checks after every serving success or verified source recovery. On a second fresh disposable environment, restore the exact retained archive with privately retained effective keys and the latest erasure ledger, then independently verify every restored invariant. Backup byte verification and restore success are separate records. |

For M02 `below_floor`, retain the Planner receipt and bind its plan ID and
recorded source version to the helper's blocked operation. The schema-2
evidence records the published target manifest hash, the minimum starting
version, and the Planner's explicit floor refusal. Check the original service
IDs and their health after Plan. No fault injection, protection hold, or apply
operation is expected for this path.

The published M15 inventory through `v1.7.2` supports a positive
`old_app_new_helper` trial: a `v1.6.0` application can retain its identity
through a separate, supported upgrade from helper `0.11.0` to the published
`v1.7.2` helper `0.11.1`, then review the published `v1.7.0` application
target. Its schema-2 receipt must bind the completed helper replacement and
an actual pre-upgrade blocked Plan journal record to authenticated post-upgrade
readback before a new Plan and Start. This is a proposed trial, not an accepted
cell. Every published managed application from `v1.2.0` through `v1.7.2`
declares protocol `1` and a minimum helper of `0.4.0`; the first published
helper is `0.4.0`. Earlier application releases have no managed updater
contract. There is therefore no published incompatible pair for
`new_app_old_helper` yet. Keep that cell open; a fabricated `0.3.0` helper or
manual helper-file replacement cannot qualify it.

The read-only publication preflight can screen a proposed M15 pair for a
higher minimum helper version:

```sh
python3 scripts/self-host/update_vm_preflight.py \
  --source v1.6.0 --target v1.7.4 --m15-old-helper v1.7.2
```

This example is blocked because the published helper meets the target minimum.
For a future candidate, the report binds the target's declared minimum to its
published tag and source tree and hashes the selected published helper bundle.
A ready result establishes only that the helper version falls below the
declaration. Verify the baked target contract and the refusal on the VM before
reviewing a qualification report.

For this pre-protection refusal, the helper keeps the operation active at
`target_verified` with `recovery_required` and `apply_unavailable`. Record the
baked contract from the digest-bound, platform-specific target. Independently
check that the original service IDs and writer availability are unchanged, the
source still serves, and the helper acquired no maintenance hold or migration
admission. A fixture checks this path with a higher target helper minimum. The
published qualification still needs observations from the native guest.

If no actual public span exercises a required floor/action/compatibility case,
record it as blocked with the missing artifact prerequisite. Do not manufacture
release metadata inside the independent artifact verifier and then call that a
public release test. A case intentionally outside the supported executor must
prove refusal, not an invented successful upgrade.

## Fault seams and checkpoint observations

### Transport and storage

Metadata transport, OCI pull and configured-origin routing are separate seams.
Use a guest-scoped transport rule or disposable dependency to deny only the seam
being tested. Record when it was enabled/removed and whether bytes were cached.
For a pull failure, confirm the selected target was not already locally
available. Never remove the running source image or broadly prune a Docker host
to create an unwarmed target.

Capacity tests use a dedicated disposable filesystem or quota with retained
guest boot/log headroom. Do not fill a shared root filesystem. Distinguish
application backup storage, host custody/state storage and Docker image storage;
an error in one does not establish behavior in the others. State-disk failure
can prevent further journal commits, so an unavailable status response must
remain unknown until independently inspected. Denying an offsite mirror is not
proof of local archive corruption, independent offsite custody or durability.

### Writers and migration settlement

Use a synthetic application job/request or a controlled PostgreSQL session to
create a real busy-writer condition. A paused Docker container may exercise
container-state refusal, but does not prove graceful completion of a running
application job. Record worker/process identity and the database session's
actual settlement; a closed client connection does not prove its server-side
command stopped.

Observe the actual public checkpoint and operation UUID before intervention.
For deterministic interrupted migration, a disposable database lock can hold
the target's real migration transaction while the journal records
`migration_intent`. Record both facts before the interruption; missing them
means that injection did not prove the intended window. A failure with
`mutation_started = true` remains schema-ambiguous even if the migration table
appears unchanged. After the hold is released, count target migration execution
and compare immutable receipts rather than inferring that it ran only once.

The helper names one-shot backup and migration containers by operation UUID.
Observe their actual running/created/paused/exited state before recovery. Killing
a Compose client, restarting systemd, or timing out an RPC does not establish
that the Docker daemon's command is terminal. Do not remove those containers to
make a recovery check pass.

### Helper interruption and guest reboot

Capture a checkpoint before a controller requests helper interruption or an
operator reboots the guest; capture the real post-intervention state independently. Report a
graceful helper restart, process crash, guest reboot and abrupt power loss as
different interventions. A helper restart or ordinary guest reboot does not
prove crash/power-loss durability. Checkpoints can advance between observation
and interruption: retain the last observed checkpoint and the first recovered
checkpoint, and mark the intended injection window inconclusive when they do
not support it.

For helper/VM restart observations, bind the before and after journey to the
same operation UUID, request UUID and plan ID, with advancing journal revision.
A changed global generation without the same operation's evidence cannot
establish reconciliation.

Restarting the helper preserves active ownership and records
`reconciliation_required` for preparation or `recovery_required` for an
operation with protection/apply evidence. Preparation reconciliation, protection
recovery and apply recovery are distinct host actions. Recovery must verify
command settlement, identities and ownership before changing services. Neither
the controller nor an operator may clear a journal/marker, reset migration flags,
use ordinary maintenance release, or force-kill a writer to force a terminal
success. The runner's bounded interruption controller is an evidence tool, not
an automatic recovery agent.

## Outcome checks independent of the dialog

A successful update requires the exact accepted target identity and
`serving_verified`, verified migration/runtime receipts, committed
configuration, retained protective custody and release of this operation's
hold. Independently observe all five application roles (`web`, `queue`,
`backup-queue`, `scheduler`, `reverb`), PostgreSQL and Redis; role-specific live
processes; fresh target container IDs; expected mounts; and the configured origin
under held and released conditions. Exercise a queued synthetic job and the
authenticated realtime/support path after release. A process list or open port
does not establish completed work or message delivery.

The held state must fence new writes from HTTP/API/widget, inbound integrations,
queue workers and scheduled work; Reverb belongs in the host drain. Check this
while preserving a deliberately active writer for the long-job case. The hold
has no bypass cookie or automatic expiry. A `failed_safe` or `cancelled` result
requires independently verified previous-source serving evidence with no
possible schema mutation. A `recovery_required` result is a valid conservative
failure posture, but it is not successful recovery or permission to begin a
second operation.

The HTML dialog, one HTTP status, an accepted asynchronous request, a changing
timer, archive creation, validator success and a passing local test are each
intermediate evidence. None independently establishes the complete outcome.

## Separate restore drill

Keep the original operation and retained archive intact. Transfer only to a
second fresh disposable environment, using private custody for configuration,
effective current/previous keys and the latest erasure ledger. Do not publish
these private files as CI artifacts. The protective archive excludes the keys
and the separate erasure ledger; an offsite existence/size receipt does not
replace their custody or verify remote attachment bytes.

The restore environment must have a different environment ID and retain a
receipt binding the exact archive SHA-256 to the source operation. Verify the
archive exists and was retained separately from proving that restore completed.
Restore onto a schema-compatible release, preserve/reapply the latest erasures,
then test decryption, support records, local/remote binaries, identity and
configuration. Keep the restore VM's host-helper enrollment and credential
separate from the original host. Include an erasure made after the snapshot so
an older archive cannot silently resurrect the erased subject. Document how certificate/proxy
configuration was privately transferred and which endpoint was actually tested.

Ordinary application restore refuses while the managed hold is active. The
independent restore drill must not bypass the original VM's owned maintenance
state, clear its marker, or overwrite its journal. No successful disposable
restore establishes automatic post-migration rollback, arbitrary downgrade
safety, production restore readiness, offsite durability or mail delivery.

## Recording results and remaining gates

The [managed-update VM runner](../../scripts/smoke/managed-update-vm.py) has six
commands. Its [synthetic tests](../../scripts/test_managed_update_vm.py) verify
control boundaries without exercising Linux privileges or a real VM.

| Command | Implemented effect |
| --- | --- |
| `preflight` | Read public declarations for the exact `--source`, `--target` and optional distinct `--helper-release`; write an exclusive `--output` receipt and optional `--evidence-output` scaffold. It does not access a VM or Docker. A ready declaration is still unqualified. |
| `adopt` | With `--ack-disposable`, verify the actual baked source identity, five distinct running canonical services on that image, no active operation and authenticated helper identity. Independently bind the exact published helper files and any completed supported helper-upgrade receipt before writing a root-private source/target/helper marker. Isolation remains an operator attestation. It does not provision or enroll the installation. |
| `snapshot` | Capture the validated journal, authenticated helper identity when available, and minimal identities/running states for the five application services. It does not execute origin, runtime or data-survival checks. |
| `interrupt-helper` | Wait within a bounded interval for the exact owned operation/checkpoint, retain an interruption-intent receipt, and signal only the fixed helper service. Existing systemd restart policy may restart the helper. This command does not recover it or terminate application containers. |
| `checkpoint-reboot` | Retain an owned operation observation before a separately requested guest reboot. It does not reboot the VM. |
| `resume-reboot` | Compare the retained checkpoint with the same installation after a real changed boot ID, executor generation and advanced journal. It does not perform recovery or claim data survival. |

The runner never enrolls, starts an update, reboots, restores, clears a hold or
reports qualification. Use its help from the repository root:

```bash
python3 scripts/smoke/managed-update-vm.py --help
python3 scripts/smoke/managed-update-vm.py preflight --help
python3 scripts/self-host/update_vm_evidence.py --help
```

The matrix does not imply that every fault is automated. Evidence collection
needs actual observations from additional procedures for cases beyond those
controls. Keep VM receipts in private trusted root-owned directories; the
portable public preflight receipt does not authorize a privileged action.
The running helper version comes from its authenticated local status response,
with a root socket peer, nonce and HMAC verification. The observer distribution
version is recorded separately. An offline journal remains readable with
unverified helper identity and cannot authorize a fault injection.

### Adopting a source with a separately upgraded helper

An application release and its installed helper can have different published
source tags. A `v1.2.0` application initially enrolls helper `0.4.0`; after the
separate supported replacement, the application still reports `v1.2.0` while
the authenticated helper reports `0.5.0`. Do not replace the application identity
or reenroll to make those versions appear identical.

After publishing and independently verifying the selected helper distribution,
pass its exact stable tag as `--helper-release` and the completed replacement
receipt UUID as `--helper-upgrade-transaction` to `adopt`. Both flags are required
for this distinct-helper case. Use the receipt from that installation's actual
root-only upgrade. The runner verifies the selected release, source-tree blobs,
complete installed module hashes, source enrollment inputs, completed receipt
and transaction-derived retained old generation. It requires no pending
replacement/stop gate and verifies the current root systemd process through the
authenticated socket peer PID.

The private adoption marker uses schema `2`. Subsequent VM controls recheck its
local generations and receipt without repeating public metadata requests. The
receipt's startup generation is historical; a legitimate helper restart creates
a new authenticated generation. A display version alone cannot admit the host.

Public metadata reads are bounded and unauthenticated. Guests behind one NAT
share GitHub's public API allowance; retain each adopted installation's own
snapshot between fault scenarios instead of repeatedly adopting it. A transport
or rate-limit refusal is a missing prerequisite, not permission to relax checks.

The runner accepts the actual `accepted` and `prepare_started` checkpoints before
source/target/plan resolution. Those observations bind the requested release,
operation/request UUIDs, executor generation and journal revision and require
null unresolved identities with no mutation. Protection checkpoints such as
`fenced`, `drained` and `backup_verified` require the resolved plan and protection
record. Observations do not constitute an atomic pause or prove that an
intervention hit its intended window.

### Validating the sanitized report

Validate the sanitized report with the
[managed-update evidence contract](../../scripts/self-host/update_vm_evidence.py)
before attaching it to #1115. The validator takes a report path and exits `0`
only for a complete qualified report, `2` for valid incomplete/blocked evidence,
and `1` for invalid input. Its
[tests](../../scripts/test_update_vm_evidence.py) contain synthetic fixtures,
which must never be submitted as actual VM observations.

The validator checks structure and consistency of supplied
observations. It cannot independently prove that a report's VM facts are true,
that a published image was pulled, or that a recorded restore really occurred.
Retain the run commands, exit codes, logs, hashes and independent observation
receipts needed to review those claims. A missing prerequisite, blocked
scaffold or incomplete matrix must remain visibly unqualified.

U8 gates managed-update qualification and rollout until the actual published
matrix, a real same-guest reboot and the second-environment restore have evidence.
The first compatible source must be published before that matrix can run; its
publication does not clear this gate. Follow the separate
[release-readiness sequence](managed-update-release-readiness.md). U9 acceptance,
human review and production use remain separate gates.
