# Managed-update qualification evidence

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

An earlier [M06 AMD64/classic disk-failure run](https://github.com/adamgreenwell/wayfindr/actions/runs/47803756299)
on exact main `2237e8cd92bbaa4916ee0edc50e78bc142f780fa` passed observer
adoption at 10:52:11 UTC, then stopped at the anonymous metadata-budget gate
at 11:26:43 UTC. It produced no public artifact and reached neither Plan nor
Start, so it adds no matrix cell. The roughly 34-minute interval is consistent
with the gate's single bounded reset wait, but the public `budget_unverified`
result cannot establish whether the second probe was invalid or still below
the reserved floor. A subsequent M06-only diagnostic emits fixed context,
first-probe, reset-wait, and second-probe reason codes without publishing
headers, counters, or private guest logs. It does not retroactively resolve
this run's cause.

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

## Proposal — December 8, 2026 ARM64 M15 old app with new helper

Two local, native Apple Silicon Lima/VZ runs used fresh Ubuntu 24.04 source
and restore guests with Docker 29.1.3 and Compose 5.8.1. One pair used classic
`overlay2` and the other used the containerd image store. Both ran the same
[published main harness commit](https://github.com/adamgreenwell/wayfindr/commit/83164a78a13b5a81cbae394b86716852db46ef35).

Published v1.6.0 with helper 0.11.0 recorded an authenticated Plan for v1.7.0
before Start. The published v1.7.2 helper distribution upgraded the helper to
0.11.1 while v1.6.0 stayed installed. Authenticated status and helper
history read back the same old journal record. A new Plan and a single
authenticated Start then brought v1.7.0 to `succeeded / serving_verified`.
The target passed signed HTTPS, private WSS, the support loop, and the nine
populated fixture checks on both stores.

Each distinct empty restore guest verified the handoff hash, restored the
retained source archive without force, and replayed the post-archive
erasure. Both attachment stores, all nine post-erasure checks, five source
roles, signed HTTPS, private WSS, and the support loop passed. Each restore
guest then cold-booted with a changed boot ID and passed the post-boot
service, TLS, S3 readiness, and fixture checks.

| Captured file | SHA-256 |
| --- | --- |
| [Classic schema-2 case](2026-12-08-m15-old-app-new-helper-arm64-classic-schema2.json) | `e2374fc7634bfb5de39d7ea0271eb88120081397ccd14f52bc71417c4ccb2a90` |
| [Classic run report](2026-12-08-m15-old-app-new-helper-arm64-classic-run-detail.json) | `14cdd5b0d3e4fed5d954c14b06d68dfdd9be10c11b02d53d709e35a8737af86b` |
| [Containerd schema-2 case](2026-12-08-m15-old-app-new-helper-arm64-containerd-schema2.json) | `0aa74e583408ff4d6bad062ea4c229cad179849e2483e698b062f38eab907daa` |
| [Containerd run report](2026-12-08-m15-old-app-new-helper-arm64-containerd-run-detail.json) | `bb005334ac1ecc0bd45358d3b193e5412713cd5315eb8661acfd394a5beb2f46` |

Rebuilding from the pinned harness, bounded local receipts, and original
finish timestamps reproduced both cases byte for byte. The validator
returned exit 2 for the expected global limitations
`image_store_matrix_unverified`, `qualification_limited`, `reboot_unverified`,
and `scenario_missing`. Both `old_app_new_helper` cases have zero local
issues. The cold boot belongs to the restore VM, so it leaves the
managed-update reboot coverage unchanged.

The captured reports each propose one cell and retain
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The capture-time accepted count was
**86/100**. The checkpoint above records the subsequent independent review
and merged-main CI that accepted both cells.

## Proposal — December 8, 2026 AMD64/containerd M05 metadata and pull failures

The hosted KVM workflow on exact harness commit
`1159a1e840fe398bff356485a25ac566247ae0fb` completed the two refusal
cases, a separate clean Plan and Start, and an independent ordinary restore.
A cold boot changed the restore VM’s boot ID. Run `47945205960`, attempt `2`, job
`147072593730` uploaded artifact `16118793164` with 31 bounded JSON receipts.
The public ZIP SHA-256 is
`c1f5b913e05f66dac7a4e36d8f7c9c01c7c73b76e0806d4c7afd2a7c8caba282`.
The two files below match that hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47945205960/job/147072593730) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47945205960/artifacts/16118793164)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-08-m05-metadata-and-pull-failure-amd64-containerd-schema2.json) | `3abf1f191ea58cac1630ad3fd9aff9274d08b3d1bf0ae51404cdaffb957ed04c` |
| [Bounded run report](2026-12-08-m05-metadata-and-pull-failure-amd64-containerd-run-detail.json) | `cfc6218a6fa8eaa12a81b5932aebf236ac5eda3c97aa5ab5ee70f28aaed2683f` |

Both fresh Ubuntu 24.04 AMD64 guests used Docker's containerd image store. The
case binds the published v1.7.0 source
(`4b9c621da22c8528173fb585d324ba4afd958f19`) and v1.7.1 target
(`c47a3d6f342d4ba98c11b1e7353942320b45f0ec`) through their OCI indexes
and AMD64 platform manifests, with helper 0.11.0. The metadata transport fault
left Plan `blocked / prepare_started` with `prepare_failed`. The separately
armed pull refusal left the one Start `failed_safe /
previous_serving_verified` with `artifact_verification_failed`. Each operation
recorded zero mutations. The metadata refusal stopped before Start, and the
pull refusal kept its target uncached after the one Start. Checks verified
the five original source roles, data invariants, signed HTTPS, private WSS,
and support after the refusals. Both refusals completed without creating a
protective archive.

After the faults cleared, a separate clean operation reached `succeeded /
serving_verified`. Its retained source archive was restored through the
ordinary path on a distinct empty VM. The restore verified archive and
installation custody, the erasure ledger, original TLS certificate and proxy,
source roles, data invariants, private WSS, and support. Cold boot changed the
restore VM's boot ID, and postboot checks passed for the five roles, Caddy,
HTTPS, and S3 readiness. The report binds the private handoff by digest; the
pinned builder reproduced the hosted schema-2 case byte for byte after using
its captured assembly timestamp.

