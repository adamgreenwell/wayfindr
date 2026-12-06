# AMD64 M07 request qualification harness

The main-only workflow `m07-amd64-requests-qualification.yml` proposes four
M07 cells: `duplicate_requests` and `conflicting_operations` on classic and
containerd. Each cell starts with a fresh Ubuntu 24.04 AMD64 KVM source VM,
installs the exact published `v1.7.0` release, enrolls the published helper,
and updates to published `v1.7.1`. It reuses the M01 source fixture, observer,
offsite protective archive, independent fresh restore VM and cold-boot checks.

The duplicate probe replays one Plan request, starts and cancels that operation
with a replayed Cancel identity, and proves that no archive or migration was
created. It then prepares a new operation, replays its Plan identity, completes
one update, and replays its Start identity after terminal success. The conflict
probe submits a different Plan identity immediately after the original Start
is accepted, observes `409 helper_refused:operation_busy`, and then lets the
original operation finish. Both probes verify source role IDs, nine run-keyed
invariants, configured HTTPS, support flow and private WSS during refusal.
They require one accepted Start, backup, migration intent, migration
verification and archive for the successful operation.

Only bounded JSON receipts are uploaded. Operator credentials, cookies, full
helper state and the archive remain inside the disposable run. The workflow
produces proposed schema-2 cases; no matrix cell is accepted until a main-only
KVM run and independent evidence review. The shared M01 Caddy restore custody
path must be repaired before launching this workflow.
