# AMD64 M10 helper restart harness

The main-only workflow runs one cell per Docker image store on a fresh Ubuntu
24.04 AMD64 source VM. It installs published `v1.7.1`, upgrades the enrolled
helper to published `0.11.1`, and plans `v1.7.2`. The guest controller records
three distinct operations:

1. Interrupt the helper at `prepare_started`; explicitly reconcile the same
   journal to `blocked / interrupted_prepare` without a mutation.
2. Hold the real assessment one-off on the disposable PostgreSQL `migrations`
   relation after archive custody, interrupt at `data_protected`, release the
   synthetic lock, and explicitly recover to verified source serving.
3. Bind-mount a one-shot gate over the guest's Docker CLI to hold only the
   exact named migration call before a one-off exists. At `migration_intent`,
   acquire the PostgreSQL relation lock, release the gate, and verify that the
   target-image one-off waits on that lock. Restore the original Docker binary,
   interrupt the helper, then release the lock. Verify the same one-off and
   complete migration receipt before and after explicit recovery to target
   serving, with one durable intent event. The published target has no pending
   DDL; this covers the migration command boundary and durable intent.

The source VM then verifies nine populated invariants, fresh target roles,
signed origin, private WebSocket and support. The inherited M01 path carries
the exact retained source archive to a distinct fresh VM, restores without
force, verifies the source data and runtime, and checks them again after a
cold boot. Private cookies, raw logs, keys and archives stay inside the VM
handoff; only bounded receipts are uploaded.

The workflow must be dispatched from `main` only after the shared M01 restore
custody issue is cleared. A passing run yields proposed AMD64 cells for
independent evidence review; it does not update the accepted matrix itself.