The local validator recognized `metadata_failure` and `pull_failure` and exited
`2` with only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The immutable report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`, while proposing two distinct cells.
The capture-time checkpoint was **84/100**. The acceptance row above records
the subsequent review and merged-main CI. Managed updates remain unqualified
for production.

## Proposal — December 7, 2026 AMD64/classic M06 backup failure

The hosted KVM job on exact main `2cbf1a40bb70c26b04362963bd400f294362e080`
completed the isolated backup-gateway fault, a distinct clean update, and an
independent ordinary restore with a changed-boot-ID cold boot. Artifact
`16094535239` contains 28 bounded JSON receipts. Its ZIP SHA-256 is
`32ea9df9d69e6d704d195d2ba55754a72849ba9a874cbe219356771fc7ce4e77`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47892681689/job/146886845271) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47892681689/artifacts/16094535239)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m06-backup-failure-amd64-classic-schema2.json) | `45287840d7905883ce4c79121174690c122ac798af513aa233dd6c9f0fd7267e` |
| [Bounded run report](2026-12-07-m06-backup-failure-amd64-classic-run-detail.json) | `b31b5c8f08c975385a527b9576c26b51c387ef782969ef4dd146b41bcdd5a18b` |

Docker 29.1.3 used the classic image store in both fresh guests. The case binds
the published v1.7.0 source and v1.7.1 target by their OCI indexes and AMD64
platform manifests, with helper 0.11.0. Before the fault, an ordinary source
backup verified exact offsite bytes. The dedicated backup S3 gateway was then
made unavailable while the separate attachment gateway stayed active; direct
backup transport was denied. The faulted Start returned
`failed_safe / previous_serving_verified` with `backup_failed` before mutation,
migration, configuration commit, or protective archive creation. The same five
source roles, nine populated invariants, signed HTTPS, private WSS, and support
passed through the refusal. A second ordinary source backup verified exact
offsite bytes after the fault, and cleanup removed only the fault operation's
exited backup one-off while preserving custody and the five source roles.

A distinct clean operation reached `succeeded / serving_verified` and retained
its protective archive. Its offsite copy matched the exact archive bytes. A
separate empty VM restored that archive through the ordinary restore path and
verified the erasure ledger, nine invariants, original TLS and proxy, source
roles, private WSS, and support. Its boot ID changed on cold boot, and all five
roles, Caddy, HTTPS, and S3 readiness passed after restart. The report binds
the private handoff by digest. An independent rebuild from the pinned sources
matched the uploaded case after restoring its captured assembly timestamp.

The local validator recognized one `backup_failure` case and exited `2` with
only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The captured report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The published accepted checkpoint was **78/100**
at capture. This cell awaits evidence promotion and five green checks on its
exact merged-main commit. Managed updates remain unqualified for production.

## Proposal — December 7, 2026 AMD64/containerd M06 backup failure

The hosted KVM job on exact main `2cbf1a40bb70c26b04362963bd400f294362e080`
completed the backup-gateway fault, a separate clean update, and an independent
ordinary restore with a changed-boot-ID cold boot. Artifact `16096162446`
contains 28 bounded JSON receipts. Its ZIP SHA-256 is
`c486a506252f66207c9f0abddc560d604bab8e062e4b916722fc7632a673ef4b`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47895389304/job/146896445394) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47895389304/artifacts/16096162446)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m06-backup-failure-amd64-containerd-schema2.json) | `f25aaf0901391c217242b1735233eb4fdb856be3e922bbd896e1777ab54942d5` |
| [Bounded run report](2026-12-07-m06-backup-failure-amd64-containerd-run-detail.json) | `06815eef6c60cc672fdd14c6674cb2d9fef0afd4daea96521a342d40db39b8a1` |

Docker 29.1.3 used containerd in both fresh guests. The case binds published
v1.7.0 (`4b9c621da22c8528173fb585d324ba4afd958f19`) and v1.7.1
(`c47a3d6f342d4ba98c11b1e7353942320b45f0ec`) through their OCI indexes and
AMD64 platform manifests. The installed helper remained 0.11.0. An ordinary
source backup verified exact offsite bytes before the dedicated backup S3
gateway stopped. The separate attachment gateway stayed active, and direct
backup transport was denied. The faulted Start ended
`failed_safe / previous_serving_verified` with `backup_failed` before mutation,
migration, configuration commit, or creation of a protective archive.
The five source roles, nine invariants, signed HTTPS, private WSS, and support
passed through the refusal. After fault clearance, a second ordinary backup
verified exact offsite bytes, and cleanup removed only the fault operation's
exited backup container while preserving custody and source roles.

A separate clean operation reached `succeeded / serving_verified`, and its
offsite copy matched the retained protective archive byte for byte. A distinct
empty VM restored the exact source archive, replayed the erasure ledger, and
verified the nine invariants, original TLS and proxy, five source roles,
private WSS, and support. A cold boot changed its boot ID and passed the
postboot role, Caddy, HTTPS, and S3 checks. The report binds the private
handoff by digest. The pinned builder reproduced the hosted case with its
captured assembly timestamp.

The local validator recognized one `backup_failure` case and exited `2` with
only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The immutable report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The published accepted checkpoint was **78/100**
at capture. This cell awaits evidence promotion and five green checks on its
exact merged-main commit. Managed updates remain unqualified for production.

## Proposal — December 7, 2026 AMD64/classic M05 metadata and pull failures

The hosted KVM job on exact main `a27f40521d869ce88bb2e51a1c15c576446a4d6e`
completed the two refusal cases, a separate clean update, and an independent
ordinary restore with a changed-boot-ID cold boot. Artifact `16089354900`
contains 31 bounded JSON receipts. Its ZIP SHA-256 is
`d8e9987508dd7d861c931215483fa1198ca704fd9cfa3c12d50a404d4290e9d4`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47885676299/job/146861986850) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47885676299/artifacts/16089354900)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m05-metadata-and-pull-failure-amd64-classic-schema2.json) | `7c027dba5d74afef690d4b3c5a3497d87f63d319d23df7b24ecae9885f05fa1d` |
| [Bounded run report](2026-12-07-m05-metadata-and-pull-failure-amd64-classic-run-detail.json) | `059ba2a5664a500bf1c3b2d0f07a4de1ccd5c5c17533b75fb39a03c8919ca019` |

Both guests used Docker 29.1.3 with classic overlay2. The case binds the
published v1.7.0 source (`4b9c621da22c8528173fb585d324ba4afd958f19`) and
v1.7.1 target (`c47a3d6f342d4ba98c11b1e7353942320b45f0ec`). With helper
0.11.0, a web-container metadata transport denial left the first Plan
`blocked / prepare_started` with `prepare_failed` before a mutation or archive.

After the proxy-induced Docker restart, the hosted log records that
`m05_source_readiness_before_start` passed. That read-only stage checked the
pinned source roles and image, dependencies, writers, and web readiness while
the pull fault stayed armed and the target remained uncached. The one original
Start then ended `failed_safe / previous_serving_verified` with
`artifact_verification_failed`. The fault produced no protective archive,
migration, or configuration commit. The receipt bound the uncached target and
failed operation to its executor generation before the proxy was removed. All
five source roles, nine invariants, signed HTTPS, private WSS, and support
passed through the refusals.

After the proxy was cleared and the 61-second authentication quiet window
passed, a separate clean Plan and Start reached `succeeded / serving_verified`.
A distinct empty VM restored that operation's exact retained source archive,
replayed the erasure ledger, and verified all nine invariants, source roles,
original TLS and proxy, private WSS, and support. Its boot ID changed on cold
boot, and the postboot checks verified the five roles, Caddy, and S3 readiness.
An independent reconstruction from the pinned sources matched the hosted case
using its captured assembly timestamp.

The local validator recognized `metadata_failure` and `pull_failure` and exited
`2` with only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The original hosted report retains
`managed_update_cases_added: 2` and `full_matrix_complete: false`. The
published accepted checkpoint was **78/100** at proposal time. Both cells await
formal evidence acceptance and five green checks on their exact evidence
merge. Managed updates remain unqualified for production.

## Historical proposal — December 7, 2026 AMD64/containerd M13 stale services

The hosted KVM run on exact main `b964b8e647ac3ef52208aeeae642da48a3f69cda` completed the
held update, same-operation recovery, independent ordinary restore, and
changed-boot-ID cold boot. Bounded artifact `16076321087`
contains 27 JSON receipts, including the hosted case, recovery detail, and
run report. The ZIP SHA-256 is
`6b9d77707ac59324b83f570cc3f2b281677b7ad457b352e714a133dce04e6c05`.
The three files below match the upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47853467858/job/146748028173) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47853467858/artifacts/16076321087)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m13-stale-services-amd64-containerd-schema2.json) | `688ad1c86cf5dd3093792822537217441763cbd06c7e6304211d28dec3ff68ba` |
| [Recovery detail](2026-12-07-m13-stale-services-amd64-containerd-recovery-detail.json) | `f4973f013e45e7074996c19a91f866c0e88121ca1831f1f159471e74577b7f0d` |
| [Bounded run report](2026-12-07-m13-stale-services-amd64-containerd-run-detail.json) | `f617c590a7980f2bc46773f80351b3702baf20cc998f8e96fff2e988103e1040` |

With helper 0.11.1, one published v1.7.1-to-v1.7.2 Start held at
`apply_release_intent` when the target queue was deliberately stopped. The
queue stopped synchronously with exit 0 and Docker's OOM flag clear. `/up`
returned 503. Repair restored the original Docker binary and restarted that queue.
`recover-apply` brought the same operation, request, and Plan from held
revision 18 to `serving_verified` at revision 29, retaining the target role
IDs, migration receipt, and archive custody. The nine populated invariants,
support, private WSS, and user-session broadcast authorization passed.

A distinct empty AMD64/containerd guest restored the exact source archive
through the ordinary restore procedure. It verified the erasure ledger, nine
invariants including remote attachments, source roles, original TLS and proxy,
private WSS, and support. A cold boot changed its boot ID and passed the
postboot checks. An independent audit checked all 27 bounded receipts against
the hosted run and rebuilt the case from pinned sources. The local validator
recognized one `stale_services` case and exited `2` with only
`image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`.

The captured report still says `evidence_review_pending: true`,
`managed_update_cases_added: 0`, and `full_matrix_complete: false`. The matrix
was **68/100** when this AMD64/containerd cell was proposed. Independent
review and the five checks on #1445's exact merged-main commit accepted it.

## Historical proposal — December 7, 2026 AMD64/classic M06 disk failure

The hosted KVM job on exact main `aca052fe0988efd311d1f07a80f3d503a27fbe0c`
completed the disk-custody fault, a separate clean update, and independent
ordinary restore. The restored VM passed checks after a cold boot. Bounded artifact
`16077727865` contains 25 JSON receipts. Its ZIP SHA-256 is
`402115e0776764cc4d7a2aecf47e7460edc74c4c6835db4fbb476acbd111b857`.
The case and run report below match the upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47857105213/job/146760930096) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47857105213/artifacts/16077727865)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m06-disk-failure-amd64-classic-schema2.json) | `4c52aa12d8d0ce207741902a2a9b3984805372793a3c9b00b68ec90013e05d7f` |
| [Bounded run report](2026-12-07-m06-disk-failure-amd64-classic-run-detail.json) | `905d0d47c53c277e389ce98d2601929b1066a07d89b7b6ce6868df0abd53c923` |

A 16 MiB tmpfs constrained only the helper's protective custody path while
the root disk retained headroom. The faulted Start returned
`failed_safe / previous_serving_verified` with `custody_failed` before
migration, configuration commit, or protective archive creation. The same
five source roles, signed HTTPS, private WSS, support, and nine populated
invariants passed after the refusal. Cleanup removed only the fault
operation's exited backup one-off and verified unchanged source roles and
custody files.

A separate Plan and Start with helper 0.11.0 updated published v1.7.0 to
v1.7.1 and reached `succeeded / serving_verified`. A distinct empty classic
VM restored that clean operation's exact retained source archive and replayed
the erasure ledger. The nine invariants, original TLS and proxy, source roles,
support, and private WSS passed. A cold boot changed the restore boot ID and
passed the postboot checks, including Caddy and S3 readiness. The clean
protection receipt records offsite archive upload as unconfigured. The ZIP
contains the handoff digest, while the handoff itself stayed in the private
workflow. An independent rebuild from the pinned source reproduced the
hosted case with its captured finish timestamp. The local validator
recognized one `disk_failure` case and exited `2` with only
`image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`.

The captured report retains `evidence_review_pending: true`,
`managed_update_cases_added: 0`, and `full_matrix_complete: false`. The
accepted checkpoint was **68/100** when this AMD64/classic case was proposed.
Independent review and the five checks on #1445's exact merged-main commit
accepted this cell.

## Historical proposal — December 7, 2026 AMD64 M04 unsupported ownership

Six Docker owner pairs completed in attempt 1 on exact main
`376d2c5ffbb4e8098d7147b4684194aac8128423`. The host-PHP job failed before
producing a complete pair, so that workflow's case assembly was skipped.
The corrected host-only dispatch on exact main
`03ddf283aa8c44b1e5fcf2214153db02c2168733` completed its source and restore
pair and skipped hosted assembly.
[Six Docker pairs](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/attempts/1) ·
[Corrected host-PHP pair](https://github.com/adamgreenwell/wayfindr/actions/runs/47857791691/job/146763398703)

| Bounded receipt set | Artifact ID | ZIP SHA-256 |
| --- | --- | --- |
| External Docker, classic | [16069808736](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16069808736) | `a541bffed0311b98bdf8817e84fe96edeb679cbd5e171f53cad4123d441c1253` |
| External Docker, containerd | [16071230415](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16071230415) | `2bafeef0978397b26cc3c488ff59b03a112334cf5bd1fa6363a932f39a19f326` |
| Clean source build, classic | [16072727675](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16072727675) | `ca2f89d5c7f243428edf1ab7b9dc73e9baf4e40518e8069ee4ebac8c7de5644a` |
| Clean source build, containerd | [16068629931](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16068629931) | `6c843fa4827259d6f689268f91259c95eaec96cb7397341ddb8d0c7363fcfe9a` |
| Deployment platform, classic | [16070736455](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16070736455) | `0bb64f81fafab153d12f4cf43daf3888127c826abe6c15270464ea170eea27c7` |
| Deployment platform, containerd | [16071105976](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358/artifacts/16071105976) | `4bdc5e1a78b53684d4aedefd058e118d483bd877cbd15b41c9178e349976316a` |
| Docker-free host PHP | [16078306514](https://github.com/adamgreenwell/wayfindr/actions/runs/47857791691/artifacts/16078306514) | `c57709acf33dcff3073cc46396b0b25f5be1dc452e837b620fceb9b5a7e646fb` |

The unmodified builder from `03ddf283` assembled both schema-2 cases locally
from the seven complete receipt sets. Fourteen distinct AMD64 VMs cover the
seven source and independent restore pairs. Each case uses three Docker owner
pairs on its own store and shares the same Docker-free host-PHP pair. A second
local build matched both reports after accounting for the generated report IDs. This
follows the ARM64/classic evidence's reuse of the independently restored
host-PHP pair from the ARM64/containerd case. [ARM64 precedent #1288](https://github.com/adamgreenwell/wayfindr/pull/1288)

| Locally assembled case | SHA-256 |
| --- | --- |
| [AMD64/classic schema-2 case](2026-12-07-m04-ownership-amd64-classic-schema2.json) | `6e2eb801eeb474bdd0187972b4efcee32e589c936107149f463c3f78c44f680b` |
| [AMD64/containerd schema-2 case](2026-12-07-m04-ownership-amd64-containerd-schema2.json) | `4cefa0c540121ebccb94932711ddc642fa25ba23a693651866e6913cd1c01721` |

All owners kept managed eligibility and execution disabled, retained their
manual guidance, and refused the authenticated operator Plan with HTTP 503
and `installation_ineligible` before helper dispatch. The host-PHP CLI returned
`update_available` with exit `0` for the published release review. Its
ownership and runtime blockers were present, no helper was enrolled, and snapshots
matched before and after both Plans. The source build recorded `1.7.1-dev`
with the verified public source commit and kept release identity unverified
on restore. The v1.7.1 and v1.7.2 published references establish the release
pair for the refusal checks. The managed-action observations end at Plan refusal.

Each pair matched the ordinary backup's local and remote bytes, replayed
post-archive erasure on a distinct restore VM, and verified nine invariants,
original TLS and proxy, and runtime services after a cold boot changed the
boot ID. The Docker owners also verified private WSS. The host-PHP guest
remained Docker-free, with PHP-FPM, PostgreSQL, Redis, Caddy, and signed HTTPS
verified after cold boot. Both validators exited `2` with one
`unsupported_ownership` case each and only the four expected matrix-wide gaps.

The matrix was **68/100** when these two cells were proposed. Independent
review and the five checks on #1445's exact merged-main commit accepted both.

## Proposal — December 7, 2026 AMD64/classic M07 conflicting operations

The hosted KVM job on exact main `5af2daa2e867e90609083ca95a5fdc7df7628d20`
completed the conflicting Plan refusal, the original update, and an independent
ordinary restore with a changed-boot-ID cold boot. Artifact `16090254982`
contains 23 bounded JSON receipts. Its ZIP SHA-256 is
`3da72302e9166c66668f1952eb82cd305efc58813a32691e7f2aeeba9604a2a2`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47889659966/job/146876153625) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47889659966/artifacts/16090254982)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m07-conflicting-operations-amd64-classic-schema2.json) | `9627d5b4c646542d2c23aaf7a590ecf51a842face504572d2850d710f0b4ed7f` |
| [Bounded run report](2026-12-07-m07-conflicting-operations-amd64-classic-run-detail.json) | `00741ef216c8c84d4be4f0b9a52c15da5cb290df25c8dc042c0fb0f192978a38` |

Docker 29.1.3 used the classic image store in both fresh guests. The case binds
the published v1.7.0 source and v1.7.1 target through their OCI indexes and
AMD64 platform manifests, with installed helper 0.11.0. At
`downloading / target_download_intent`, a second authenticated Plan with a
different request ID returned HTTP 409 and `helper_refused:operation_busy`.
The original operation and Plan remained active before mutation. All five
source roles, nine populated invariants, signed HTTPS, private WSS, and
support passed through the refusal.

The gate released the pull and verified restoration of the original Docker
binary. The original operation reached `succeeded / serving_verified` with
one Start, one protective archive, one migration phase, and one history entry.
A separate empty VM restored that retained source archive through the ordinary
restore path and verified the erasure ledger, nine invariants, original TLS
and proxy, source roles, private WSS, and support. Its boot ID changed on cold
boot; all five roles and S3 readiness passed after restart. The report binds
the private handoff by digest. An independent rebuild from the pinned sources
matched the uploaded case after restoring its captured assembly timestamp.

The local validator recognized one `conflicting_operations` case and exited
`2` with only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The captured report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The published accepted checkpoint was **78/100**
at capture. This cell awaits evidence promotion and five green checks on its
exact merged-main commit. Managed updates remain unqualified for production.

## Proposal — December 7, 2026 AMD64/containerd M07 conflicting operations

The hosted KVM job on exact main `2da61faf73c5f5b7fbb20e33047dcebb5955c233`
completed the concurrent request refusal, the original update, and an independent
ordinary restore with a changed-boot-ID cold boot. Artifact `16088271996`
contains 23 bounded JSON receipts. Its ZIP SHA-256 is
`cee5ffcfe9d82d9cd1218751e066c723d6dd0bbbfc096a8afc13bd74ae7d6588`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47879936541/job/146841631490) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47879936541/artifacts/16088271996)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m07-conflicting-operations-amd64-containerd-schema2.json) | `1896f1fe029282f0b2dc766e57e3487ec790f4997504595aa53876fa208598c2` |
| [Bounded run report](2026-12-07-m07-conflicting-operations-amd64-containerd-run-detail.json) | `226e69a74d2c91271b0aad2e70dad8ddb44b7b6b1e09a6305d649217c9d68385` |

Docker 29.1.3 used the containerd image store in both guests. The case binds
the published v1.7.0 source (`4b9c621da22c8528173fb585d324ba4afd958f19`) and
v1.7.1 target (`c47a3d6f342d4ba98c11b1e7353942320b45f0ec`) by their OCI
indexes and AMD64 platform manifests. The installed helper remained 0.11.0.
At `downloading / target_download_intent`, a second authenticated Plan with a
new request ID returned HTTP 409 with `helper_refused:operation_busy`. The
original operation and Plan stayed active without starting a mutation. All
five source roles, nine populated invariants, signed HTTPS, private WSS, and
support passed through the refusal.

The gate released the download and verified restoration of the original Docker
binary. The original operation reached `succeeded / serving_verified` with
one Start, one protective archive, one migration phase, and one history entry. A
separate empty VM restored that exact retained source archive, replayed the
erasure ledger, and verified the nine invariants, original TLS and proxy,
source roles, private WSS, and support. Its boot ID changed on cold boot, and
all five roles, Caddy, and S3 readiness passed after restart. The report binds
the private handoff by digest. An independent rebuild from the pinned sources
matched the uploaded case using the captured assembly timestamp.

The local validator recognized one `conflicting_operations` case and exited
`2` with only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The captured report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. The published ledger recorded **72/100** when
the run finished. This cell awaits evidence promotion and five green checks on
its exact merged-main commit. Managed updates remain unqualified for production.

## Historical proposal — December 7, 2026 AMD64/containerd M06 disk failure

The hosted KVM job on exact main `03ddf283aa8c44b1e5fcf2214153db02c2168733`
completed the protection-custody fault, a separate clean update, and an
independent ordinary restore. The restore VM passed its changed-boot-ID
cold-boot checks. Artifact `16080562108` contains 25 bounded JSON receipts.
Its ZIP SHA-256 is
`785b15e236d7fe83e7bf1cb446ca744fb0659b133e0cd6308db95c19f2db587e`.
The two files below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47859875449/job/146770794892) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47859875449/artifacts/16080562108)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m06-disk-failure-amd64-containerd-schema2.json) | `5080b8600a2e116a66110a3444c9035ecf5b790612d989db377e61d9ed40b7ba` |
| [Bounded run report](2026-12-07-m06-disk-failure-amd64-containerd-run-detail.json) | `ae24cc1249268158ec6ea0bfb38e3292616a91f5a7a7c97ee28de00de16f19c3` |

A 16 MiB tmpfs confined the disk fault to the helper's protective custody
path. The root disk retained headroom. The faulted Start returned
`failed_safe / previous_serving_verified` with `custody_failed` before
migration, configuration commit, or protective archive creation. The five
source roles, signed HTTPS, private WSS, support, and nine invariants held
through the refusal. Cleanup removed the fault operation's exited backup
one-off and verified unchanged source roles and custody files.

A separate Plan and Start with helper 0.11.0 completed the published v1.7.0
to v1.7.1 update at `succeeded / serving_verified`. The case binds the
containerd platform manifest. A distinct empty containerd VM restored the
clean operation's exact retained source archive, replayed the erasure ledger,
and verified the nine invariants, source roles, original TLS and proxy, private
WSS, and support. The changed boot ID and postboot S3 readiness were verified.
Offsite archive upload was unconfigured. The public report records the handoff
digest, and the handoff itself stayed private. An independent rebuild from
the pinned source reproduced the hosted case with its captured finish timestamp.

The local validator recognized one `disk_failure` case and exited `2` with
only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The report preserves one proposed
cell, zero added, evidence review pending, and the incomplete matrix. The
accepted checkpoint was **68/100** at proposal time. This containerd cell
was accepted after independent review and five green checks on the exact
#1453 evidence merge.

## Historical proposal — December 7, 2026 AMD64/containerd M14 authorization and protocol boundary

The hosted KVM job on exact main `42862fe6660d3b28079713e56885622ce9a77983`
completed the refusal checks, one authenticated update, and an independent
ordinary restore followed by a cold boot. Artifact `16079807358` contains
27 bounded JSON receipts. Its ZIP SHA-256 is
`4b1049f388613c88023d09994b9687ea4df30c0f81951ff6d7e09fcd34a57e1e`.
The two files below match the upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47861931755/job/146778038213) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47861931755/artifacts/16079807358)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m14-authorization-protocol-amd64-containerd-schema2.json) | `cf77d09a81a964e5641f0cdc4a539ce9c916713420dfc2f8b0068f5e1483cdd5` |
| [Bounded run report](2026-12-07-m14-authorization-protocol-amd64-containerd-run-detail.json) | `8424b7fd94371bb65e32054f481a2ca41ad22854c10ef67f1abfbf0ebfa039de` |

With helper 0.11.1, six pre-Plan and thirteen post-Plan HTTP refusals covered
operator authorization and request boundaries. Twelve Unix-socket refusals
covered protocol, installation and peer identity, nonces, credentials, and
forbidden fields. The reviewed operation remained `blocked / plan_reported`
without mutation through the post-Plan and socket checks. The signed-in
operator's own private channel was authorized and an existing cross-account
channel returned a redacted 403 before Start and after the update. One
authenticated Start by the same operator advanced the same operation to
`succeeded / serving_verified` from published v1.7.1 to v1.7.2.

A distinct empty containerd VM restored the exact retained source archive and
replayed erasure. The nine invariants, source roles, original TLS and proxy,
private WSS, and support passed. The cold boot changed the restore boot ID and
passed the postboot checks, including S3 readiness. The protected archive's
offsite upload was unconfigured. The bounded upload holds response hashes and
the handoff digest. Raw response headers and handoff bytes stayed private.
An independent rebuild with the pinned source and captured finish timestamp
reproduced the hosted case. Local validation exited `2`, with both
`authorization` and `protocol_boundary` present and only the four matrix-wide
gaps.

The captured report marks two proposed cells, zero added, evidence review
pending, and the full matrix incomplete. The accepted checkpoint at capture
was **68/100**. Independent review and five green checks on the exact #1453
evidence merge accepted both containerd cells.

## Historical proposal — December 7, 2026 AMD64/classic M14 authorization and protocol boundary

The hosted KVM job on exact main `42862fe6660d3b28079713e56885622ce9a77983`
completed the refusal checks, one authenticated update, and an independent
ordinary restore with a changed-boot-ID cold boot. Artifact `16082018311`
contains 27 bounded JSON receipts. Its ZIP SHA-256 is
`87f77d7593eacd8d71bb0bc42c943319b88eaeabac61fa567275a8ad5b8cfcac`.
The case and report below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47865821746/job/146791744739) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47865821746/artifacts/16082018311)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m14-authorization-protocol-amd64-classic-schema2.json) | `cad00394bab4becc1865d308f645f40364b178c15e3ff1e6c70973970b8562c0` |
| [Bounded run report](2026-12-07-m14-authorization-protocol-amd64-classic-run-detail.json) | `c495f8516c7ed319360d30738ede7f00356b8805ccc126c7cedfef595a78a79d` |

With helper 0.11.1, the source passed six pre-Plan and thirteen post-Plan
HTTP refusals and twelve Unix-socket refusals. The reviewed operation
remained `blocked / plan_reported` without mutation during the refusal
checks. The operator's own private channel was authorized and an existing
cross-account channel returned a redacted 403 before Start and after the
update. One authenticated Start by the same operator brought the same
operation to `succeeded / serving_verified` from published v1.7.1 to v1.7.2.

A distinct empty classic overlay2 VM restored the exact retained v1.7.1
source archive and replayed erasure. It verified nine invariants, source
roles, original TLS and proxy, private WSS, and support. The changed boot ID
and postboot checks, including S3 readiness, passed. Offsite archive upload
was unconfigured. The bounded report records the private handoff digest.
An independent rebuild from the pinned source and captured finish timestamp
reproduced the hosted case. The validator exited `2`, with two local cases
and only the four expected matrix-wide gaps.

The captured report records two proposed cells, zero added, evidence review
pending, and the full matrix incomplete. Both classic cells were accepted
after independent review and five green checks on the exact #1453 evidence
merge.

## Historical proposal — December 7, 2026 AMD64/containerd M15 old app with new helper

The hosted KVM job on exact main `f2ca17b8c4a2cbe6cbc25b7774883b958a597165`
completed the old Plan, helper upgrade, journal readback, published app update,
and independent ordinary restore with a changed-boot-ID cold boot. Artifact
`16084530458` contains 22 bounded JSON receipts. Its ZIP SHA-256 is
`6652e85e10b9b2f955c9e9cd4ea2742b2ab006f816f4cd7092d1103836356921`.
The case and report below match the hosted upload byte for byte.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47871204314/job/146810857703) ·
[Bounded artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47871204314/artifacts/16084530458)

| Hosted file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m15-old-app-new-helper-amd64-containerd-schema2.json) | `447877b033721cce222479dcc463315deaa0943ddd0e824adbc534e53f7dffab` |
| [Bounded run report](2026-12-07-m15-old-app-new-helper-amd64-containerd-run-detail.json) | `a53d6031d8c14a09a86985261ae5b3dd8b002ab1ac35bb139164eb2978124c4a` |

Published v1.6.0 with helper 0.11.0 created a reviewed v1.7.0 Plan at
`blocked / plan_reported / execution_not_available` before Start. A
separate published v1.7.2 helper upgrade installed 0.11.1 while preserving
the app and old journal. Authenticated status and helper history returned the
same old operation and record hash, and the published helper bundle and
upgrade transaction matched their receipts. A new Plan and one authenticated
Start updated the app to published v1.7.0 at `succeeded / serving_verified`.
Target private WSS delivery and support passed.

A distinct empty containerd VM restored the exact retained source archive
and replayed erasure. The source roles, nine invariants, signed HTTPS,
private WSS, and support passed. The restore boot ID changed and postboot
checks passed. The bounded upload contains the archive and private handoff
digests. Rebuilding from the pinned source and captured finish timestamp
reproduced the hosted case. The validator found one `old_app_new_helper`
case with only the four expected matrix-wide gaps.

The captured report records one proposed cell, zero added, evidence review
pending, and the full matrix incomplete. Independent review and five green
checks on the exact #1453 evidence merge accepted this containerd cell.

## Historical proposal — December 7, 2026 AMD64/classic M13 stale services

On exact main `9a6cad6176d58c4610078e65e10c50c0a0a69655`, the classic KVM
job completed the held-update, same-operation recovery, and separate restore
and cold-boot stages. After the VMs stopped, `build-schema2.py` failed with
`NameError: name 'HEX' is not defined`. GitHub recorded a failed job and the
upload step preserved 24 bounded receipts in artifact `16067997985`. Its ZIP
SHA-256 is `e3cd8ae89114878a22dcf2e273437de79a35f443479e401c91d353e4605a69a8`.
The job produced no hosted schema-2 case, final report, or validator result.
[Workflow job](https://github.com/adamgreenwell/wayfindr/actions/runs/47837583547/job/146692485667)
and [receipt archive](https://github.com/adamgreenwell/wayfindr/actions/runs/47837583547/artifacts/16067997985).

With helper 0.11.1, one Start from published v1.7.1 to v1.7.2 held at
`apply_release_intent` with `runtime_verification_failed` and `/up` returned
503. The deliberately stale target queue stopped synchronously with exit 0.
Repair restarted that same queue and verified the original Docker binary
bytes. `recover-apply` brought the same operation, request, and Plan from
held revision 18 to `serving_verified` at revision 29. The five target role
IDs, migration receipt, and archive custody matched, both holds cleared,
and the nine populated data invariants, support, private WSS, and user-session
broadcast authorization passed.

After synthetic erasure, a distinct empty AMD64/classic VM ordinarily restored
the exact v1.7.1 source archive. It verified the replayed erasure ledger,
nine invariants including remote attachments, source roles, original TLS and
proxy, private WSS, and support. The cold boot changed the restore VM's boot
ID and passed the postboot checks. The protection receipt reports offsite
archive upload as unconfigured. An independent audit checked all 24 bounded
receipts against the run, including matching migration and protective archive
identities. The receipt set contains no raw archive or key bytes or private
handoff TAR digest.

Two offline reconstructions agreed on every field except the generated report
finish timestamp and the corresponding case hash in the recovery detail. Both
applied the same matcher correction. One applied it in an isolated copy of
the exact hosted source. The correction at
`47c9311b02b54bcee2fcf93d5f9821b794ad1856` merged at
`7a76b41bbe62c328be3844e9b65aa545787237be`. The saved reconstruction's report
finish time is `2026-12-07T14:14:31Z`. [Builder fix #1436](https://github.com/adamgreenwell/wayfindr/pull/1436).

| Locally reconstructed file | SHA-256 |
| --- | --- |
| [Schema-2 case](2026-12-07-m13-stale-services-amd64-classic-schema2.json) | `a45b3d80d16a1fb4995d2e77eb10777db332d7f520cd7a25cf4bbdb29750b800` |
| [Recovery detail](2026-12-07-m13-stale-services-amd64-classic-recovery-detail.json) | `96ec383d7d4773aa750d2f974bef85b2474dcc32e4ebe1e8267e5ad039842dec` |

The local validator recognized one `stale_services` case and exited `2`
with only `image_store_matrix_unverified`, `qualification_limited`,
`reboot_unverified`, and `scenario_missing`. The matrix was **67/100** when
this case was proposed. Independent evidence review and five green checks on
the exact evidence merge accepted the cell, bringing the matrix to **68/100**.
[Evidence PR #1438](https://github.com/adamgreenwell/wayfindr/pull/1438) ·
[Merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47846441939)

The recovery detail retains its proposal-time review status.

## Historical sixty-seventh-cell proposal — December 7, 2026 AMD64/classic M10 helper restart

The fresh [classic KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47793794760)
on exact main `54b9f66885415a6ceeca753f851a1605dde2910e` completed successfully.
Its [public artifact `16048793019`](https://github.com/adamgreenwell/wayfindr/actions/runs/47793794760/artifacts/16048793019)
has ZIP SHA-256 `46cc4522f1385b001fd460049568c9a1ecb481bf8b1ff6d617ed5b9a59b4cbb3`.
The [schema-2 case](2026-12-07-m10-helper-restart-amd64-classic-schema2.json),
[bounded detail](2026-12-07-m10-helper-restart-amd64-classic-detail.json), and
[captured run report](2026-12-07-m10-helper-restart-amd64-classic-report.json)
are exact copies of the uploaded files, with SHA-256 values
`5840da6d92d66546c5374bd9fef50edf15c28f3f32293f981c39e9bb1ad8901f`,
`ec245b080a52a3cf06bd4809f14cab509f9e57cdad75e32518d39c4cfbb2cb1d`, and
`30bbb6b3c60d1b0f56c1ca25d96a599083b734936637753f98f557fc97927843`.
Rebuilding the case from its bounded receipts reproduced every field except
the generated finish timestamp; using the original timestamp reproduced the
uploaded bytes and report hash. The detail reproduced byte for byte.

Three distinct helper 0.11.1 operations exercised preparation reconciliation,
protected pre-migration recovery to the unchanged source, and a real migration
one-off interruption followed by explicit recovery to the published target.
The exact exited assessment and backup one-offs were removed without changing
the five source roles. The migration one-off ran once, its original Docker
binary was restored, and the archive stayed in custody. The source verified
the nine populated invariants, HTTPS, private WSS, and support. After synthetic
erasure, a distinct empty classic VM ordinarily restored the exact archive,
verified the source invariants, five roles, original TLS, private WSS, and
support, then passed a changed-boot-ID cold-boot check with Caddy and S3 ready.
The local case issues are empty.

The target had no pending DDL; browser broadcast authorization and non-author
human acceptance remain open. The immutable run report retains
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. At this proposal checkpoint, independent
evidence review and five green checks on its evidence PR's exact merged-main
commit were still required, and the accepted matrix was **66/100**. Those gates
passed for [#1422](https://github.com/adamgreenwell/wayfindr/pull/1422)
and its [merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47799745607),
so this classic cell brought the accepted matrix to **67/100** at that time.
Managed updates remain **unqualified for production**.

## Historical 65-cell proposal — December 7, 2026 AMD64/containerd M10 helper restart

The [native KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47772821555)
used exact main `385646ad22881df6eec075d0b0097c64041454f2`. Only its
containerd job produced this case. The classic job stopped at Plan with
`metadata_rate_limited` before Start and contributes no case. Public artifact
[`16039866566`](https://github.com/adamgreenwell/wayfindr/actions/runs/47772821555/artifacts/16039866566)
has ZIP SHA-256 `27152f64e7b1ac15776c2e0e280a9526372f307618fedeb6a4fbe4d7fab3eb7b`.
The committed [schema-2 case](2026-12-07-m10-helper-restart-amd64-containerd-schema2.json),
[bounded detail](2026-12-07-m10-helper-restart-amd64-containerd-detail.json),
and [run report](2026-12-07-m10-helper-restart-amd64-containerd-report.json)
are byte-for-byte copies of the uploaded files, with respective SHA-256 values
`8ef7295bbcb5eb3f909980416b8e912121dfd45cb8646b571b4b4897bd4e0d71`,
`ca70a8b92a264fa524b15fe6f79c57d9d4d8982d149d1a1886c5eef2d6c7f451`,
and `8a46e7b6579799fb059fa608443471ae228f7f3fef58ab70ea57c88e9ac78515`.
Rebuilding the case from the artifact's bounded receipts matched every field
except the generated finish timestamp; the detail matched exactly.

Three distinct operations interrupted helper 0.11.1 at preparation, protected
pre-migration, and the real migration one-off. Each changed executor generation
while retaining its operation identity. Explicit reconciliation blocked the
unmutated preparation, explicit recovery returned the protected pre-migration
operation to the unchanged `v1.7.1` source, and explicit recovery completed the
migration operation on pinned published `v1.7.2`. The exact exited assessment
and backup one-offs were removed before the next Plan; the migration one-off
exited once without restart or duplicate migration. The source archive stayed
in custody throughout the migration recovery.

After a synthetic erasure, a separate fresh, empty containerd VM ordinarily
restored that exact source archive, SHA-256
`93232780d1f4855b9d9decba461fa8ac3388aaf2ac0e5e308ff2210d87499fe6`.
The source and restore machine IDs differ; the restore boot ID changed after
reboot. Before reboot, the restored source passed nine source-matched
invariants, five source roles, original TLS, private WSS, and support. The
postboot check separately verified five running roles, Caddy, S3 readiness,
HTTPS with the original TLS leaf, and all nine invariants. The local
`helper_restart` validator issues are empty. The full validator remains
unqualified for missing matrix coverage and a separate `vm_reboot` case.

The published target had no pending DDL, so the migration checkpoint covers
durable intent and the command boundary, not an interrupted DDL statement.
Browser session broadcast authorization and independent non-author human
acceptance remain open. The captured report keeps
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. At this proposal checkpoint, independent review
and five green checks on this evidence PR's exact merged-main commit were still
required, and the accepted matrix was **65/100**. Those gates passed for
[#1406](https://github.com/adamgreenwell/wayfindr/pull/1406) and its
[merged-main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47779663917),
so this containerd cell is included in the **66/100** current checkpoint above.
The classic M10 cell remains absent, and managed updates remain **unqualified
for production**. Private handoff, credentials, and VM disks stay outside this
repo.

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
The previous 46 counted both distinct ARM64/containerd M14 cells,
`authorization` and `protocol_boundary`,
in the [merged two-scenario report](2026-12-05-m14-authorization-protocol-arm64-containerd-schema2.json).
[PR #1280](https://github.com/adamgreenwell/wayfindr/pull/1280) and its
[five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47529361209)
accepted those cells. [PR #1314](https://github.com/adamgreenwell/wayfindr/pull/1314)
added the two AMD64 M02 cases below. Their
[KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47635099049)
and separate [five green merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47638158123)
passed. Independent review matched each uploaded schema-2 case and bounded
detail report to the committed bytes. Older numbered sections preserve their
dated count claims.

The six accepted AMD64 M01/M02 cells were rechecked after [PR #1352](https://github.com/adamgreenwell/wayfindr/pull/1352)
made destination handoff-checker failures fatal. On exact main
`bf2c39d6ccb8163ba2fcf980d25c57284805e19e`, fresh source and distinct
restore VMs passed M01 stable patch
([classic, attempt 2](https://github.com/adamgreenwell/wayfindr/actions/runs/47706945676/attempts/2),
[containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47706953210)),
M01 stable minor
([classic](https://github.com/adamgreenwell/wayfindr/actions/runs/47706958435),
[containerd](https://github.com/adamgreenwell/wayfindr/actions/runs/47706964482)),
and M02 skipped span
([both stores](https://github.com/adamgreenwell/wayfindr/actions/runs/47706970307)).
Independent review matched each bounded report to its schema-2 case hash and
verified explicit `handoff_check`, archive restore, nine data invariants,
roles, TLS, private WebSocket, support, and postboot checks. The
[first patch/classic attempt](https://github.com/adamgreenwell/wayfindr/actions/runs/47706945676/attempts/1)
failed before restore at Plan; its cause is not visible in bounded output.
Attempt 2 passed. These six rechecks add no cells to the **48/100** pre-M03
baseline, and managed updates remain unqualified for production. The
[qualification plan](../../managed-update-qualification.md) and
[issue #1115 record](https://github.com/adamgreenwell/wayfindr/issues/1115#issuecomment-7465992996)
retain the evidence boundary.

## December 6, 2026: AMD64 M13 broken realtime recovery — proposed, count unchanged

The two successful `broken_realtime` jobs in the
[six-case KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47733440038)
used pinned main `14ac7a769059874b220334484e3b9da26a4f5e80`. That commit's
[separate main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47732508539)
must pass before either proposed cell can be accepted. This PR records exact
uploaded bytes for independent review; the generated reports keep
`evidence_review_pending: true`, `managed_update_cases_added: 0`, and
`full_matrix_complete: false`. This PR changes no accepted count; the M08
classic case below has its own gate.

| Cell and bounded receipts | Artifact ZIP SHA-256 | Schema-2 SHA-256 | Run detail SHA-256 | Recovery detail SHA-256 |
| --- | --- | --- | --- | --- |
| [Classic case](2026-12-06-m13-broken-realtime-amd64-classic-schema2.json), [run detail](2026-12-06-m13-broken-realtime-amd64-classic-run-detail.json), [recovery detail](2026-12-06-m13-broken-realtime-amd64-classic-recovery-detail.json); artifact `16023541038` | `3c0a8b126cfb9c586378d7ea898013259f2ce8a854a10b980f51e3769f28c0d6` | `84f7d0c363104393927d660a2362629f19d43b93e25e038ada536a00810b5771` | `96554c0abd660fee55fc8d3d318605086070e2d3d60bb6d43d84e39df35cc552` | `4c08ba240be89b2bc8e19e33f3e2e9a2710ce697e6f951097116b0c225d6ff2b` |
| [Containerd case](2026-12-06-m13-broken-realtime-amd64-containerd-schema2.json), [run detail](2026-12-06-m13-broken-realtime-amd64-containerd-run-detail.json), [recovery detail](2026-12-06-m13-broken-realtime-amd64-containerd-recovery-detail.json); artifact `16024115364` | `a843c03673b977ca091e27837ba6e667a429b919acf9cfc265bbdb81e1ea19b7` | `8ef04cb9eb8a901fe4cc105a6bf477c78e88e2e0ee34b5a380c5506193713c96` | `7b483d9e080876726071d347368c872f8327e18a7c75c9834c0a065d343a3764` | `63447021bd8c309101fbb2abffa0e50ef945d8011972f40fdcf495e779e474f9` |

Independent reconstruction from each artifact's public receipts matched its
schema-2 and recovery detail JSON apart from the generated finish timestamp.
Each held operation retained its archive and migration receipt, refused the
broken realtime route, then recovered the same operation after the original
proxy configuration was restored. Five target roles, nine source-matched data
invariants, authenticated private WSS, and user-session broadcast
authorization passed. The exact retained source archive was ordinarily
restored on a distinct empty VM, then cold booted with a changed boot ID;
the nine invariants, WSS, and support checks passed again. Both local case
issue lists are empty. The full updater validator exits `2` for incomplete
matrix coverage. Private handoffs, full logs, and VM disks remain outside
the repository. The two stale-service jobs in the same run failed at the
held probe before public artifacts and are excluded from this proposal.

## December 6, 2026: AMD64 M13 broken origin recovery — proposed, count unchanged

The two successful `broken_origin` jobs in the
[six-case KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47733440038)
used pinned main `14ac7a769059874b220334484e3b9da26a4f5e80`. That commit's
[separate main CI](https://github.com/adamgreenwell/wayfindr/actions/runs/47732508539)
and this evidence change's own main CI must be green before either cell can be
accepted. The generated reports retain `evidence_review_pending: true`,
`managed_update_cases_added: 0`, and `full_matrix_complete: false`. This PR
changes no accepted count. The two realtime cells are proposed separately in
[PR #1380](https://github.com/adamgreenwell/wayfindr/pull/1380).

| Cell and bounded receipts | Artifact ZIP SHA-256 | Schema-2 SHA-256 | Run detail SHA-256 | Recovery detail SHA-256 |
| --- | --- | --- | --- | --- |
| [Classic case](2026-12-06-m13-broken-origin-amd64-classic-schema2.json), [run detail](2026-12-06-m13-broken-origin-amd64-classic-run-detail.json), [recovery detail](2026-12-06-m13-broken-origin-amd64-classic-recovery-detail.json); artifact `16023781248` | `5e8622a29c111bd3b6b6c8c712189dccdf18fb1a5ddea1f95dce3451cbecda06` | `c2e6f9b6d04087a0caa0cca8cbce379e60836e271e8c67a93cfb0f429c53219a` | `4a3cfce0f368fa01f87a00937800850caa6d0f8e359b0917b90adb3007f9c271` | `7cf8c96bd1cf8398391ab5d6007359eab029dc0497e9182d40afed34eb3fc9b5` |
| [Containerd case](2026-12-06-m13-broken-origin-amd64-containerd-schema2.json), [run detail](2026-12-06-m13-broken-origin-amd64-containerd-run-detail.json), [recovery detail](2026-12-06-m13-broken-origin-amd64-containerd-recovery-detail.json); artifact `16024325330` | `9b8c67ae6fee89ddfc05d1fce3d121a28424c1d9f87a69d8071dc65eeec271a9` | `30c8b42f4b878a2a81e6855460a5c7e838a243a20814002d893eb52bf04bcfde` | `bb90e967f5482fb028a23f180f3f14c7853eab78bca319c119e53f3d6d21447f` | `c3f31f186bf02a146bd6939ce783326faaf737a44547a7bc50963de9be1831e7` |

Independent reconstruction from each artifact's public receipts matched its
schema-2 and recovery detail JSON apart from the generated finish timestamp.
The held source returned a cached signed `/up` response without the required
proof while normal `/up` remained in maintenance. Restoring the original
proxy configuration allowed explicit recovery of the same operation, with
unchanged archive custody and migration receipt. Five target roles, nine
source-matched data invariants, authenticated private WSS, and user-session
broadcast authorization passed. Each exact retained source archive was then
ordinarily restored on a distinct empty VM, followed by a cold boot with a
changed boot ID. Nine invariants, WSS, and support checks passed after boot.
Both local case issue lists are empty. The full updater validator exits `2`
for unrelated matrix gaps. Private handoffs, full logs, and VM disks remain
outside the repository. Both stale-service jobs in the same run failed at
the held probe before public artifacts and are excluded from this proposal.

## December 6, 2026: AMD64/classic M08 long jobs — proposed fifty-fifth of 100

The [successful KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47723839673)
used pinned main `f75fc1a29efcc160db6f6818e9e905511bb4ca0f`, whose
[five main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47722516205)
passed. Public artifact `16018617950` has ZIP digest
`sha256:bf6ada48339f088075d352370970bc9df2e27f67d19bbafce264a7ec3e4a37b1`.
The [exact schema-2 case](2026-12-06-m08-long-jobs-amd64-classic-schema2.json)
has SHA-256 `b061acb476d179319bccbc49a6e0a65734bb921b2793ca3dae592b564339ef24`;
its [bounded detail report](2026-12-06-m08-long-jobs-amd64-classic-detail.json)
has SHA-256 `41a36321e0e225e988af6fbfef774b72ceb4fc33d6460f430b03f9e4110f6c91`.
Both committed files match the uploaded bytes. The generated report retains
`evidence_review_pending: true` and `managed_update_cases_added: 0` until
separate review, merge, and green main CI.

One 200-second PostgreSQL writer stayed active beyond the 120-second drain
deadline. Maintenance held, backup exited 79 without an archive or migration,
and explicit recovery restored the five source roles after the writer committed.
A second 70-second writer remained active after drain, then committed before
the reviewed update completed at `succeeded / serving_verified`. Both rows
were verified. The exact retained archive was ordinarily restored on a distinct
empty VM; all nine source-matched invariants, original keys and TLS/proxy,
five source roles, private WSS, support, and post-erasure state passed. A cold
boot changed the restore boot ID and passed S3 readiness and all nine checks.
The M08 receipt validator passed and the updater case has zero local issues.
The full updater validator exits `2` for incomplete matrix coverage. Private
handoffs and VM disks stay outside the repository. The
[containerd replay](https://github.com/adamgreenwell/wayfindr/actions/runs/47723848237)
failed before producing an accepted case; it is not counted.

## December 6, 2026: AMD64 M09 and M11 — fifty-first through fifty-fourth of 100

Four successful GitHub-hosted KVM jobs on pinned main
`149328d5d4209f487d193bd5bae79d35c95b03fc` covered both AMD64 image
stores. Each case used fresh Ubuntu 24.04 source and distinct restore VMs with
Docker 29.1.3 and Compose 5.8.1. The public schema-2 cases and bounded reports
below are exact uploaded bytes; each report's `schema2_sha256` matches its
case, and all four local scenario issue lists are empty.

| Cell | Run and artifact | Case SHA-256 | Report SHA-256 |
| --- | --- | --- | --- |
| [M09 classic case](2026-12-06-m09-browser-network-loss-amd64-classic-schema2.json) and [report](2026-12-06-m09-browser-network-loss-amd64-classic-detail.json) | [47718706275](https://github.com/adamgreenwell/wayfindr/actions/runs/47718706275), `16017033045` | `a22979691496306e82cc68a6e3c244e4e23f8b229450f3bde3fb85c82af286c9` | `1fbd8f8b6f413212642913b0d6ee72b6dfdce19eb69fed022f5ffbf5855073bd` |
| [M09 containerd case](2026-12-06-m09-browser-network-loss-amd64-containerd-schema2.json) and [report](2026-12-06-m09-browser-network-loss-amd64-containerd-detail.json) | [47718706275](https://github.com/adamgreenwell/wayfindr/actions/runs/47718706275), `16015909681` | `f012f82cbcd214176d729964d4dd68ba461bdd90239125e22dc4a4a1b3f67a1f` | `6cc41d0632162ae16af7ff74ccd2ce89205eba9c3dc3cbe7bedebdd655d5415c` |
| [M11 classic case](2026-12-06-m11-vm-reboot-amd64-classic-schema2.json) and [report](2026-12-06-m11-vm-reboot-amd64-classic-detail.json) | [47718720256](https://github.com/adamgreenwell/wayfindr/actions/runs/47718720256), `16017441036` | `393f949c2989a7a8995a8ef98745be6f0867dd527c862fbab7694631dcedaf6c` | `3ad64d8b947b9930f7025b7e3d1f2d198d380f3be70c48efe7f18c394e20b79f` |
| [M11 containerd case](2026-12-06-m11-vm-reboot-amd64-containerd-schema2.json) and [report](2026-12-06-m11-vm-reboot-amd64-containerd-detail.json) | [47718725921](https://github.com/adamgreenwell/wayfindr/actions/runs/47718725921), `16017890638` | `ca6a00eecf0ed537695511d58a3ceda552e8eac748eade1fa3a45be4420652ef` | `62b22c293e6e7ff5e9861835b8ce673680d0b32d77f2827bf14d52e22559dd72` |

The GitHub ZIP digests, in that row order, are
`sha256:21b6cb64b7f4d76062f26616e0a012a90045fd295a3e8fc574587cb96ea7b8e4`,
`sha256:ebc48ef638005cb709b1e5bacd1e2a13efa19f974a28ff32870108e909bfe5cb`,
`sha256:2870d1af16ff8ace43381116a8740d9fe6f509f4fcf0518405008408c462baf3`,
and `sha256:a36a3e0723a6acebb9cc53d4d9a25d9e931ee19ba4a1954badc100f14a8e8022`.

For M09, one reviewed Start was accepted before the client reset its
connection without reading a response. The host continued the same run.
Fresh login recovered that operation, Plan, Start identity, and progress by
read-only console, status, events, and history calls; it sent zero reconnect
mutations. Both published `v1.7.0` to `v1.7.1` updates succeeded with one
start, backup, and migration intent each. Five fresh target roles, nine data
checks, signed HTTPS, private WSS, and support passed.

For M11, the enrolled helper was upgraded while idle from 0.11.0 to 0.11.1.
The actual source guest rebooted at `restarting / target_restart_intent` after
verified migration and before target creation. Its boot ID changed while
Docker, updater systemd, archive custody, and maintenance holds persisted.
Automatic resume was refused; an explicit `recover-apply` completed the same
published `v1.7.1` to `v1.7.2` operation. Target roles, origin, private WSS,
support, and nine data checks passed.

Each case also ordinarily restored its exact retained source archive on a
distinct fresh VM, replayed the post-archive erasure, and verified nine
source-matched invariants, both attachment stores, five source roles, original
TLS/proxy identity, private WSS, and support. All four restore VMs cold booted
and passed S3 readiness and the invariant check again. The full validator
still exits `2` for incomplete matrix coverage. The immutable generated
reports retain `evidence_review_pending: true`; this separate artifact review
does not replace independent non-author human acceptance. Private handoffs,
credentials, full logs, and VM disks stay outside the repository. The
[qualification plan](../../managed-update-qualification.md) keeps the wider
matrix and production boundary explicit.

## December 6, 2026: AMD64/containerd recorded identity conflict — fiftieth of 100

The [two-store GitHub-hosted KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47709199798)
used separate fresh Ubuntu 24.04 AMD64 source and restore guests with Docker
29.1.3, Compose 5.8.1, and the containerd image store. The source ran the
published `v1.7.1` image and helper 0.11.1. A controlled recorded-commit
conflict made the published `v1.7.2` Plan return `identity_conflict` with
`source_state_identity_mismatch` and `release_identity_conflict`. The helper
blocked at `plan_reported` with `identity_unverified` before mutation;
authenticated Review and Start both refused with `409 / plan_not_ready`.
The five original roles, signed HTTPS, private WSS, support flow, and nine
populated synthetic invariants remained intact.

After that refusal, an **ordinary manual backup**, not a managed protection
archive, was checked locally and offsite. A post-archive visitor erasure was
replayed on a distinct empty restore guest. The private handoff passed its
destination-side checker; the Caddy archive kept the expected hash after
stop and removal and immediately before extraction. Original keys, the source
archive, both attachment stores, nine post-erasure invariants, original TLS/proxy identity,
five source roles, signed HTTPS, private WSS, and support passed. A cold boot
changed the restore boot ID and passed S3 readiness and the one-shot invariant
verification. The public [schema-2 case](2026-12-06-m03-legacy-identity-amd64-containerd-schema2.json)
and [bounded detail](2026-12-06-m03-legacy-identity-amd64-containerd-detail.json)
bind the distinct guests, published image identities, and restore. The case
SHA-256 is `c9e609bd77a7305006961223442e38828b16e12bc0b5cb2205c4fe5f645300cf`;
the detail SHA-256 is `7cca2f74319d8293f14bd2bf4606a8d528f5c23f0d137097db8d0911f302a6dc`.
Uploaded public artifact `16013652408` has digest
`sha256:fd817d0e262fbc11da28490f44268b27dcf86cc56ac573d4dcb814468e9d6b0c`.

The local `legacy_identity` case has zero issues. The full validator exits `2`
for remaining matrix cells; independent non-author acceptance remains open.
This proves an **unverified recorded source identity**, not a genuinely old
unsupported running image. [PR #1353](https://github.com/adamgreenwell/wayfindr/pull/1353)
repaired the destination archive-root check, and its separate
[five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47707194730)
passed before this VM run. [PR #1355](https://github.com/adamgreenwell/wayfindr/pull/1355)
and its [five green merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47719151910)
accepted this cell.

## December 6, 2026: AMD64/classic recorded identity conflict — forty-ninth of 100

The same [KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47709199798)
used distinct fresh AMD64/classic `overlay2` source and restore guests. A
controlled recorded-commit conflict against the running published `v1.7.1`
image made the `v1.7.2` Plan report `identity_conflict`; the helper blocked at
`plan_reported / identity_unverified` without mutation, and Review and Start
both refused. The source retained all five roles, signed HTTPS, private WSS,
support, and nine populated invariants.

An ordinary manual backup after refusal passed exact offsite byte checks. A
post-archive erasure was replayed on the independent restore guest. Its
destination handoff check and Caddy archive hash custody passed before the
original keys and source archive were restored without force. Nine surviving
invariants, both attachment stores, five source roles, TLS/proxy identity,
signed HTTPS, private WSS, and support passed. A cold boot changed the restore
boot ID and retained the checks after S3 readiness. The public
[schema-2 case](2026-12-06-m03-legacy-identity-amd64-classic-schema2.json)
and [bounded detail](2026-12-06-m03-legacy-identity-amd64-classic-detail.json)
record the source and restore identities. The case SHA-256 is
`b45bf12b5fb041664edb58ed622c9673dd2ffa94abf218f5f7bd1e9b5b578039`;
the detail SHA-256 is `d4a18f25febbac74ae9280522d45510d6cde296b0c6d4efc705c956eb0b145b5`.
Uploaded public artifact `16011569964` has digest
`sha256:a70cd3f2118df19f14fa359721b5ef24e6bc83844337b05ee44b6f764436ee56`.

The local M03 case has zero issues. The full matrix remains unqualified and
independent non-author acceptance remains open. This is a recorded-identity
conflict, not an unsupported old running image.
[PR #1355](https://github.com/adamgreenwell/wayfindr/pull/1355) and its
[five green merged-main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47719151910)
accepted this cell.

## December 6, 2026: AMD64/containerd published skipped span — forty-eighth of 100

A [GitHub-hosted AMD64 KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47635099049)
used separate fresh Ubuntu 24.04 source and restore guests with Docker 29.1.3,
Compose 5.8.1, and the containerd image store. The source installed published
`v1.7.0`, verified the skipped published `v1.7.1` artifact, and upgraded its
idle enrolled helper from 0.11.0 to 0.11.1 through the supported `v1.7.2`
distribution. One authenticated Plan and Start advanced directly to published
`v1.7.2` at `succeeded / serving_verified`. The source, skipped, and target OCI
chains, five target roles, signed HTTPS, private WSS, support loop, and nine
populated invariants passed.

After a post-archive visitor erasure, a hash-checked private handoff restored
the `v1.7.0` archive on the distinct empty guest without force. Both attachment
stores, the latest erasure replay, nine post-erasure invariants, original
TLS/proxy identity, five source roles, signed HTTPS, private WSS, and support
passed. A cold boot changed the restore boot ID; S3 readiness and a one-shot
invariant verification passed again. The public [schema-2 case](2026-12-06-m02-skipped-span-amd64-containerd-schema2.json)
and [bounded run detail](2026-12-06-m02-skipped-span-amd64-containerd-detail.json)
bind the actual platform descriptors and independent restore. The case SHA-256
is `c57340b41942e49446cd2a362de6e11168613f75b630425262ffe2246bfefbc1`.

The M02 case has zero local issues. The full validator exits `2` for the
remaining scenarios and platform/store cells. This is an accepted bounded M02
AMD64 cell; managed updates remain unqualified for production.

## December 6, 2026: AMD64/classic published skipped span — forty-seventh of 100

The same [GitHub-hosted KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47635099049)
used independent fresh AMD64/classic `overlay2` guests. Published `v1.7.0`,
skipped `v1.7.1`, and target `v1.7.2` artifacts were verified. The source
upgraded its idle helper from 0.11.0 to 0.11.1, then one authenticated Plan
and Start reached the `v1.7.2` target at `succeeded / serving_verified`. Five
target roles, signed HTTPS, private WSS, support, and nine populated
invariants passed.

An ordinary independent restore from the private hash-checked handoff replayed
the post-archive erasure and verified both attachment stores, nine surviving
invariants, original TLS/proxy identity, five source roles, signed HTTPS,
private WSS, and support. A cold boot changed the restore boot ID and retained
those checks after S3 readiness. The public [schema-2 case](2026-12-06-m02-skipped-span-amd64-classic-schema2.json)
and [bounded run detail](2026-12-06-m02-skipped-span-amd64-classic-detail.json)
record the source and restore identities. The case SHA-256 is
`dcc6f1902cf3e2483fb184f1556edb4410633dfd2169febe9fe3839330dadea3`.

The M02 case has zero local issues. The full validator exits `2` for the
remaining scenarios and platform/store cells. This is an accepted bounded M02
AMD64 cell; independent non-author acceptance remains open.

## December 6, 2026: AMD64/containerd published stable minor — forty-fifth of 100

A [GitHub-hosted AMD64 KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47628601706)
used separate, fresh Ubuntu 24.04 source and restore guests with Docker 29.1.3,
Compose 5.8.1, and the containerd image store. The source installed published
`v1.6.0` and its official helper 0.11.0. One authenticated Plan and Start
reached published `v1.7.0` at `succeeded / serving_verified`; the five target
roles used its verified AMD64 containerd descriptor. Signed HTTPS, private
WSS, the support loop, and nine populated invariants passed.

After a post-archive visitor erasure, the hash-checked private handoff was
ordinarily restored on the distinct empty guest. All nine post-erasure
invariants, both attachment stores, five source roles, original TLS/proxy
identity, signed HTTPS, private WSS, and support passed. A cold boot changed
the restore boot ID. Its read-only S3 readiness probe and one-shot invariant
verifier passed; the original signed origin and five roles remained healthy.
The public [schema-2 case](2026-12-06-m01-stable-minor-amd64-containerd-schema2.json)
and [bounded run detail](2026-12-06-m01-stable-minor-amd64-containerd-detail.json)
bind the release identities and independent restore. The case SHA-256 is
`6ecb4a3171ad9ab8c844fda9b184b48cce1a71fbcde2b3275e3445f7d9c2f030`.

The M01 case has zero local issues. The full validator exits `2` for the
remaining scenarios and platform/store cells. This adds one bounded cell,
bringing the proposed accepted matrix to **45/100** pending merged-main CI.
Managed updates remain unqualified for production.

## December 6, 2026: AMD64/classic published stable minor — forty-fourth of 100

A [GitHub-hosted AMD64 KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47621470513)
used separate, fresh Ubuntu 24.04 source and restore guests with Docker 29.1.3,
Compose 5.8.1, and classic `overlay2`. The source installed published `v1.6.0`
and its official helper 0.11.0. One authenticated Plan and Start reached the
published `v1.7.0` target at `succeeded / serving_verified`. All five target
roles used the verified AMD64 image. Signed HTTPS and authenticated private
WSS passed.

Nine populated synthetic invariants passed before and after the update. A
visitor was erased after the protective archive, and its tombstone was
observed. A private, hash-checked handoff restored the `v1.6.0` source on
the independent guest. Nine post-erasure invariants, both attachment stores,
five running roles, original TLS/proxy identity, HTTPS, private WSS, and the
support loop passed. A cold boot changed the restore guest's boot ID; nine
invariants, services, and the original signed origin passed again. The public
[schema-2 case](2026-12-06-m01-stable-minor-amd64-classic-schema2.json) and
[bounded run detail](2026-12-06-m01-stable-minor-amd64-classic-detail.json)
bind the release images, independent restore, and post-restart checks. The
case SHA-256 is `3db3eba7f12fb060940176563bed37a08f9ec5e21c245f23fc7f7cdc2cd40fb4`.

The M01 case has zero local issues. The full validator exits `2` for the
remaining scenarios and platform/store cells. [PR #1309](https://github.com/adamgreenwell/wayfindr/pull/1309)
merged at `e7acbe680fb0923c77b35c2577e7e687576352c7`, and
[all five separate main CI checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47623857816)
passed. This accepts one bounded cell, bringing the matrix to **44/100**.
Browser-session broadcast authorization and managed-update reboot remain
separate gates. Managed updates remain unqualified for production.

## December 6, 2026: AMD64/containerd published stable patch — forty-third of 100

A [GitHub-hosted AMD64 KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47613531978)
used distinct, fresh Ubuntu 24.04 source and restore guests with Docker 29.1.3,
Compose 5.8.1, and the containerd image store. The source installed published
`v1.7.0` with official helper 0.11.0. One authenticated Plan and Start reached
published `v1.7.1` at `succeeded / serving_verified`; all five target roles
used the pinned containerd image descriptor. Signed HTTPS and authenticated
private WSS passed.

All nine populated synthetic invariants passed before and after the update.
After the protective archive, one visitor was erased and its tombstone was
observed. A private, hash-checked handoff restored the source release on the
independent guest. Nine post-erasure invariants, both attachment stores, five
running roles, original TLS/proxy identity, HTTPS, and private WSS passed. A
cold boot changed the restore guest's boot ID; the nine invariants, runtime
services, and signed origin passed again. The public [schema-2
case](2026-12-06-m01-stable-patch-amd64-containerd-schema2.json) and [bounded
run detail](2026-12-06-m01-stable-patch-amd64-containerd-detail.json) bind the
published images, independent restore, and post-restart checks. The case
SHA-256 is `c906d26db01efe0fd9d57a36b873d8af12f8a3a989dcc1ae5dc8a21c623ced67`.

The M01 case has zero local issues. The full validator still exits `2` for
the remaining scenarios and platform/store cells. This adds one bounded cell,
bringing the proposed accepted matrix to **43/100** after this evidence change
passes main CI. Managed updates remain unqualified for production.

## December 6, 2026: AMD64/classic published stable patch — forty-second of 100

A [GitHub-hosted AMD64 KVM run](https://github.com/adamgreenwell/wayfindr/actions/runs/47607123570)
used two distinct, fresh Ubuntu 24.04 guests with Docker 29.1.3, Compose
5.8.1, and the classic `overlay2` image store. The source installed published
`v1.7.0` and its official helper 0.11.0. One authenticated operator Plan and
Start advanced to published `v1.7.1`, ending at `succeeded / serving_verified`
with the five application roles on the verified target image. Signed HTTPS
and the authenticated private WSS support loop passed.

Nine populated synthetic invariants passed before and after the update. After
the protective archive, the selected visitor was erased and its tombstone was
observed. A private, hash-checked handoff restored the original `v1.7.0`
application and data on a different VM; all nine invariants, both attachment
stores, five application roles, original TLS/proxy identity, HTTPS, and private
WSS passed. The restore guest then cold-booted with a new boot ID and passed
the same nine-invariant, service, and TLS checks. The public [schema-2
case](2026-12-06-m01-stable-patch-amd64-classic-schema2.json) and [bounded
run detail](2026-12-06-m01-stable-patch-amd64-classic-detail.json) bind the
source, target, archive, distinct guests, and post-restart receipt. The case
SHA-256 is `f01d7e29369ac6de9e3a386410954d02a24b87aba5ca73d0ca074b2cbf50af00`.

The M01 case has zero local issues. The full validator still exits `2` for
the remaining matrix and scenarios. This adds one accepted cell, bringing the
matrix to **42/100**; managed updates remain unqualified for production.

## December 5, 2026: ARM64/classic unsupported ownership — forty-first of 100

Fresh, mount-free Ubuntu ARM64 guests ran Docker 29.1.3 with the classic
`overlay2` image store. Manual Compose, a clean public source build, and
Portainer CE 2.39.0 each owned a separate `v1.7.1` installation. Each
read-only plan and authenticated operator Plan refused managed execution,
preserved the host snapshot, and provided the owner-specific manual path.
The source build reported `identity_unknown`, as its `1.7.1-dev` version cannot
establish a published release identity. Its baked public commit was checked
separately. The host-PHP proof from the ARM64/containerd M04 case is reused
here: that owner has no Docker installation or image store, and its independent
restore and cold-boot checks were already recorded. No extra host-PHP VM run is
claimed for this classic-store case.

Each Docker owner preserved nine populated synthetic invariants through the
refusals, made an ordinary local/remote-matched backup, erased the selected
visitor, and restored on a distinct VM. The nine post-erasure invariants,
original TLS and proxy identity, seven services, both S3 stores, signed HTTPS,
and authenticated private WSS passed after a cold boot. The fresh Portainer
restore needed its empty database password aligned with the sealed source
configuration before the stack could finish reconciling. Portainer then
reported the active restored stack; the published archive restore and all
subsequent checks succeeded. The [schema-2 M04 report](2026-12-05-m04-ownership-arm64-classic-schema2.json)
has zero local M04 issues. The full validator still exits `2` for missing
matrix coverage. [PR #1288](https://github.com/adamgreenwell/wayfindr/pull/1288)
and its [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47561681033)
bring the accepted count to **41/100**. Managed updates remain unqualified
for production.

## December 5, 2026: ARM64 unsupported ownership — fortieth of 100

Four separate fresh, mount-free Ubuntu ARM64 guests used public `v1.7.1`
source. Three used Docker 29.1.3 with its containerd image store: one deployed
the exact published image through manual Compose, a second built a local
image from the clean checkout using the documented source overlay, and a third
used Portainer CE 2.39.0 to create and own a Docker Standalone stack from the
exact published image. Portainer's API read back that stack. The fourth ran
host PHP-FPM 8.4 with PostgreSQL, Redis, and Caddy, with Docker absent.
The Docker installations served signed HTTPS `/up` with seven runtime
services running; the host-PHP site also served signed HTTPS after its
migrations. The source build's baked commit was verified in the running web
process and survived a cold restart.

Read-only `v1.7.2` plans reported the respective external-Docker,
source-build, deployment-platform, and host-PHP owners. All four refused
managed eligibility and execution, kept the helper unenrolled, and gave
matching manual guidance.
After normal synthetic operator setup and sign-in, each authenticated Plan
also refused with HTTP `503 installation_ineligible` before helper dispatch.
Each planner and operator before/after host snapshot matched, with updater
paths absent.

The [bounded observation](2026-12-05-m04-ownership-arm64-observation.json)
records the public facts and private receipt-archive hashes. All four owners
passed populated-data, backup, erasure, and independent-restore checks on
ARM64. The source build's `1.7.1-dev` version does not establish a release
identity, though its public checkout and baked commit were checked separately.
The [schema-2 M04 report](2026-12-05-m04-ownership-arm64-containerd-schema2.json)
has zero local M04 issues under the owner-specific validator contract. It
records the helper-free refusal and host-PHP Docker absence without a fabricated
operation. The public source/target chain comes from the earlier M02 report;
unsupported owners did not pull or apply the target. [PR #1286](https://github.com/adamgreenwell/wayfindr/pull/1286)
and its [main CI run](https://github.com/adamgreenwell/wayfindr/actions/runs/47553692586)
bring the accepted matrix to **40/100**. The other three M04 lanes
and the full matrix remain open; managed updates are unqualified for production.

## December 5, 2026: ARM64/containerd skipped patch — thirty-ninth of 100

A fresh published `v1.7.0` source used Docker's containerd image store,
populated synthetic data, separate attachment and backup S3, and nine verified
invariants. The official 0.11.0 helper was enrolled and normally upgraded
while idle to the published 0.11.1 bundle. The source, skipped `v1.7.1`
intermediate, and direct `v1.7.2` target each had a fresh pinned ARM64 image
pull and verified published source files. One authenticated, reviewed Plan for
that direct span was followed by one Start. The operation reached `succeeded /
serving_verified` revision 23 with a complete migration receipt, five fresh
target roles, signed origin, private WSS, support flow, user-session broadcast
authorization with guest refusal, and nine unchanged invariants.

After synthetic visitor erasure, a distinct fresh VM validated all 15 private
handoff file hashes and ordinarily restored the `v1.7.0` source archive
without force. It rehydrated remote attachment bytes, replayed erasure, and
passed nine source-matched invariants, original TLS, five pinned source roles,
support, and private WSS before and after a cold boot. The
[schema-2 report](2026-12-05-m02-skipped-span-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m02-skipped-span-arm64-containerd-detail.json)
have zero local `skipped_span` validator issues. [PR #1281](https://github.com/adamgreenwell/wayfindr/pull/1281)
and its [five-check main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47532280624)
bring the accepted matrix to **39/100**. The `major_actions`
and `below_floor` cases still lack qualifying published managed-image spans.
Visual browser acceptance and independent non-author human acceptance remain
open. Managed updates remain unqualified for production; private receipts,
credentials, handoff, and VM disks stay outside this repo.

## December 5, 2026: ARM64/containerd authorization and protocol boundary — thirty-seventh and thirty-eighth of 100

A fresh published `v1.7.1` source on Docker's containerd image store ran
helper 0.11.1 with populated synthetic data, separate attachment and backup
S3, five pinned roles, signed HTTPS, private WSS, and nine verified invariants.
One reviewed Plan remained `blocked / plan_reported` at revision 4 before Start.
Operator HTTP probes refused missing and expired reauthentication, wrong
password, missing CSRF, a non-operator role, required MFA enrollment, stale
plan, cross-operation request-id reuse, and forbidden Plan and Start fields.
Native socket probes refused protocol and installation mismatches, expired,
malformed and replayed nonces, bad credentials or MACs, wrong peer UID, a
root-only action from the client UID, and forbidden command, path and image
fields. The operation stayed unchanged through these refusals.

One authenticated Start for the reviewed published `v1.7.2` target then
finished at `succeeded / serving_verified` revision 23. Five target roles,
signed origin, private WSS, support flow, user-session broadcast authorization
with guest refusal, the protected archive, and unchanged data invariants
passed. After synthetic visitor erasure, a distinct fresh VM validated the
private handoff and ordinarily restored the `v1.7.1` source without force.
Remote attachment bytes, erasure replay, original TLS, five source roles,
support, private WSS, and nine source-matched invariants survived a cold boot.

The [schema-2 report](2026-12-05-m14-authorization-protocol-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m14-authorization-protocol-arm64-containerd-detail.json)
have zero local `authorization` and `protocol_boundary` validator issues.
These bring the accepted matrix to **38/100** after [PR #1280](https://github.com/adamgreenwell/wayfindr/pull/1280)
and its [five-check main run](https://github.com/adamgreenwell/wayfindr/actions/runs/47529361209). Visual
browser acceptance and independent non-author
human acceptance remain open. Managed updates remain unqualified for
production; private receipts, credentials, handoff, and VM disks stay outside
this repo.

## December 5, 2026: ARM64/containerd broken realtime — thirty-seventh of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. Before one authenticated, reviewed Start for the
exact published `v1.7.2` image, a narrow Caddy fault returned TLS-verified
HTTP `503` only on `/app/*`. Normal `/up` stayed at `200`, while the actual
private-channel nonce probe refused with `managed_apply_realtime_unverified`.

The helper reached `recovery_required / apply_release_intent` with
`runtime_verification_failed` at revision 18. All five target roles were
running, but neither the healthy `/up` nor those processes granted success.
Both holds, the protected archive, and the migration receipt remained; the
held normal origin returned TLS-verified `503`. Restoring the original Caddy
configuration and explicitly invoking `recover-apply` completed the same
operation at `succeeded / serving_verified` revision 29. Five pinned target
roles, signed origin, private WSS, support flow, user-session broadcast
authorization with guest refusal, and nine unchanged invariants passed.

After a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the source archive without force. It
rehydrated remote bytes, replayed erasure, and passed nine source-matched
invariants, original TLS, five source roles, support, and private WSS before
and after a cold boot. The [schema-2 report](2026-12-05-m13-broken-realtime-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m13-broken-realtime-arm64-containerd-detail.json)
have zero local `broken_realtime` validator issues, raising the bounded matrix
to **37/100** after [PR #1279](https://github.com/adamgreenwell/wayfindr/pull/1279)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47525644635). Visual
browser acceptance and independent non-author human acceptance remain open.
Managed updates remain unqualified for production; private receipts,
credentials, handoff, and VM disks stay outside this repo.

## December 5, 2026: ARM64/containerd broken origin — proposed thirty-sixth of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated, reviewed Start targeted the
exact published `v1.7.2` image. During origin verification, only the signed
target `/up` route returned cached HTTP `200` content without the required
challenge proof. The normal target origin returned TLS-verified HTTP `503`.
All five target app roles were running, yet the helper refused success at
`recovery_required / apply_release_intent` with
`origin_verification_failed`. Both holds and the protected archive remained.

The original Caddy configuration was restored, and one explicit
`recover-apply` completed the same operation at `succeeded /
serving_verified`. The complete migration receipt, five pinned target roles,
signed origin, private WSS, support flow, authenticated user-session broadcast
authorization with guest refusal, and nine unchanged invariants passed. After
a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the source archive without force. It
rehydrated remote bytes, replayed erasure, and passed nine source-matched
invariants, original TLS, five source roles, support, and private WSS before
and after a cold boot.

The [schema-2 report](2026-12-05-m13-broken-origin-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m13-broken-origin-arm64-containerd-detail.json)
have zero local `broken_origin` validator issues, raising the bounded matrix
to **36/100** after [PR #1278](https://github.com/adamgreenwell/wayfindr/pull/1278)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47524085352).
Visual browser acceptance and independent non-author
human acceptance remain open. Managed updates remain unqualified for
production; private receipts, credentials, handoff, and VM disks stay
outside this repo.

## December 5, 2026: ARM64/containerd stale service — thirty-fifth of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated, reviewed Start targeted the
exact published `v1.7.2` image. A watcher stopped only the newly started target
queue container during runtime verification. The other four target roles stayed
running, but the helper refused success at `recovery_required /
apply_release_intent` with `runtime_verification_failed`. It retained both
holds and the protected archive; the normal TLS origin returned `503`.

Restarting that exact target queue container and invoking one explicit
`recover-apply` completed the same operation at `succeeded /
serving_verified`. The queue kept its container ID. Five pinned target roles,
the complete migration receipt, signed origin, private WSS, support flow,
authenticated user-session broadcast authorization with guest refusal, and
nine unchanged invariants passed. After a synthetic visitor erasure, a
distinct fresh VM validated the private handoff and ordinarily restored the
source archive without force. It rehydrated remote bytes, replayed erasure,
and passed nine source-matched invariants, original TLS, five source roles,
support, and private WSS before and after a cold boot.

The [schema-2 report](2026-12-05-m13-stale-services-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m13-stale-services-arm64-containerd-detail.json)
have zero local `stale_services` validator issues, raising the bounded matrix
to **35/100** after [PR #1277](https://github.com/adamgreenwell/wayfindr/pull/1277)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47520585631).
Later bounded cases are recorded above; visual browser acceptance and
independent non-author human acceptance
remain open. Managed updates remain unqualified for production; private
receipts, credentials, handoff, and VM disks stay outside this repo.

## AMD64 M12 interrupted migration harness (pending run)

The main-only [M12 AMD64 workflow](../../../../.github/workflows/m12-amd64-interrupted-migration-qualification.yml)
proposes separate classic and containerd `interrupted_migration` cells using
published `v1.7.1` and `v1.7.2` artifacts. A disposable source guest binds a
root-owned wrapper over Docker's executable for the exact named migration
one-off and its `--action=migrate` argv. The wrapper holds that call before
container creation; a PostgreSQL
relation lock is granted first, and then the original Docker binary launches
the one-off once. Gate signals stay in the helper's shared `/run/wayfindr-updater`
directory, while the executable original Docker copy lives in root-owned
`/usr/local/bin`. The controller checks the mounted wrapper inside the helper's
mount namespace before Start, restarting that service first if needed, and
checks the restored binary there after the interruption. It verifies the lock
wait, interrupts the enrolled helper at durable `migration_intent`, and compares
the exact one-off container ID, complete migration receipt and durable intent
event count before and after
explicit recovery. Source archive custody, held maintenance, five source role
IDs and nine fixture invariants are checked before a private handoff to a
fresh restore guest and a cold boot.
The source guest also checks the HTTPS origin's verified TLS and held 502/503
response before and after helper interruption.

The workflow has not been dispatched while shared Caddy restore diagnosis is
open. Neither AMD64 store cell is counted. The published target has zero
pending DDL, so a future successful run will cover the migration command and
recovery boundary, not interrupted DDL.

## December 5, 2026: ARM64/containerd interrupted migration — thirty-fourth of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated, reviewed Start targeted the
exact published `v1.7.2` image. After archive custody, a real PostgreSQL
relation lock held the named migration command at durable `migration_intent`.
The helper restarted while that migration container was running and waiting.
Its generation changed, but the same operation remained `recovery_required`
with both holds and the archive intact. The original migration container then
exited zero without a restart; the journal stayed held. One explicit
`recover-apply` finished the same operation at `succeeded / serving_verified`
with a complete migration receipt. Five pinned target roles, signed origin,
private WSS, support, and nine unchanged invariants passed.

After a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the source archive without force. It
rehydrated remote bytes, replayed erasure, and passed nine source-matched
invariants, original TLS, five source roles, support, and private WSS before
and after a cold boot. The [schema-2 report](2026-12-05-m12-interrupted-migration-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m12-interrupted-migration-arm64-containerd-detail.json)
have zero local `interrupted_migration` validator issues, raising the bounded
matrix to **34/100** after [PR #1276](https://github.com/adamgreenwell/wayfindr/pull/1276)
and [five green main checks](https://github.com/adamgreenwell/wayfindr/actions/runs/47518719218).
The published target had zero pending
DDL, so this exercises the real migration command boundary rather than
interrupted DDL. Browser session broadcast authorization and independent
non-author human acceptance remain open. Managed updates remain unqualified
for production; private receipts, credentials, handoff, and VM disks stay
outside this repo.

## December 5, 2026: ARM64/containerd VM reboot — thirty-third of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. One authenticated, reviewed Start targeted the
exact published `v1.7.2` image. After its migration command completed and the
receipt was verified, the actual guest rebooted at `target_restart_intent`
with the update and archive holds owned. On the new boot, Docker, Caddy,
both S3 services, and the helper restarted, while app roles stayed stopped.
The same operation remained `recovery_required` with its archive and migration
receipt unchanged; it did not resume automatically. One explicit
`recover-apply` finished that operation at `succeeded / serving_verified`.
The five pinned target roles, signed origin, private WSS, support flow, and
nine unchanged invariants passed.

After a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the source archive without force. It
rehydrated remote bytes and passed nine source-matched invariants, original
TLS, five source roles, support, and private WSS before and after a cold boot.
The [schema-2 report](2026-12-05-m11-vm-reboot-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m11-vm-reboot-arm64-containerd-detail.json)
have zero local `vm_reboot` validator issues, raising the bounded matrix to
**33/100**. Browser session broadcast authorization and independent human
acceptance remain open. Managed updates remain unqualified for production;
private receipts, credentials, handoff, and VM disks stay outside this repo.

## December 5, 2026: ARM64/containerd helper restart — thirty-second of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. Three distinct reviewed operations interrupted
the helper at preparation, after protected archive custody but before
migration, and during the real migration one-off. The helper generation changed
in each branch while the durable journal retained the same operation. Offline
reconciliation blocked preparation without mutation. Explicit recovery of the
pre-migration branch failed safely to the unchanged source. The migration
branch held its archive and service fences until an explicit recovery completed
the same operation on the pinned published `v1.7.2` image. Its migration one-off
exited once without a container restart; the target's five roles, signed
origin, private WSS, support flow, and nine invariants passed.

After a synthetic visitor erasure, a distinct fresh VM validated the private
handoff and ordinarily restored the exact source archive without force. It
rehydrated remote attachment bytes and passed nine source-matched invariants,
five source roles, original TLS, support, and private WSS before and after a
cold boot. The [schema-2 report](2026-12-05-m10-helper-restart-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m10-helper-restart-arm64-containerd-detail.json)
have zero local `helper_restart` validator issues, raising the bounded matrix
to **32/100**. The published target had no pending DDL, so the migration
interruption covers the command boundary rather than interrupted DDL. Browser
session broadcast authorization and independent human acceptance remain open.
Managed updates remain unqualified for production; private receipts,
credentials, handoff, and VM disks stay outside this repo.

## December 5, 2026: ARM64/containerd long jobs — thirty-first of 100

A fresh published `v1.7.1` source used Docker's containerd image store,
helper 0.11.1, populated synthetic data, separate attachment and backup S3,
and nine verified invariants. A real PostgreSQL transaction remained open
past the writer-drain deadline while one authenticated Start targeted the
published `v1.7.2` image. The helper held the fence and reported
`recovery_required / drained` with `writer_unverified`, no protective archive,
no migration, and no changed source role IDs. After the writer committed, an
explicit `recover-apply` returned to `failed_safe / previous_serving_verified`.
The source data and support flow passed again.

A separate 70-second writer was still active when a new reviewed Start began.
It committed while the helper remained fenced, before any archive existed.
The update then reached `succeeded / serving_verified` with a retained offsite
source archive, verified migrations, five pinned `v1.7.2` roles, signed origin,
private WSS, support, and nine unchanged fixture checks. The HTTP sampler saw
`502` after app drain and no successful login sample; it did not establish a
`503` response contract. A synthetic visitor was erased after the archive.

A distinct fresh VM validated the 16-file private handoff and ordinarily
restored the exact `v1.7.1` source archive without force. It replayed the
erasure, read back surviving local and remote attachments, and passed nine
source-matched invariants, five source roles, original TLS, login, support,
and private WSS before and after a cold boot. The
[schema-2 report](2026-12-05-m08-long-jobs-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m08-long-jobs-arm64-containerd-detail.json)
have zero local `long_jobs` validator issues, raising the bounded matrix to
**31/100**. Browser session broadcast authorization and independent human
acceptance remain open. Managed updates remain unqualified for production;
private receipts, credentials, handoff, and VM disks stay outside this repo.

## December 5, 2026: ARM64/containerd operator network loss — thirtieth of 100

On a separate fresh published `v1.7.0` source with Docker's containerd image
store and helper 0.11.0, a populated installation passed its nine baseline
checks, private WSS, and visitor-to-agent support. The authenticated client
submitted one reviewed `v1.7.1` Start, wrote the request bytes, and closed the
connection without reading the response. The first independent helper status
read found that same operation and Plan in `downloading`. It later reached
`succeeded / serving_verified` with one start, backup, and migration intent.

After target serving, a fresh operator login reopened the saved operation
through console, status, events, and history reads only. Those reads showed
the same terminal operation and progress; helper history still held one
operation. The exact target image, five fresh roles, retained offsite archive,
signed origin, private WSS, nine fixture checks, and support passed. After a
synthetic visitor erasure, a distinct fresh VM validated the 15-file handoff
and ordinarily restored the source archive without force. Remote bytes,
erasure replay, nine source-matched checks, original TLS, five source roles,
private WSS, and support survived a cold boot. The
[schema-2 report](2026-12-05-m09-browser-network-loss-arm64-containerd-schema2.json)
and [bounded reconnect detail](2026-12-05-m09-browser-network-loss-arm64-containerd-reconnect.json)
have zero local `browser_network_loss` validator issues, raising the accepted
total to **30/100**. Browser session broadcast authorization and independent
human acceptance remain open. The full matrix remains incomplete and managed
updates remain unqualified for production. Private receipts, credentials,
handoff, and VM disks stay outside this repository.

## December 5, 2026: ARM64/containerd duplicate requests — twenty-ninth of 100

A separate fresh published `v1.7.0` source used Docker's containerd image
store, helper 0.11.0, populated local and S3 attachments, and a distinct
offsite backup gateway. The authenticated operator replayed the same Plan
request and received the same operation. One Start followed by the same Cancel
request twice settled at `cancelled / previous_serving_verified` before
mutation, with the five source role IDs and nine fixture checks unchanged.

A new Plan request was replayed and again retained its operation and Plan.
One Start updated to the pinned published `v1.7.1` target; replaying that Start
after terminal success returned the same operation. The history contains just
the cancelled and successful operations, and the success journal contains one
start, backup, migration intent, and migration verification event each. Five
fresh target roles, signed origin, private WSS, support, a retained offsite
archive, and nine synthetic checks passed. After a synthetic visitor erasure,
a distinct fresh VM validated the 15-file private handoff and ordinarily
restored the source archive without force. Its original TLS, five source image
roles, erasure replay, nine invariants, support, and private WSS survived a cold
boot. The [schema-2 report](2026-12-05-m07-duplicate-requests-arm64-containerd-schema2.json)
and [bounded replay detail](2026-12-05-m07-duplicate-requests-arm64-containerd-replay.json)
have zero local `duplicate_requests` validator issues, raising the accepted
total to **29/100**. The full matrix and independent human acceptance remain
open; managed updates remain unqualified for production. Private receipts,
credentials, handoff, and VM disks stay outside this repository.

## December 5, 2026: ARM64/containerd conflicting operations — twenty-eighth of 100

A fresh published `v1.7.0` source with Docker's containerd image store,
helper 0.11.0, populated local and S3 attachments, and an offsite backup
gateway accepted one authenticated `v1.7.1` Start. An overlapping, differently
identified Plan returned `409 helper_refused:operation_busy` and left the
original operation and Plan intact. The one accepted operation completed at
`succeeded / serving_verified` on the pinned target, with verified migrations,
five fresh roles, signed origin, a retained archive uploaded offsite, nine
synthetic checks, private WSS, and visitor-to-agent support.

After a synthetic visitor erasure, a distinct fresh VM validated the 15-file
private handoff and ordinarily restored the source archive without force.
Seven restore checks, nine post-erasure invariants, original TLS, five source
roles, private WSS, and support passed. A cold boot changed the boot ID and
preserved those checks. The
[schema-2 report](2026-12-05-m07-conflicting-operations-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m07-conflicting-operations-arm64-containerd-detail.json)
have zero local `conflicting_operations` validator issues, raising the accepted
total to **28/100**. The full matrix and independent human acceptance remain
open; managed updates remain unqualified for production. Private receipts,
credentials, handoff, and VM disks stay outside this repository.

## December 5, 2026: ARM64/containerd backup failure — twenty-seventh of 100

A fresh published `v1.7.0` source with Docker's containerd image store,
helper 0.11.0, and separate attachment and offsite-backup S3 gateways served
the populated synthetic fixture. Ordinary offsite backup succeeded before
the fault. After one authenticated `v1.7.1` Plan, only the backup gateway was
stopped. One Start reached `failed_safe / previous_serving_verified` with
`backup_failed` before migration or service replacement. The same five source
container IDs, nine fixture checks, HTTPS/TLS, private WSS, and support flow
survived. Ordinary offsite backup succeeded again after the gateway restarted.

A separate Plan and one Start then succeeded on the published target with
verified migrations, signed origin, five target roles, and a retained archive
uploaded offsite. A later synthetic visitor erasure committed. A different
fresh VM validated the 15-file private handoff and ordinarily restored the
source archive without force. Seven restore checks, nine post-erasure
invariants, original TLS, five source roles, private WSS, and support passed.
A cold boot changed the boot ID while preserving that state. The
[schema-2 report](2026-12-05-m06-backup-failure-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m06-backup-failure-arm64-containerd-detail.json)
have zero local `backup_failure` validator issues, raising the accepted total
to **27/100**. The full matrix and independent human acceptance remain open;
managed updates remain unqualified for production. Private receipts,
credentials, handoff, and VM disks stay outside this repository.

## December 5, 2026: ARM64/containerd disk failure — twenty-sixth of 100

A fresh published `v1.7.0` source with Docker's containerd image store and
helper 0.11.0 served the populated synthetic fixture. After one authenticated
`v1.7.1` Plan, a dedicated 16 MiB tmpfs constrained only the helper's
protective-custody directory. One Start reached `failed_safe /
previous_serving_verified` with `custody_failed`: the archive reservation
could not pass, migration never began, and no target service replaced the
source. The exact five source container IDs, nine fixture checks, original
HTTPS/TLS, private WSS, and visitor-to-agent support flow survived. The
operator status route briefly returned `502` during the transition; Start was
not replayed.

After removing the quota, a separate Plan and one Start reached `succeeded /
serving_verified` on the published target, with verified migrations, signed
origin, five target roles, and a retained source archive. A later synthetic
visitor erasure committed. A different fresh VM validated the 15-file private
handoff and ordinarily restored that source archive without force. Seven
restore checks, nine post-erasure invariants, original TLS, five source roles,
private WSS, and support passed; a cold boot changed the boot ID and preserved
the source state. The [schema-2 report](2026-12-05-m06-disk-failure-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m06-disk-failure-arm64-containerd-detail.json)
have SHA-256 hashes
`e977b34603c3f5b2074515f5f99704f6d6acc163e99d66b384c15bf93dd2f41c`
and `c2c314ce4f9f20d6067cd8fe1bc4fbbc2e00f729dbead26fae7bc8c8bf2d663b`,
respectively. The local `disk_failure` validator has no case issues, making
**26/100** accepted cells. The source had no offsite backup service; the
verified private handoff supplied independent archive custody. The full
matrix and independent human acceptance remain open, and managed updates
remain unqualified for production. Private receipts, credentials, handoff,
and VM disks stay outside this repository.

## December 5, 2026: ARM64/containerd metadata and pull failures — twenty-fourth and twenty-fifth of 100

A fresh published `v1.7.0` source and helper 0.11.0 served the populated
synthetic fixture. One authenticated `v1.7.1` Plan with `api.github.com`
denied inside the web container blocked at `prepare_failed` before mutation.
After clearing that fault, one separately reviewed Start with an uncached
target and a refusing Docker-daemon HTTPS proxy ended `failed_safe /
previous_serving_verified` before migration or protective archive capture.
A direct pull confirmed the denial. The five source IDs, their selected ARM64
manifest, signed origin, support, and nine data invariants survived. The
operator status route briefly returned `503`; Start was not replayed.

A new Plan and one Start after fault removal succeeded on the exact published
target, retained its protective archive, and passed migrations, five target
roles, origin, WSS, support, and data checks. A later erasure committed. A
different fresh VM verified the private handoff and ordinarily restored that
source archive without force. Seven checks, nine post-erasure invariants,
original TLS, five source roles, private WSS, and support passed before and
after a cold boot. The [schema-2 report](2026-12-05-m05-metadata-and-pull-failure-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m05-metadata-and-pull-failure-arm64-containerd-detail.json)
have SHA-256 hashes
`7e80b7f2067b376558a461a43e91cb203b13ec9ca3435e6737febfd2ffb5adf6`
and `f3f31ab6c6cd351470e1e2bc87d7f40d9d7c84f3798729c03535c09c57f3ce66`,
respectively. Both local M05 validator cases have no issues, making **25/100**
accepted cells. The full matrix and independent human acceptance remain open;
managed updates remain unqualified for production. The source had no offsite
backup service; private receipts, the handoff, and VM disks stay outside this
repository.

## December 5, 2026: ARM64/containerd unverified identity — twenty-third of 100

On a fresh published `v1.7.1` source with Docker's containerd image store and
helper 0.11.1, a controlled recorded-commit conflict produced
`identity_conflict`. The helper blocked at `plan_reported` with
`identity_unverified` before mutation; authenticated Review and Start both
returned `409 plan_not_ready`. All five original source roles, their selected
ARM64 manifests, and the signed origin kept serving. An ordinary manual backup
after the refusal passed archive and offsite byte checks; a later erasure
committed.

A separate fresh VM verified the 16-file handoff and ordinarily restored the
source without force. Seven restore checks, nine invariants, original TLS,
five roles with their selected ARM64 manifests, private WSS, and support passed
before and after a cold boot. The
[schema-2 report](2026-12-05-m03-legacy-identity-arm64-containerd-schema2.json)
and [bounded detail](2026-12-05-m03-legacy-identity-arm64-containerd-detail.json)
have SHA-256 hashes
`64fdd5f3c76399228bfc8386393acf416065738f5e5cf54fad7e67f2997aec12`
and `5e6b1ec060c32c04b8d636cb8dc2a32a4d3907304383faab2fcae99a02e299a7`,
respectively. The local `legacy_identity` validator has no case issues,
making **23/100** accepted cases. This exercises an unverified recorded
identity, not a genuinely old running image. The full matrix and independent
human acceptance remain open; managed updates remain unqualified for
production. Private receipts, credentials, and VM disks stay outside this
repository.

## December 5, 2026: ARM64/classic unverified identity — twenty-second of 100

On a fresh published `v1.7.1` source with helper 0.11.1, a controlled
recorded-commit conflict produced `identity_conflict`. The helper blocked at
`plan_reported` with `identity_unverified` before mutation, and authenticated
Review and Start both returned `409 plan_not_ready`. All five original source
roles and the signed origin kept serving. An ordinary manual backup made after
the refusal passed archive and offsite byte checks. A later erasure committed.

A separate fresh VM verified the 16-file handoff and ordinarily restored the
source without force. Seven restore checks, nine invariants, original TLS,
five roles, private WSS, and support passed before and after a cold boot. The
[schema-2 report](2026-12-05-m03-legacy-identity-arm64-classic-schema2.json)
and [bounded detail](2026-12-05-m03-legacy-identity-arm64-classic-detail.json)
have SHA-256 hashes
`474888f2ea45bc2846e364683d1505adb6f2c686de8107cd2ffc7bae6d325e75`
and `8592a31963294e8c55dce6e65e0c986541f9b2251e419ff619692aec35ec8df1`,
respectively. The local `legacy_identity` validator has no case issues,
making **22/100** accepted cases. This case exercises an unverified recorded
identity, not a genuinely old running image. The full matrix and independent
human acceptance remain open; managed updates remain unqualified for
production. Private receipts, credentials, and VM disks stay outside this
repository.

## December 5, 2026: ARM64/classic stale services — twenty-first of 100

A fresh published `v1.7.1` source and helper 0.11.1 passed a reviewed
`v1.7.2` Plan. A fault watcher stopped only the newly started target queue
container during runtime verification. One Start reached `recovery_required /
apply_release_intent` with `runtime_verification_failed` after verified archive
custody and migration. The queue was exited while the other four target roles
ran. The normal origin returned `503`, both holds remained owned and no
runtime receipt was issued. Restarting that same queue and explicitly
recovering the same operation reached `succeeded / serving_verified` with all
five original target container IDs. Signed origin, private WSS, browser
authorization, support and nine synthetic invariants passed; a later erasure
committed.

A separate fresh VM verified the 15-file handoff and ordinarily restored the
exact `v1.7.1` source archive without force. Seven restore checks, nine
invariants, erasure replay, original TLS, five source roles, private WSS and
support passed again after a cold boot. The [schema-2 report](2026-12-05-m13-stale-services-arm64-classic-schema2.json)
and [bounded detail](2026-12-05-m13-stale-services-arm64-classic-detail.json)
have SHA-256 hashes
`1d28a3386156346496420de30618abd293f50354419417c9cf4a9ed53d6a683b`
and `6dd832b45e9924f09a9b844f345ce9e9fd26d933c7d190632ae53024fdf3bef7`,
respectively. The local `stale_services` validator has no case issues, making
**21/100** accepted cases. The full matrix and independent human acceptance
remain open. Managed updates remain unqualified for production. Private
receipts, credentials and VM disks stay outside this repository.

## December 5, 2026: ARM64/classic broken origin — twentieth of 100

A fresh published `v1.7.1` source and helper 0.11.1 passed a reviewed
`v1.7.2` Plan. A disposable source-aware proxy returned a cached signed `/up`
`200` without challenge proof for the target image. One Start held at
`recovery_required / apply_release_intent` with `origin_verification_failed`
after verified archive custody and migration. The ordinary origin returned
`503`, all five target roles ran, and both holds remained owned. Explicit
recovery of the same operation after restoring the proxy reached `succeeded /
serving_verified`. Target origin, private WSS, browser authorization, support
and nine synthetic invariants passed; a later erasure committed.

A separate fresh VM verified the 15-file handoff and ordinarily restored the
exact `v1.7.1` source without force. Seven restore checks, nine invariants,
erasure replay, original TLS, five source roles, private WSS and support passed
again after a cold boot. The [schema-2 report](2026-12-05-m13-broken-origin-arm64-classic-schema2.json)
and [bounded detail](2026-12-05-m13-broken-origin-arm64-classic-detail.json)
have SHA-256 hashes
`431173264fef8075cb1c4ef011447ca654d5c2d96ea4bb4b96d32c701d8f9cfc`
and `4bb4d9c4a7c7c825512967f633b7a785b0f6017adfa2a92e9993611263c97481`,
respectively. The local `broken_origin` validator has no case issues, making
**20/100** accepted cases. `stale_services`, the full matrix and independent
human acceptance remain open. Managed updates remain unqualified for
production. Private receipts, credentials and VM disks stay outside this
repository.

## December 4, 2026: ARM64/classic skipped patch — nineteenth of 100

A fresh published `v1.7.0` source with helper 0.11.1 planned directly to the
published `v1.7.2` target, skipping the published `v1.7.1` artifact. One
reviewed Start reached `succeeded / serving_verified`. The protective archive
was retained offsite; migrations, five replacement roles, the configured
origin, private WSS, support flow and nine synthetic data checks passed. A
post-archive visitor erasure committed and remained absent.

A distinct fresh VM verified the 15-file handoff and ordinarily restored the
original `v1.7.0` source without force. Seven fixture checks, nine invariants,
original TLS, all five source roles, private WSS and support passed before and
after a cold boot; the erasure replayed. The
[sanitized schema-2 report](2026-12-04-m02-skipped-span-arm64-classic-schema2.json)
and [bounded detail](2026-12-04-m02-skipped-span-arm64-classic-detail.json)
have SHA-256 hashes
`5f66c4c650fc46a5f0fa8cec4a4733c1adb7c9d4b922e218606d4fd67d5ae9d6`
and `bd6201cf5896cb7b10ee0739d4bac9c7dca9b608b7c4db6aacd57fa733aee4a2`,
respectively. The local `skipped_span` validator has no case issues, making
**19/100** accepted cases. The full matrix and independent human acceptance
remain open; managed updates remain unqualified for production. Private
receipts, credentials and VM disks stay outside this repository.

## December 4, 2026: ARM64/classic broken realtime — eighteenth of 100

A fresh published `v1.7.1` source with helper 0.11.1 passed its private WSS
probe before Plan. A disposable proxy fault blocked only `/app/*`: HTTPS `/up`
remained `200` while the actual private-channel nonce probe failed. One
authorized `v1.7.2` Start then held the same operation at `recovery_required /
apply_release_intent`, `runtime_verification_failed`, with migration started,
archive custody verified, both holds owned and no runtime receipt. The held
origin returned `503`. After restoring the proxy, explicit recovery of that
operation reached `succeeded / serving_verified` with nine fixture checks,
private WSS, support flow and user-session `/broadcasting/auth` passing.

An erasure committed after the archive. A separate fresh VM verified the
15-file handoff and ordinarily restored the original `v1.7.1` source. Erasure
replay, nine invariants, original TLS, five source roles, private WSS and
support passed before and after a cold boot. The
[sanitized schema-2 report](2026-12-04-m13-broken-realtime-arm64-classic-schema2.json)
and [bounded detail](2026-12-04-m13-broken-realtime-arm64-classic-detail.json)
have SHA-256 hashes
`92bd611e29fca4f5cf7b8b388dc77a7bf83ed742bf298c7ab852119c84595160`
and `a724ff89b0031fd2c7f8c89297335fe72305dd8e2056cb7fba7090dfbf083cd0`,
respectively. The local `broken_realtime` validator has no case issues, making
**18/100** accepted cases. `stale_services`, the full matrix
and independent human acceptance remain open. Managed updates remain
unqualified for production. Private receipts, credentials and VM disks stay
outside this repository.

## December 4, 2026: populated ARM64/classic helper restarts — fifteenth of 100

A fresh published `v1.7.1` source and helper 0.11.1 exercised three distinct
`v1.7.2` operations. At `prepare_started`, a changed helper generation retained
the same operation for explicit reconciliation; it settled `blocked /
interrupted_prepare` without mutation. At `data_protected`, a real assessment
one-off was held at a PostgreSQL relation lock. Restart retained both holds and
the protective archive. After the one-off completed, explicit `recover-apply`
settled the same operation `failed_safe / previous_serving_verified`, with
source data and support verified.

At `migration_intent`, a real migration one-off waited on a PostgreSQL lock
with durable `mutation_started`. Restart left the same operation held in
`recovery_required` with archive custody. The one-off completed after lock
release, but the journal stayed held. Explicit `recover-apply` reached
`succeeded / serving_verified`; target roles, origin, private WSS, support and
nine data checks passed. The published target had zero pending DDL, limiting
the claim to the migration command and recovery boundary.

A separate fresh VM verified the exact source archive and restored `v1.7.1`
without force using privately retained keys and the latest erasure ledger.
Post-archive erasure replay, nine invariants, original TLS, surviving local and
remote binaries, source roles, login, private WSS and support passed. The
same checks passed after a cold boot. Earlier preparation attempts without a
complete private controller receipt are excluded from the accepted case.

The [sanitized schema-2 report](2026-12-04-m10-helper-restart-arm64-classic-schema2.json)
and [bounded run detail](2026-12-04-m10-helper-restart-arm64-classic-detail.json)
have SHA-256 hashes
`4a44131a667382cd0d59b335a8e0cd0cf9469b991369a55740957798eed6c827`
and `556bd66e29220650d223c5699daac3c64ee36466e024d22551d3a41f21849e3e`,
respectively. The local `helper_restart` validator has no case issues, making
**15/100** accepted cases. The full matrix, browser session broadcast
authorization and independent human acceptance remain open. Managed updates
remain unqualified for production. Private receipts, keys and VM disks stay
outside this repository.

## December 4, 2026: populated ARM64/classic interrupted migration — fourteenth of 100

After a fresh published `v1.7.1` source captured a protective archive, a
disposable PostgreSQL relation lock stopped the real `v1.7.2` migration
one-off at its database read. The helper had already recorded durable
`migration_intent` and `mutation_started`. Restarting the helper changed its
generation and held the same operation at `recovery_required`; app and
protection holds, archive custody and an unverified migration remained.
The one-off exited successfully after the lock was released, while the
journal stayed held. Its receipt showed zero pending schema migrations.
An explicit `recover-apply` then completed the same operation, with five
pinned target roles, origin, private WSS, support and nine fixture checks.

The exact source archive, effective keys, latest erasure ledger and original
TLS material went to a distinct fresh VM. An ordinary no-force `v1.7.1`
restore replayed the post-archive erasure, matched nine source checks and
verified surviving local/S3 binaries, source roles, WSS and support. Those
checks survived a cold boot.

The [sanitized schema-2 report](2026-12-04-m12-interrupted-migration-arm64-classic-schema2.json)
and [bounded run detail](2026-12-04-m12-interrupted-migration-arm64-classic-detail.json)
have SHA-256 hashes
`428d77ef7689502eff77a2e1eae5b0108728441859f5184b9d357c8d41c9730d`
and `b3857e5bf5805865f09528f9a6a9793e54722ef4950470e13c08af71a35f1b96`,
respectively. The local `interrupted_migration` validator has no case issues,
making **14/100** accepted cases. The published target had no pending DDL;
the case exercises the migration command and recovery boundary. The full
matrix and independent human acceptance remain open. Managed updates remain
unqualified for production. Private receipts, credentials and VM disks stay
outside this repository.

## December 4, 2026: populated ARM64/classic long writer — twelfth of 100

A real external PostgreSQL transaction remained active across drain on a fresh
published `v1.7.1` source with helper 0.11.1. The timeout branch retained its
hold, created no archive or schema mutation, and required explicit recovery
after the writer settled. The previous source resumed with all five original
container IDs and nine fixture checks intact. A second writer committed within
the deadline; only then did backup complete and the published `v1.7.2` update
reach `succeeded / serving_verified`. The target's five pinned roles, signed
origin, private WSS, nine checks and support smoke passed. The HTTP sampler
saw `502` during app drain rather than a `503`; no sampled login succeeded.

The exact retained source archive, effective keys, latest erasure ledger and
original TLS/proxy material went to a different fresh, unenrolled VM. Its
ordinary no-force restore replayed a post-archive erasure, verified surviving
local and independent S3 bytes, matched the nine run-keyed checks, and passed
five source-image roles, login, support and private WSS. Data, S3, HTTPS and
WSS remained healthy after a cold boot.

The [sanitized schema-2 report](2026-12-04-m08-long-jobs-arm64-classic-schema2.json)
and [bounded run detail](2026-12-04-m08-long-jobs-arm64-classic-detail.json)
record the case. Their SHA-256 hashes are
`586b13897dee0085b17537405bfa86a06eadfe253de70ad6e76c956c9604499c`
and `4e31d48f8fd9daf954ec1bf40ebb891ed6a1b470f3d18c62ad967dbc24a61361`,
respectively. The local `long_jobs` validator has no issues, making
**12/100** accepted cases. The full matrix, the separate updater-reboot case,
browser session broadcast authorization and independent human acceptance
remain open. Managed updates remain unqualified for production. Private
credentials, raw receipts and VM disks remain outside this repository.

## December 4, 2026: populated ARM64/classic browser network loss — eleventh of 100

A separate fresh published `v1.7.0` source recorded a reviewed `v1.7.1`
Plan and one durable Start intent. The authenticated client wrote that Start
request, closed its connection before reading any HTTP response, and sent no
second Start. The host helper's first independent status read found that
same operation, Plan and Start request in `downloading`; its journal later
reached `succeeded / serving_verified` with one Start, one verified backup and
one migration intent. After serving returned, a newly logged-in operator
reopened the saved operation through console, status, events and history
GET requests. Those reads showed the same terminal operation and progress.

Five new pinned target roles, nine run-keyed fixture checks, signed origin
and the support loop passed. After an erasure, a distinct empty VM restored
the exact `v1.7.0` protective archive once without force and replayed the
erasure before maintenance lifted. Nine source-matched invariants, original
TLS, five source-image roles, login, private WSS and support passed before
and after a full cold boot with automatic S3 gateway startup.

The [sanitized schema-2 network-loss report](2026-12-04-m09-browser-network-loss-arm64-classic-schema2.json)
has SHA-256 `466c9d569277d1710e77e70834108257616c5c1db96af72e06b4e27a63b3b111`.
The [bounded reconnection detail](2026-12-04-m09-browser-network-loss-arm64-classic-reconnect.json)
has SHA-256 `01f2a4b7a947215ee1f356e640b7a2bd86d6da18092989db9409cf6d385c9470`.
The local `browser_network_loss` validator has no issues, making **11/100**
accepted cases. The full validator exits `2` for missing matrix coverage, the
separate updater-reboot case and explicit qualification limit. Browser
session broadcast authorization and independent U9 human acceptance remain
open. Managed updates remain unqualified for production; private raw
receipts, credentials and VM disks remain outside this repository.

## December 4, 2026: populated ARM64/classic duplicate requests — tenth of 100

A separate fresh published `v1.7.0` source replayed the same authenticated
Plan identity through the operator console. It returned the same operation;
one Start was then followed by a Cancel and a replay of that same Cancel
identity. Both Cancel responses returned `202`, and the operation ended
`cancelled / previous_serving_verified` before mutation. The original five
container IDs, nine run-keyed fixture checks, TLS and the support loop held.

A new reviewed Plan on that source was also replayed with its original
identity. One `v1.7.1` Start completed, then the same Start identity was
replayed through a fresh authenticated session after target serving. Both
responses named the same operation and Plan. The helper journal contains one
cancelled and one successful operation, with one verified backup and one
migration intent for the success. Five new pinned target roles, the nine
fixture checks and support loop passed. After an erasure, a distinct fresh VM
restored the exact protective archive without force, replayed the erasure,
and passed source-matched data, original TLS, source-image roles, login,
private WSS and support after a full cold boot. Its private S3 gateways
started automatically on that boot.

The [sanitized schema-2 duplicate report](2026-12-04-m07-duplicate-requests-arm64-classic-schema2.json)
has SHA-256 `a11c52087b9d317a096d2db5a08afb68561c2dfe6a45ba01c27ee54f53cb02f5`.
The [bounded replay detail](2026-12-04-m07-duplicate-requests-arm64-classic-replay.json)
has SHA-256 `a985df001a3874d02aa75004d68cdacf124802f76af3a6ab53f452feeaa83c65`.
The local `duplicate_requests` validator has no issues, making **10/100**
accepted cases. The full validator exits `2` for missing matrix coverage, the
separate updater-reboot case and explicit qualification limit. Managed updates
remain unqualified for production; private raw receipts, keys and VM disks
remain outside this repository.

## December 4, 2026: populated ARM64/classic conflicting operations — ninth of 100

A fresh published `v1.7.0` source on Ubuntu 24.04 ARM64/classic overlay2
captured all five source container IDs before an authenticated `v1.7.1`
update. One Start returned `202`. While it owned the operation, a distinct
authenticated Plan request returned `409 / helper_refused:operation_busy`;
the original operation and Plan binding remained intact. Helper history
contained one operation and the custody directory one protective archive.
The update finished `succeeded / serving_verified` on five new pinned target
roles, with verified migration, signed origin, nine run-keyed fixture checks
and the visitor-to-agent support loop.

After a synthetic erasure, a different fresh VM validated the exact protective
handoff and restored the `v1.7.0` archive once without force. The erasure
replay and seven restore checks passed before maintenance was lifted. Nine
source-matched invariants, the original TLS leaf, five source-image roles,
ordinary operator login, private WSS and the support loop passed. The lab's
external S3 gateways were enabled for boot persistence; a subsequent full VM
stop/start brought both gateways and all checks back automatically. The
first source/restore exploration lacked pre-update container IDs, so only the
separate fresh run described here is counted.

The [sanitized schema-2 conflict report](2026-12-04-m07-conflicting-operations-arm64-classic-schema2.json)
has SHA-256 `4bdd557831d6e6ec55a35c190ef5e0f5296162c905d217ebe45e2b27182a8760`.
Its local `conflicting_operations` validator has no issues, making **9/100**
accepted cases. The full validator exits `2` for the remaining matrix,
separate updater-reboot case and explicit qualification limit. Managed updates
remain unqualified for production. The private handoff and guest disks are
preserved outside the repository.

## December 4, 2026: populated ARM64/classic backup failure — eighth of 100

A fresh published `v1.7.0` source and helper 0.11.0 used separate working S3
gateways for attachments and offsite backups. After an ordinary offsite backup
and a reviewed `v1.7.1` Plan, stopping only the backup gateway made one Start
end `failed_safe / previous_serving_verified` at `backup_failed`, before
migration or verified protective custody. During that failed-safe window the
same five source container IDs and image, nine run-keyed fixture checks,
original TLS, a visitor-to-agent support loop and private WSS passed. The
gateway was restarted and another ordinary offsite backup succeeded.

A separate clean update retained a verified source archive and offsite copy.
After an erasure, a different fresh VM validated the four-stage private
handoff, restored the exact source archive without force and replayed the
erasure. Surviving local/S3 binaries, nine checks, original TLS, source roles,
operator login, support loop and private WSS passed. A real guest reboot kept
the original TLS, roles, both S3 gateways and nine checks. The clean update is
archive/restore context and is not another `stable_patch` case.

The [sanitized schema-2 backup report](2026-12-04-m06-backup-failure-arm64-classic-schema2.json)
has SHA-256 `f9305bd8dc1a52d54134305b707dd60c17f7847e3768c5728ccb7c3a0f7814f4`.
The local `backup_failure` case has no validator issues, bringing the accepted
matrix count to **8/100**. The full validator exits `2` for missing scenarios,
image-store coverage, the separate updater-reboot case and the explicit
qualification limit. Managed updates remain unqualified for production. The
earlier exploratory backup attempt described below remains unaccepted and its
private raw observations were not relabeled.

## December 4, 2026: populated ARM64/classic disk failure — seventh of 100

One reviewed published `v1.7.0` → `v1.7.1` Start used a dedicated 16 MiB
filesystem only for helper host custody. Archive capture reached the host
reservation check and refused as `custody_failed`; the helper resumed the
unchanged source as `failed_safe / previous_serving_verified` before migration
or target replacement. The original five roles, nine fixture HMACs, signed
HTTPS/TLS identity, private WSS and support loop passed. After removing the
quota, a separate clean update retained the exact source archive. An erasure
followed; a different fresh VM restored that archive without force, replayed
the erasure, verified local and independent S3 binaries, nine checks, operator
login, source roles, support loop and exact source TLS. A real guest reboot
preserved those checks.

The [sanitized schema-2 disk report](2026-12-04-m06-disk-failure-arm64-classic-schema2.json)
has SHA-256 `fe2e3fa1dc2d376c0ea33f7f477e71a743dfb521e8ec8306206bacab1409b0f3`.
The local `disk_failure` case has no validator issues. The full validator exits
`2` for missing scenarios, image-store coverage, the separate updater-reboot
case and the explicit qualification limit. This makes **7/100** accepted
cases; the clean patch is recovery context rather than another stable-patch
case.

A separate backup-gateway denial on the restored VM produced
`protective_backup_offsite_failed` and an explicit pre-migration hold. The
gateway was healthy for an ordinary offsite backup before denial, and the
attachments gateway stayed available. The first supported recovery remained
held due to the restore lab's missing PHP CA setting. After correcting that
disposable container trust setting, a second explicit recovery reached
`failed_safe / previous_serving_verified`; nine checks, original TLS, five
source roles, private WSS, support loop and ordinary offsite backup passed.
There is no post-failure protective archive and distinct restore for this
earlier exploratory source state, so that attempt remains **unaccepted**. The
distinct fresh source and restore above supply the counted `backup_failure`
case. Both exploratory VM disks and the restricted handoff remain private and
preserved. Managed updates remain unqualified for production.

## December 4, 2026: populated ARM64/classic metadata and pull failures — fifth and sixth of 100

On a fresh Ubuntu 24.04 ARM64/classic overlay2 source VM, the published
`v1.7.0` image and helper 0.11.0 served a populated synthetic installation.
An `api.github.com` outage made one authenticated Plan end `blocked /
prepare_failed` before mutation. After removing that fault, a Docker-daemon-only
refusing proxy made one separately reviewed `v1.7.1` Start end `failed_safe /
previous_serving_verified` at artifact verification. The source image, five
role IDs, signed HTTPS origin, original TLS/proxy state and nine fixture HMACs
survived both failures. A direct Docker pull confirmed the proxy refusal; the
target remained uncached. The source support loop passed in the failed-safe
state. Both faults were removed before a new normal Plan and Start succeeded.

The successful operation retained an exact source archive. A restricted
private handoff added both application key states, original Caddy material,
synthetic S3 binaries and the latest erasure ledger. A different fresh,
unenrolled VM validated it and restored the `v1.7.0` archive without force.
The restore replayed one erasure, preserved the nine run-keyed HMACs across
four stages, read surviving local/S3 bytes, and kept the exact source TLS
leaf/root/proxy. The original operator login, support loop, five source image
roles and authenticated private WSS passed. A clean reboot kept the roles,
S3 service, HTTPS, nine checks and exact leaf healthy.

The [sanitized schema-2 report](2026-12-04-m05-metadata-and-pull-failure-arm64-classic-schema2.json)
has SHA-256 `447860682c4a65ad8216e42712cbb662877cf224f23dc13ecd55d53eeb9b8d34`.
The validator finds no local issue for either `metadata_failure` or
`pull_failure`; they bring the accepted matrix to **6/100**. Its full exit is
`2` because other scenarios, native image-store combinations and the separate
updater-reboot case remain open. The later clean patch and ordinary restore
provide recovery context, not a duplicate stable-patch case. The report's null
pre-capture protection for the pull failure denotes that no archive was
captured; the private journal records the intermediate `resuming` state.
Browser-session authorization and offsite custody remain open. The sealed
handoff and both guest disks remain private and preserved.

## December 4, 2026: populated ARM64/classic stable-minor case — fourth of 100

A fresh Ubuntu 24.04 ARM64 guest with Docker 29.1.3/classic overlay2 and
published helper 0.11.0 completed one authenticated `v1.6.0` → `v1.7.0`
Start. The exact published OCI chain, verified migrations, five fresh target
roles, signed HTTPS origin, retained protective archive, nine run-keyed data
checks and updated visitor-to-agent support loop passed. One synthetic visitor
was erased after the archive; its latest ledger was retained. The
[sanitized source projection](2026-12-04-m01-stable-minor-arm64-classic-source.json)
has SHA-256 `b83d1379f3dab71bc84dfa31bbbc0e1aed580bcd9e6b36f203e1b9175778094c`.

A different fresh, unenrolled ARM64/classic VM validated the restricted
handoff and restored the exact `v1.6.0` source archive once without force. It
replayed the erasure, read the surviving local and independent S3 attachments,
verified both application key states, and matched all nine fixture HMACs. The
original synthetic operator login, restored visitor-to-agent support loop,
five source-version roles and private WSS passed. The original host Caddyfile,
root and exact TLS leaf matched at all four stages, both before and after
restored serving. A clean reboot then verified the app roles, S3 fixture,
HTTPS, nine checks and the same leaf.

The [schema-2 case report](2026-12-04-m01-stable-minor-arm64-classic-schema2.json)
has SHA-256 `2ca800d297cba8709c094d9e08ac909dadcbe2911413ffaca83f38691faa3fca`.
Independent readback matched its operation, archive, three OCI identities,
four stages of nine HMACs, distinct VM identities, source TLS leaf through
reboot, service roles and both support loops. The local validator finds no
`stable_minor` case issue. It exits `2` for the remaining matrix, scenarios
and separate updater-reboot gate. This accepts **4/100 native cases**;
managed updates remain unqualified for production. The ordinary restore
reboot does not exercise the `vm_reboot` update scenario. Browser-session
broadcast authorization, failure recovery and offsite archive custody remain
open. The private handoff and both VM disks remain preserved outside this
repository.

## December 4, 2026: populated ARM64/classic stable-patch case — third of 100

A fresh Ubuntu 24.04 ARM64/classic overlay2 source VM completed one published
`v1.7.0` → `v1.7.1` update with helper 0.11.0. One authenticated Start reached
`succeeded / serving_verified`; the target OCI chain, five fresh app roles,
retained protective archive, nine run-keyed fixture invariants and the
visitor-to-agent support loop passed. After the archive, one synthetic visitor
was erased and the latest ledger was retained. The
[new source projection](2026-12-04-m01-stable-patch-arm64-classic-complete-source.json)
has SHA-256 `5e89357acbc8a44b8c4eba2445d0232d65c1883d6b4c2855581c5f836e1ca5d1`.

A distinct fresh, unenrolled VM received the restricted handoff and restored
the exact source archive once without force. The restore replayed the erasure,
read the surviving local and independent S3 attachments, retained both key
states, and matched all nine invariants. The original synthetic operator login,
visitor-to-agent support loop, all five source-version roles and configured
HTTPS/private WSS passed. The original host root, Caddyfile and exact TLS leaf
matched before update, after update, after erasure and after restore, including
before and after serving. On a later boot the app, S3 fixture, HTTPS, exact leaf
and nine checks passed again. The fixture S3 service initially lacked a boot
enablement; it was enabled and the final clean reboot verified it started.

The [schema-2 case report](2026-12-04-m01-stable-patch-arm64-classic-schema2.json)
has SHA-256 `7aa33ead6f0fd4f27c54938336374b06a3bbbdf263fee1cdf46477c3599738d8`.
Independent readback matched the operation, protective archive, public OCI
identities, all four stages of nine HMACs, distinct VM identities and exact
leaf through reboot. The local validator finds no `stable_patch` case issue.
It exits `2` for the still missing matrix, scenario and separate updater-reboot
gates. This accepts **3/100 native cases**; managed updates remain unqualified
for production. The ordinary restore/reboot does not exercise the separate
`vm_reboot` update scenario, browser-session broadcast authorization, failure
recovery or offsite protective-archive custody. The private handoff and both
disks remain preserved outside this repository.

## December 4, 2026: earlier ARM64/classic patch source observation

The [sanitized source receipt](2026-12-04-m01-stable-patch-arm64-classic-source.json)
records the completed published `v1.7.0` → `v1.7.1` update on a fresh Ubuntu
24.04 ARM64 guest with Docker 29.1.3/classic overlay2 and helper 0.11.0. One
Start reached `succeeded / serving_verified`; the five target application
role IDs differ from the source IDs, the target image identity was observed,
the configured support loop passed, and the protective archive is retained
with local and external attachment disks. The receipt was projected from the
preserved guest's helper and runtime records after the operation. Its SHA-256
is `5af128393b40a36423e25795471188b89aed449cd4179b0832b31c5c0e6828cf`.

That first source's independent restore passed the ordinary archive and data
checks, but Caddy renewed its near-expiry TLS leaf on restore startup. The
strict exact-source-leaf comparison failed, so that pair is **not** an accepted
U8 case. Its source receipt does not contain the nine invariant HMACs; the
separate fresh case above supplies the accepted evidence.

## December 4, 2026: published AMD64 normal-patch smoke on both stores

The [classic receipt](2026-12-04-native-amd64-classic-patch-smoke.json)
and [containerd receipt](2026-12-04-native-amd64-containerd-patch-smoke.json)
record separate fresh GitHub-hosted Ubuntu 24.04 AMD64 VMs with Docker 29.1.3,
Compose 5.8.1 and the published helper 0.11.0. Each performed one normal
`v1.7.0` → `v1.7.1` Start. The exact source and target release/OCI identities,
five fresh target app roles, two unchanged healthy dependency roles, migration
and runtime receipts, retained protective archive hash/size, released hold,
host/PHP configured-origin TLS, authenticated private WSS and reconnected
operator status passed. The terminal operation was `succeeded /
serving_verified` in both image stores.

The receipts were copied byte-for-byte from the [classic run's artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47273794065)
and [containerd run's artifact](https://github.com/adamgreenwell/wayfindr/actions/runs/47279003801)
after checking each `receipt.sha256` sidecar. Their SHA-256 values are
`094474abafdfbf337ee6f7b9ef6e37c51f3da2b4745d8a0c6b7636acbf664875`
and `1efc8dd004cc572b607e800f7ba36c97b837fdb90ddf0aa80f7d62cd53537892`,
respectively. The first containerd attempt and a retry stopped before Docker
setup at the shared unauthenticated GitHub API rate limit. The bounded
read-only token fallback in [PR #1242](https://github.com/adamgreenwell/wayfindr/pull/1242)
was merged and tested, but the passing containerd run records
`public_metadata_access: unauthenticated`, so that hosted run did not exercise
the fallback.

These are deliberately limited normal-patch smoke results. They have one
synthetic owner and migrations, without a populated attachment/erasure/key
fixture, archive export or independent restore, failure/reboot drill, or
browser-session broadcast authorization. They do **not** satisfy a schema-2
U8 matrix case. The two accepted ARM64/containerd cases and the two
ARM64/classic cases documented at that checkpoint made **4/100**. Managed
updates remain unqualified for production.

## December 3, 2026: first populated ARM64/containerd stable-minor case

The [sanitized native receipt](2026-12-03-m01-stable-minor-arm64-containerd.json)
records one ordinary published `v1.6.0` → `v1.7.0` update on a fresh Ubuntu
24.04 ARM64/containerd guest with helper 0.11.0. One Start reached
`succeeded / serving_verified`; five fresh target roles, six additive
migrations, signed HTTPS/WSS and the synthetic visitor-to-agent API support
loop passed. Nine run-keyed logical, binary, key, identity, TLS and proxy
checks matched before and after. After the protected archive, one synthetic
visitor was erased and the latest ledger was retained. A separate unenrolled
VM restored the exact source archive without force, replayed that erasure,
verified surviving local and S3 bytes, and passed the nine checks and support
loop before/after serving. Both VMs had distinct machine and boot IDs.

The [schema-2 case report](2026-12-03-m01-stable-minor-arm64-containerd-schema2.json)
retains the four observed invariant stages. Independent readback matched its
HMACs to the saved native snapshots, its operation and archive identities to
the helper's terminal status, its OCI identities to the source/target image
observations, and the two distinct support-loop summaries and private log
hashes. The corrected validator finds no `stable_minor` case issues. Its
overall exit is `2` because 99 cases, the reboot gate and the full native
matrix remain outstanding. The manual receipt's `matrix_counted: false` is
its pre-review submission state; this review accepts **one of 100** cases.
Managed updates remain **unqualified for production**.

The managed protective archive stayed local and did not contain host Caddy
private state. The separate restore handoff carried integrity-checked Caddy
data, Caddyfile and root material; no helper credential, enrollment or journal
was copied. Browser-session broadcast authorization, real customer data,
offsite archive custody, interruption and failure recovery were not tested.
The historical held operation was not touched.

## October 14, 2026: helper 0.10 exchange, failed-safe preservation and ordinary restore

The [sanitized native checkpoint](2026-10-14-helper010-failedsafe-amd64.json) records a normal idle helper 0.9 → published 0.10 exchange on the fresh AMD64 Source VM. One ordinary v1.4.3 → v1.4.4 Start ended `failed_safe` / `previous_serving_verified` before application mutation, migration or protective backup. The original services and configured origin were verified, with no active operation or owned hold. Two fresh data snapshots, both effective keys and local/remote attachment reads passed. The historical refusal cause remains unresolved; later health-check observations reproduce a normal exec-refusal path without identifying the historical exec.

A separate ordinary v1.4.3 drill passed backup, production erasure, an authenticated survivor-object read before application-key transfer, one normal `RestoreService(path, false)` call and two fresh verifiers. Both keys decrypted, wrong writer keys failed, surviving local/remote binaries were read, and the post-backup erased visitor stayed absent with its ticket scrubbed. Two harness refusals before `RestoreService` remain saved. A read-only capture verified the clean PostgreSQL baseline; the corrected oneoffs used the full 77-name canonical environment, applied only the ten accepted Source names, retained all other values and checked all 86 effective values before Laravel. Root and independent reviews accepted the native results and complete private evidence archive.

After their test purpose was complete and evidence accepted, the fresh pair, both system disks, two stopped server copies and four temporary Mac images were deleted. All eleven older server VMs, held operations, switches, original receipts and shared pristine image were preserved. The sum of the two server cleanup-interval gains was 13.94 GiB of available space; this is not a continuous start-to-end measurement or exclusive filesystem attribution. The Mac images reported 7.24 GiB of allocated storage; physical reclamation is unconfirmed. Private cleanup receipts remain saved beside the archive. [PR #1162](https://github.com/adamgreenwell/wayfindr/pull/1162) prepares the unpublished helper 0.11 exec-settlement correction. Neither that candidate nor the ordinary restore establishes successful managed upgrade or protective-archive recovery. Managed qualification remains **false, with 0/100 scenarios qualified**.

## October 13, 2026: public helper 0.10 runtime refusal and lab reachability

The [sanitized failed-attempt receipt](2026-10-13-v1.4.4-runtime-verification.json)
records the fresh AMD64/classic public v1.4.3 → v1.4.4 attempt with separately
installed helper 0.10. Paired pre-Start continuity audits passed; one ordinary
HTTPS Start returned 202. Native revision 18 is `recovery_required` /
`runtime_verification_failed`, with `mutation_started: true`, five expected
target roles running, no runtime receipt or configuration promotion, and the
hold owned. The local observer stopped on a filesystem save error after 156
HTTP records; a terminal result or bounded poll timeout is not established.

Paired read-only export audits preserve the stable operation trees, journal,
migration receipt and protective archive. The public archive verifier accepted
source SQL, two local attachment bodies and declared key fingerprints. Saved
container/layout and process-readiness checks pass; uncaptured runtime paths,
target data, external objects, delivery, erasure and restore remain unaccepted.

A pure-PHP check in the target web container timed out at TCP establishment;
zero TLS handshakes occurred. Later read-only firewall/routing metadata supports
a current same-bridge-to-host INPUT blocker: Docker DNAT excludes that bridge,
and UFW defaults to DROP with only the Mac's SSH allow. This is a policy
inference consistent with the timeout, not a packet trace or proof of the
historical helper refusal. Certificate trust remains untested by this check.

No firewall/trust repair, Start replay, recovery, helper replacement or hold
release followed the failure. Restore remains held without Source keys,
archive or ledger transfer; all older VMs and held operations remain untouched.
The next fresh lab must admit container endpoint TCP/TLS and configured object
store access before Start. Managed qualification remains **false, with zero of
100 scenarios qualified**; U8/#1115, #1153 and epic #1107 remain open.

## October 12, 2026: v1.4.4/helper 0.10 publication verified

The [sanitized publication receipt](2026-10-12-v1.4.4-publication.json) records
separate root and independent audits of the public Release/assets, complete
source archive, both AMD64/ARM64 OCI chains and stable aliases. Static registry
layer readback also verified the baked version, commit, release manifest and
history on both architectures. No downloaded source or image code was executed
for those checks. The public website has separate provider-completion and
homepage-delivery evidence.

Helper 0.10 remains a separate administrator upgrade. Fresh disposable guests
were created and booted, with their raw provisioning receipts delivered; native
helper exchange, complete application upgrade and ordinary separate-VM restore
remain separate gates. The earlier origin-trust failure and held Restore peer
below remain preserved. Managed qualification remains **false, with zero of
100 scenarios qualified**. Publication and source regressions do not close U8,
#1140, #1153 or epic #1107.

## October 12, 2026: public helper 0.9 origin-trust refusal

The [sanitized receipt](2026-10-12-v1.4.3-origin-trust.json) records the fresh
AMD64/classic public v1.4.2 → v1.4.3 attempt using separately upgraded public
helper 0.9. Exactly one ordinary HTTPS Start ran. Its GET-only observer timed
out at the last reachable API revision 8; separate read-only native captures
found revision 18, `recovery_required` / `origin_verification_failed`, after
migration. All five target roles were running, with no accepted runtime receipt
or configuration promotion.

The guest's default certificate trust rejected the lab issuer with verification
error 20. The same fresh `/up` challenge using the exact captured lab CA, with
hostname and chain verification required, returned a correctly signed held
v1.4.3 response. This establishes a missed host-trust prerequisite; the original
suppressed exception stack remains unavailable. The private export and an
independent public-verifier replay preserve the journal, migration receipt,
source SQL and two local attachment bodies. External objects, target data,
delivery, erasure and separate-VM restore remain unverified.

No trust installation, Start replay, recovery, helper replacement or hold
release followed the failure. The restore peer remains writer-held; older VMs
and held operations remain untouched. [#1153](https://github.com/adamgreenwell/wayfindr/issues/1153)
tracks the unpublished helper 0.10 correction and fresh qualification. Managed
qualification remains **false, with zero of 100 scenarios qualified**.

## October 11, 2026: published helper 0.7 rendered-default refusal

Public [`v1.4.1`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.1)
at `fb16730f7fdc052dadaab1af372d0aa225f70d90` passed exact-main CI,
guarded publication and independent public readback of the Release assets,
source tree, both OCI platform/configuration chains and version aliases.
Its complete public helper `0.7.0` distribution was verified separately;
application image pulls do not replace the host helper.

The [sanitized checkpoint](2026-10-11-rendered-command-default-refusal.json)
records one ordinary HTTPS Start for public `v1.4.0` → `v1.4.1` on a dedicated
Ubuntu AMD64/classic source. The operation remains held at revision 17 with
`recovery_required`, checkpoint `apply_release_intent`,
`runtime_verification_failed` and `mutation_started: true`. The migration
receipt is retained; no runtime receipt or configuration commit exists. The
new web container was created but not started, and the other four source
writers remain stopped. This is a failed managed application attempt.

A completed read-only diagnostic retained two observations and the actual
staged Compose render. Replaying the exact published verifier rejects only
its command and entrypoint comparisons: Compose emits explicit `null` for
both, while Docker uses the target image defaults. Python's `dict.get` keeps
a present null instead of selecting the supplied default. The other ten
layout predicates and the target-container checks pass. This reproduces a
concrete verifier defect consistent with the private creation-intent boundary;
the historical failing call site itself was not traced.

The source correction is an **unpublished candidate**. It must distinguish
missing/null inheritance from explicit empty overrides and retain the other
verification guards. No correction was installed, and no retry, recovery or
hold clearance followed this observation. Archive bodies were not exported by
the diagnostic; post-migration data integrity, target success, post-archive
erasure and ordinary restore remain unproven for this attempt. The separate
restore guest's five-writer hold is preserved; no application-key,
protective-archive or erasure-ledger handoff or ordinary restore ran.

Managed updates remain **not qualified for production use**, with **zero of
100 managed scenarios qualified**. Publication, helper replacement and a
reproduced failure do not qualify application upgrade or recovery. Earlier
entries below retain their original dated identities, claims and limitations.

## October 10, 2026: v1.4.0 application and helper publication verified

Public [`v1.4.0`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.0)
is frozen at `0f4312f8f7bfae7dae556ea547fccda2cf66f43e`.
All five [exact-main CI jobs](https://github.com/adamgreenwell/wayfindr/actions/runs/38086965749)
and the [guarded publisher](https://github.com/adamgreenwell/wayfindr/actions/runs/38098816963)
passed. Independent public verification and a separate raw-evidence audit passed
for the Release, manifest/digest assets, exact source declarations, both
amd64/arm64 OCI platform/config/RootFS chains and `1.4.0`/`1.4`/`latest` aliases.
The release notes retain October 10, the release commit's date; public artifact
verification completed October 11 UTC (October 10 EDT).

The [public-artifact receipt](2026-10-10-v1.4.0-publication.json) binds helper
`0.6.0`/protocol 1, all five modules, provenance files and the normal, legacy
recovery and active-operation bridge administrator CLIs. It deliberately
records no installed helper, baked-image or application behavior claim.
Earlier candidate exchanges retain their original candidate scope.

The real `v1.2.0` → `v1.4.0` minor pair is available for native testing.
Publication does not qualify managed protection/apply, reboot, fault recovery
or separate-VM restore. Managed updates remain **not qualified for production
use**, with zero of 100 managed scenarios qualified. U8/#1115, U9/#1116,
#1140 and epic #1107 remain open.

## October 10, 2026: published helper process-listing refusal

The first ordinary HTTPS Start attempt for published `v1.2.0` → `v1.3.0`,
with installed helper `0.5.0`, stopped at `apply_started` with
`recovery_required` on the dedicated Ubuntu ARM64 Docker 29.1.3/containerd
guest. The durable operation reports `mutation_started: false`, neither hold
owned, and no protective archive. Independent root readback found both the
operation's apply and protection directories absent. Source containers kept
their original IDs and images; the helper process stayed running with its
original PID/start time and zero restarts. This is a failed start observation,
not completed protection, application-upgrade, recovery or restore evidence.
Managed qualification remains false with zero qualified scenarios.

A fresh normal-context application readback matched the current pre-start
fixture baseline: logical data, all four local/remote attachment GETs,
current/previous-key decryption, installation identity and the baseline erasure
ledger. TLS material and proxy configuration matched, and the trusted-CA HTTPS
health check returned 200. That baseline followed an explicit synthetic lab
repair; this comparison does not restore pre-loss continuity or prove recovery.

Read-only `docker top <container> -eo args` failed for all seven running
containers with `Couldn't find PID field in ps output`. The same containers
returned their live commands successfully with `-eo pid,args`.
[Moby's process selector](https://github.com/moby/moby/blob/master/daemon/top_unix.go)
requires a PID column to select container tasks. Published helper `0.5.0`
omits that column in both command-settlement and service-role checks. Its
bounded capture discards stderr, so the operation retains the conservative
generic refusal; the bounded service-journal readback had no entries.

The source correction requests `pid,args` at both call sites. Regression
fixtures now model the daemon refusing a listing without PID, accept each
expected live role, and retain the existing pending-exec, orphaned window,
failed-listing and wrong-role refusals. This candidate does not alter the
published helper, recover the failed operation or qualify the upgrade span.
An independently reviewed native component probe loaded only the two private
candidate modules with the published configuration/API. Seven actual running
containers passed command settlement and all five application roles passed
readiness; all 33 Docker inspect/top calls succeeded. Raw evidence verified
the original runtime bindings, installed published helper, enrollment and
failed operation journal were preserved, apart from its ordinary heartbeat.
This is candidate component evidence, not a completed application upgrade.
Publication, supported helper replacement and fresh native qualification
remain separate gates. No retry, recovery, journal clearance or fixture
erasure was performed for this observation.

## October 10, 2026: v1.3.0 application and helper publication verified

The [public-artifact receipt](2026-10-10-v1.3.0-publication.json) binds release
`v1.3.0`, commit `1bae329c4e349017716827dd0ce26b9ba7f9f2ac`, successful
exact-main CI and guarded publisher, Release assets, both amd64/arm64 OCI
chains, and the `1.3.0`, `1.3` and `latest` aliases. Independent public source
readback also verified helper `0.5.0`/protocol 1, all five modules and the
supported upgrade CLI at that same immutable tag.

This makes the real `v1.2.0` → `v1.3.0` minor-release pair available. It does
not prove image pulls, baked-file probes, installed-helper replacement, managed
protection/apply/fault recovery, restore or any native AMD64 guest behavior.
The application image does not install or upgrade the host helper. Qualification
remains false with zero managed scenarios. The older receipts below retain
their original dated claims and limitations.


## October 9, 2026: published-artifact gate blocked

The read-only preflight checked the actual public `v1.1.0` → `v1.1.1` patch
span. Both release/tag identities, release-manifest bytes and published image
digest assets verified. Neither immutable source tree contains the required
managed updater application/helper contracts. Both roles refused with
`helper_not_published` and exit status `2`.

- [Public declaration receipt](2026-10-09-publication-gate.json)
- [Blocked evidence scaffold](2026-10-09-blocked-evidence.json)

Commands executed from the repository root:

```bash
python3 scripts/smoke/managed-update-vm.py preflight --source v1.1.0 --target v1.1.1 --output /tmp/wayfindr-u8-public-gate.json --evidence-output /tmp/wayfindr-u8-blocked-evidence.json
python3 scripts/self-host/update_vm_evidence.py /tmp/wayfindr-u8-blocked-evidence.json
```

Both commands exited `2`; the validator classified **blocked**, with **zero
executed scenarios** and `qualified: false`. Choose fresh output paths for a
new run: the driver refuses to overwrite receipts.

No image was pulled, VM was provisioned, helper was enrolled/interrupted,
update was started, guest was rebooted, or archive was restored. These receipts
are public-declaration gate evidence, not VM, baked-image, update, backup,
recovery or restore qualification. They contain public artifact identities and
an observer-generated report UUID, without installation credentials or content.

The next published run needs compatible exact source/target releases and fresh
dedicated Ubuntu VMs. Use the [qualification matrix](../../managed-update-qualification.md);
retain independent backup creation and separate-VM restore evidence. U8/#1115
and the epic completion gates remain open.


## October 9, 2026: development candidate rehearsed on two VMs

The [sanitized candidate receipt](2026-10-09-candidate-rehearsal.json) records
actual observations from two independent Ubuntu 24.04.5 ARM64 Parallels guests.
The source checkout was clean at
`3b79fc5c76c37e4756fc11698ae731f0f3243575`. Its image retained the development
identity `1.2.0-dev+3b79fc5c76c37e4756fc11698ae731f0f3243575`; no stable build
version was supplied, and nothing was pushed to a registry.

On both guests, all five application roles used the same actual image ID.
PostgreSQL, the actual production Redis readiness guard, 80 applied migrations,
zero failed jobs, ordinary serving, signed private-nonce delivery through Caddy
and the authenticated API support loop passed. Independent readback confirmed
the current container states, baked identity and image linkage on both guests.
Linux updater fixtures passed 331 tests without skips, including socket peer
credentials. The checked-in real-UID lease fixture also passed all nine checks
against the candidate image's actual baked lease/gate classes.

An ordinary 19,642-byte archive was transferred with matching checksums and
restored on the separate VM using the retained effective keys. The retained
logical snapshots matched; one synthetic local attachment's bytes and one
encrypted operator setting verified. The erasure ledger was empty, so this
establishes no post-archive erasure replay. The source resumed ordinary serving,
and the restored application independently passed realtime and support-loop
checks. The restore VM's app-free baseline was snapshotted before this work;
the snapshot has not yet been reverted or qualified.

This rehearsal exposed and motivated the real Predis reply and cross-UID lease
fixes before publication. Build-network DNS delay, source-clone permissions,
process-list formatting and archive discovery were corrected in the private lab
harness; they are recorded separately from product defects. Raw private logs,
effective keys and synthetic content remain outside this repository.

The procedure used the source-build Compose files, the production
`ManagedRealtimeProbe` and `ManagedApplyCommand::verifyRedis` methods, the
checked-in `scripts/smoke/support-loop.sh`, and the ordinary backup/restore
commands described in [backup-restore.md](../../backup-restore.md). The private
harness supplied synthetic setup and readback assertions; it is not a second
managed-update driver. Reproduce on dedicated disposable guests, preserve the
actual development identity and record fresh guest, image, archive and snapshot
receipts. Later integration commits containing documentation or fixture changes
are separate source identities from this exact rehearsed candidate.

**Managed qualification remains false, with zero executed managed scenarios.**
The read-only admission check classified the development image as ineligible;
enrollment was not invoked. There was no published
source-to-target update, protective custody, helper fault/recovery or reboot
during an upgrade. Public DNS/TLS, browser acceptance, user-session
`/broadcasting/auth`, remote attachments and post-archive erasure replay remain
unverified. U8/#1115 and all applicable matrix gates remain open.


## October 9, 2026: required-bind startup proved across actual guest reboots

The [boot-order receipt](2026-10-09-boot-order-rehearsal.json) records a separate
isolated service/container probe on the same dedicated Ubuntu ARM64 VM. It uses
an independent socket responder and a PHP-only container from the exact
candidate image, with application UID:GID 1000:1000, a required read-only
`/run` directory bind and Docker's `unless-stopped` restart policy. No
application volumes, network access, enrollment credentials or updater
operation participate.

The original ordering passed its initial socket round trip, then failed after
an actual guest reboot. Docker attempted the bind at 4.800656 seconds, before
the helper service could start after Docker and create its runtime directory.
The container remained stopped with the original mount error through 167.38
seconds of uptime, although the helper and socket had become available. No
manual start or recreation occurred during that observation.

With the reviewed tmpfiles rule, normal boot setup created the empty socket
directory before Docker started. Only the rule's runtime pathname was changed
to keep the probe isolated. After a second actual guest reboot, the same
persisted container autonomously started, observed its empty bind before the
helper populated it, and completed a fresh socket nonce round trip before any
intervention. Subsequent helper stop/start preserved the directory's device and
inode and the container's identity/start time. There was no Docker override or
extra ordering unit. Initial boot timestamps were retained separately from the
later helper restart.

The matching enrollment fix installs only the exact reviewed fixed rule,
refuses preexisting rule/runtime artifacts, verifies root:1000 ownership and
mode 0750 before helper enable, and rechecks the directory identity after
authenticated startup. Interrupted enrollment retains its evidence for explicit
recovery. The probe establishes this boot bind prerequisite on normal systemd
ordering; it does not execute the actual enrolled helper/application protocol.
**Managed qualification remains false with zero scenarios.** Published-source
enrollment, idle helper/guest reboot and target-bound interrupted upgrades still
require their own observations. The original development candidate receipt
remains bound to its earlier source/image identity; this host enrollment fix is
validated separately.


## October 9 EDT / October 10 UTC, 2026: first compatible source published

The final 1.2.0 source is `56374e9574ed84616aae430d06589cfe2f0b33a0`.
[Exact-main CI 38006329309](https://github.com/adamgreenwell/wayfindr/actions/runs/38006329309)
passed. [Guarded publisher 38007100329](https://github.com/adamgreenwell/wayfindr/actions/runs/38007100329)
passed. Independent public readback completed at 00:29 UTC on October 10. The
Release published at 00:26 UTC, October 9 at 20:26 EDT; the notes retain their
October 9 date. The public Release is stable and not a draft, GitHub latest is
`v1.2.0`, and `1.2.0`, `1.2` and `latest` image selectors resolve to the same
verified OCI index.

| Public artifact | Verified identity |
| --- | --- |
| OCI index | `sha256:052a2897b503ebfdec4cfba232d2893cd48f3cdadeb3478c4161627d38e01683` |
| amd64 platform manifest | `sha256:5039c0be6e4d0250aadbaf12e4d3df47c7f073d476bf90575a83b3b4aeece8fa` |
| amd64 configuration | `sha256:2766ddb5bcefd2bcb69e6c5e3220eb8f91a17f31bce30b2fb2696b1b8488ccd4` |
| arm64 platform manifest | `sha256:afa4730dd6ad38c2710f6a08258104a94f200eb9df8931b53b59899fc175e15e` |
| arm64 configuration | `sha256:4bd909bcdd9bff20a3842a036134ebf550c5d2951aa501d53424dac00820e1cb` |
| [Release manifest](https://github.com/adamgreenwell/wayfindr/releases/download/v1.2.0/release-manifest.json), 1,111 bytes | SHA256 `2f07858a050a4c602500247d9d27ac7ad01b09e612a9425d5148ae4442aa92f4` |

Both public OCI configuration documents declare raw `WAYFINDR_VERSION=v1.2.0`
and the exact release commit; the manifest and OCI version label are canonical
`1.2.0`. These public configuration reads do not prove the bytes under
`/etc/wayfindr` or execute an installed application.

ARM64 never-started-image verification passed for baked `v1.2.0`, full
`56374e9574ed84616aae430d06589cfe2f0b33a0` commit, the byte-identical
1,111-byte manifest and canonical builder history.
The probe was created without starting, used no network or mounts, and verified
the named user/group UID/GID 1000. Local Config/rootfs matched the public ARM64
configuration; RepoDigest/Descriptor bound the official OCI index.

[Actual source and ordinary-recovery receipt](2026-10-10-published-source-and-ordinary-restore.json): official
ARM64 installation, supported optional enrollment, idle helper restart and
autonomous idle guest reboot passed. The tagged installed distribution and
helper code matched. All five application roles used UID/GID 1000 on the exact
official image; PostgreSQL, production Redis, PHP 8.4.26, 80 applied migrations
and zero failed jobs were verified. Authenticated application/helper
capabilities/status/history used protocol 1/helper 0.4.0; only web had the
read-only runtime mount.

Helper restart preserved container IDs, runtime-directory inode and
credential/config/source fingerprints with a new generation. Real idle guest
reboot preserved all eight container IDs, with seven services running and the
completed storage-init container. Initial read-only boot observations preceded
intervention; tmpfiles completed before Docker and helper startup. Private
WebSocket nonce and authenticated API/operator/runtime checks passed again.
No operation or hold existed. Exact probe ID/name absence was read back after
boot. These installed-VM observations are ARM64/private HTTP only; they do not
establish TLS or user-session broadcasting authorization.

Ordinary archive/restore on a separate clean, unenrolled ARM64 guest also
**passed without force**. The fixed pre-erasure archive is 21,391 bytes, SHA256
`6aeae349566289fdc766471aa2e4b12315e576015c02f8e160dac95029d28539`.
The real latest nonempty ledger (one committed entry) was installed before
restore. The effective current key was installed before first application
start, retaining fresh DB credentials and restore origin; there were no
previous keys, so rotation was not exercised.

The exact returned erasure receipt bound the restored row/account/site/public
key/lineage and positive SYSTEM replay audit event. One contact, conversation,
message, attachment and ticket scrub were verified; the post-archive source
erasure event was absent from the dump. Survivor logical rows/local binary,
persisted setting and encrypted setting decryption matched the pre-erasure
archive binding. Target rows/local binary remained absent, archived ticket
personal fields were scrubbed, and pending/unreadable/outstanding ledger work
was clear. The read-only sequence query and a distinct post-up API contact
proved erased IDs were not reused. Five official runtime roles, PostgreSQL,
production Redis, private nonce and authenticated API/operator checks passed.
Erasure used the production service, not the dashboard confirmation flow.
No preparation or synthetic receipt stands in for either actual VM run.

The actual Docker 29/containerd guest reports the OCI index digest as local
image `.Id` and container `.Image`, while the verified public configuration
digest is a separate identity and not a usable local image address. The initial
private probe stopped at that identity mismatch; a bounded probe correction
verified source identity without changing the published image or product.
Published managed artifact verification/apply retain configuration-digest assumptions,
tracked as execution blocker [#1131](https://github.com/adamgreenwell/wayfindr/issues/1131).
This is not evidence of an attempted managed operation. Private controller
refusals were retained: initial image/User assumptions, JSON stdout parsing
after actual enrollment success, and a 12-character versus full candidate-ID
comparison. Bounded controller corrections resumed the existing installation
without rerunning enrollment or manually rescuing the rebooted stack. These
verification issues do not establish a product reboot failure.

The affected code is installed in the host helper. Managed apply replaces the
application image/overlay and installation image/configuration binding; it does not replace helper
code. Enrollment refuses existing helper artifacts, and terminal upgrade refuses
enrolled hosts. A newer application image alone therefore cannot repair an
already-enrolled 1.2.0 Docker 29 source. Keep that span unqualified until a
supported, ownership-aware, byte-verified helper upgrade preserves enrollment
identity, credential, journal, locks and recovery state while refusing active or
partial work, or qualify a real newer published source freshly enrolled with the
fixed helper. Manual helper overwrite, marker deletion, store switching and
silent enrollment overwrite are not supported recovery paths.


This first source is distinct from the development-candidate and isolated
boot-order receipts above. Source installation/idle reboot and ordinary restore
do not qualify target-bound protection, apply, interrupted migration or reboot
during an active update. Those require a real newer compatible published target.
Managed qualification remains **false with zero scenarios**. U8/#1115,
U9/#1116 and epic #1107 remain open. Preserve all preceding dated evidence and
append the reviewed actual result rather than rewriting its artifact or scope.


## October 9 EDT / October 10 UTC, 2026: Docker 29 helper recovery candidate

The [sanitized helper-recovery receipt](2026-10-10-docker29-helper-recovery.json)
records an actual interrupted-CLI recovery and artifact-component rehearsal on
a new disposable Ubuntu ARM64 VM with Docker 29.1.3 and the containerd image
store. The running application remained the exact public `v1.2.0` image. The
five-module candidate bundle came from
`6a9b834eb7c1d77efc3caa2f4cef0e974cbefc74`; the receipt binds its exact bundle
hash and the separately frozen helper-upgrade CLI hash. Earlier lab VMs were
preserved.

An explicit `recover` of the retained candidate transaction freshly froze the
published `0.4.0` helper and persisted a new `frozen_idle` record for that same
transaction. The external fault controller killed that
frozen helper through `cgroup.kill` and paused the upgrade CLI for 6.5 seconds,
beyond the service's five-second restart delay. The service remained inactive
with MainPID zero and the same executor generation. Its canonical
`Restart=on-failure` policy stayed unchanged; typed systemd metadata recorded
the effective `ExecCondition` exiting `1`, blocking automatic restart.

The controller then killed the paused CLI. An ordinary upgrade attempt refused
with `upgrade_unavailable`, `recovery_required: true` and the unchanged
transaction identity. Explicit `recover` with that same transaction UUID and
reviewed bundle completed the `0.4.0` → `0.5.0` replacement. This records recovery
after an actual CLI interruption; an uninterrupted fresh upgrade remains a
separate observation.

The published application's real PHP `HostUpdaterClient` authenticated the new
helper through protocol `1` and HMAC. Enrollment identity, credential and
configuration, state/runtime/lifetime-lock identities and durable journal
operations were preserved. All eight application container IDs stayed the
same: seven services remained running and storage-init retained exit `0`. The
complete old `0.4.0` code generation remained retained; the transaction and stop
marker cleared through the supported procedure.

On that same candidate, actual `Artifacts.prepare` and read-only retained
`verify` passed against independently downloaded public `v1.2.0` release
metadata and image bytes. Artifact schema `2` kept index, selected platform,
raw configuration and observed local image identities distinct. Complete
Config/RootFS comparison, the selected container manifest and baked
version/commit/manifest/history passed through the never-started, network-disabled
probe without installation mounts. No newer application target or managed
operation was created.

Native observations exposed legitimate `0700` code directories under a
restrictive root umask and systemd 255 automatic restarts skipping
`ConditionPathExists`. The reviewed candidate preserves the safe directory mode
and uses the verified `ExecCondition` guard. A private observer assertion also
initially reported `pending_not_refused`: it expected a dedicated pending reason
instead of the actual safe `upgrade_unavailable` refusal. Only the harness
continuation was corrected before explicit recovery; the frozen CLI and
transaction stayed unchanged. Private logs and host authority remain outside
this repository.

This is ARM64/containerd candidate helper-lifecycle and current-release component
evidence. The `0.5.0` distribution is not published; the public `v1.2.0` helper
remains `0.4.0`. Managed qualification remains **false with zero managed
scenarios**. A real newer compatible application release and all 100 native
architecture/image-store scenario cases remain required. This run does not
establish managed protective custody, application apply/migration, an
active-update reboot, native interruption during directory exchange, historical
terminal apply recovery, or the other native/store combinations. U8/#1115,
U9/#1116 and epic #1107 remain open.


## October 10, 2026: clean helper upgrade and atomic-exchange recovery

The [sanitized lifecycle receipt](2026-10-10-helper-lifecycle-rehearsal.json)
records two native trials on one new disposable Ubuntu 24.04.5 ARM64 VM with
Docker 29.1.3/containerd. The application and enrolled source helper were the
exact public `v1.2.0`/`0.4.0` distribution. The target was the unchanged merged
`0.5.0` helper at `7b0cbb43bc3d9dbc2d4c97072d3b92e220cbbdae`, with the exact
five-module bundle and upgrade CLI already bound in the prior receipt.
No product correction was required.

The clean uninterrupted upgrade passed. Its evidence was exported before
restoring only that VM's own clean, powered-off published-source snapshot and
freshly verifying the second trial's `0.4.0` baseline. These are two trials on
one VM; earlier lab VMs remained preserved.

For the second trial, a private ptrace controller matched the unmodified CLI's
actual ARM64 `renameat2` entry, both `AT_FDCWD` descriptors, exact installed and
staging paths and `RENAME_EXCHANGE` flags. The syscall-exit stop reported zero
without error; all five module bytes and directory inodes had exchanged while
the unchanged transaction still recorded `staging`. The controller killed and
reaped only its owned stopped CLI without resuming it. The parent-directory
fsync and next transaction write had not been reached. Fault-state evidence
was exported before recovery.

Beyond a 6.5-second wait, the old helper remained inactive with MainPID zero and
the canonical `Restart=on-failure`/five-second delay unchanged. Ordinary upgrade
refused with recovery required and the same transaction without mutation;
explicit `recover` with that transaction and bundle completed replacement.
Both trials preserved all eight container IDs/PIDs/start times/restart counts,
nine authority/configuration files' bytes/inodes/metadata,
runtime/state/lifetime-lock identities, code owner/group/mode `0700`, and journal
ownership/mode and all non-heartbeat/generation fields. The published PHP client
authenticated the new helper through HMAC with a new executor generation;
the full old code remained retained and transaction/stop markers cleared.

Nine single-row account/user/site/visitor/conversation/message/ticket/attachment/
operator-setting fixtures, a persisted site setting, a 65,613-byte binary
containing every octet value and raw encrypted-setting ciphertext survived both
trials. Fresh PHP processes verified data and decryption with the unchanged
effective current key and zero previous keys. Rotation was not exercised.
Raw authority, ciphertext, installation/guest identities, container IDs and
configuration fingerprints remain private.

This is same-kernel process-crash recovery after successful exchange and before
the parent-directory fsync. It does not establish power-loss durability or
reboot recovery. Historical terminal managed-apply custody and the other native
architecture/image-store combinations remain unobserved. The merged helper is
unpublished; no newer application target or managed protection/apply/migration
ran. Managed qualification remains **false with zero of 100 managed cases**.
Keep #1131, U8/#1115, U9/#1116 and epic #1107 open. Preserve the earlier dated
receipt and its distinct recovery/artifact-component observations above.
