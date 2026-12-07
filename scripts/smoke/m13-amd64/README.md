# M13 AMD64 recovery qualification harness

The `m13-amd64-recovery-qualification.yml` workflow is deliberately manual and
main-only. Each store and fault combination gets a fresh Ubuntu 24.04 AMD64
source VM and a separate restore VM. The source installs published v1.7.1,
upgrades the published helper to 0.11.1, and plans published v1.7.2. The
worktree only supplies qualification code; it is never mounted into the guest
as application or helper code.

The default `fault: all` dispatch runs all six store/fault combinations.
Choosing `fault: stale` runs only the classic and containerd stale-service
jobs, each with fresh guests. The selection is made in the workflow matrix;
the main-only guard and evidence checks are the same for both choices.
The `store: both` default preserves that matrix. Choosing `store: classic` or
`store: containerd` limits either fault choice to one store, so `fault: stale`
with one store dispatches one diagnostic job.

The first [six-case run](https://github.com/adamgreenwell/wayfindr/actions/runs/47733440038)
passed both origin and both realtime cases, while both stale cases failed at
the held probe before public artifacts. The bounded held-stage diagnostic is
now merged; a new `stale` dispatch will exercise it without repeating the
four passing cases.

The [fresh stale-only run](https://github.com/adamgreenwell/wayfindr/actions/runs/47752508714)
on main `f24f9abf643e035037f1b61a4bf6b54b643cf60b` passed the arm stage
in both stores, then failed at `m13_held` with the bounded
`M13_HELD_STAGE status_poll` marker. Neither job uploaded a public case.
The original held-probe marker cannot distinguish a status-read failure from
an unexpected terminal operation. The next diagnostic exports only fixed
reason, exception-class, and watcher-stage codes; its private status and
traceback stay on the disposable guest. Do not retry either failed operation
or count a stale-service cell from this run.

The [classic-only stale diagnostic](https://github.com/adamgreenwell/wayfindr/actions/runs/47784830533)
on exact main `3074727b10069a5f029f4133ae562b157737fce5` stopped even
earlier, before the fault: the operator Plan settled
`blocked/prepare_started/prepare_failed`. It uploaded no public case, and
that fixed state does not identify the preparation cause. For this exact
unstarted classic failure on the published v1.7.1 to v1.7.2 pair, the next
diagnostic verifies operation and source-role custody, runs one separate
read-only published CLI Plan, then verifies unchanged custody. Only a fixed
status and reason code may leave the guest. It never retries the original
operation, cannot accept the diagnostic as a case, and does not count the
failed run.

The next [classic-only stale run](https://github.com/adamgreenwell/wayfindr/actions/runs/47791929518)
on main f1a4412930c04efd2793e6b80dbfd3c0d6979c0c passed Plan and
fault arm, but Start succeeded while the asynchronous queue watcher had
recorded stop intent without a completed stop. The held probe correctly
rejected terminal success; no public case was uploaded. The disposable
guest now binds a one-shot gate over the helper's Docker binary. It verifies
the exact target queue's operation, image, project, and role, stops it
synchronously when the helper invokes its queue runtime receipt, then passes
that unchanged Docker command to the real binary. The gate is removed and
the original binary is verified before same-operation recovery. The held
probe and schema builder require a completed stop receipt; a failed gate
cannot count as a case. The published updater uses PrivateTmp, so the gate
writes its root-owned receipts under the shared updater runtime directory
in /run. Only after observing the held operation does the host probe
validate and import those bounded receipts into its private proof directory.

The following [classic run](https://github.com/adamgreenwell/wayfindr/actions/runs/47821397657)
on main `213acb1c76fd00d00be5102979aea75ac09f613c` passed Plan, then failed
while arming the fault before Start. It produced no public artifact or cell.
The guest copy had preserved the upload user's ownership on the wrapper,
which fails the arm guard that requires a root-owned executable. The public
log does not establish which arm check failed. Stale-service staging now
sets only the wrapper to root ownership and mode 0500. Before Start, the arm
preflight verifies the wrapper's metadata and exact bytes inside the helper's
mount namespace, then invokes a read-only Docker version check with the
helper's restricted credentials. Future arm failures emit one fixed stage;
the underlying command output and traceback remain private.

The [classic rerun](https://github.com/adamgreenwell/wayfindr/actions/runs/47837583547)
on main `9a6cad6176d58c4610078e65e10c50c0a0a69655` passed the held fault,
same-operation recovery, separate restore, and cold-boot steps. The report
builder then raised `NameError` at its original Docker digest check. The job
retained its bounded source and restore receipts but produced no schema-2
case. The builder now defines the lowercase SHA-256 matcher used by that
check. Accepting the receipts still requires independent evidence review and
a separate evidence PR.

The three faults have separate boundaries:

- `stale`: stop only the newly created target queue container during runtime
  verification. The queue stop completes before its runtime receipt command
  executes. The same container ID is restarted before explicit recovery.
- `origin`: keep normal `/up` on the held target at 503 while a signed `/up`
  request receives a cached 200 without challenge proof. The source signed
  route is proven healthy before Start. Restore the original Caddyfile before
  recovery.
- `realtime`: return 503 from `/app/*` while the source `/up` remains 200.
  The target helper's private nonce probe must refuse success. Restore the
  original Caddyfile before recovery.

Each run requires `recovery_required` on the original operation, both holds,
archive custody, and a migration receipt before repair. A direct fixture check
reads the held target data. `recover-apply` must succeed on that same operation;
the target role IDs, migration receipt, and archive stay bound. The updated
source then passes the support loop, nine invariant snapshot, configured
private WSS probe, and a real agent-session `/broadcasting/auth` check with an
unauthenticated refusal. A separate VM restores the original archive, repeats the
snapshot and WSS checks, and passes a cold boot with a changed boot ID.

Only bounded JSON receipts enter the public artifact directory. The credential,
fixture source values, Caddy private state, protective archive, and handoff
remain inside disposable guests and the private runner work directory. The
schema-2 report is a **proposed single cell**: its local validator must have
only the four expected global matrix issues, and the summary records zero
accepted cases until evidence review. After this selector merges and main CI
passes, dispatch only the stale jobs and review each public receipt
independently. The failed original jobs add no cases.
