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
3. Hold the named migration one-off after `migration_intent`, interrupt the
   helper, release the lock, verify that the one-off completed once while the
   journal stayed held, and explicitly recover the same operation to target
   serving. The published target has no pending DDL; this covers the migration
   command boundary and durable intent.

The source VM then verifies nine populated invariants, fresh target roles,
signed origin, private WebSocket and support. The inherited M01 path carries
the exact retained source archive to a distinct fresh VM, restores without
force, verifies the source data and runtime, and checks them again after a
cold boot. Private cookies, raw logs, keys and archives stay inside the VM
handoff; only bounded receipts are uploaded.

The workflow must be dispatched from `main` only after the shared M01 restore
custody issue is cleared. A passing run yields proposed AMD64 cells for
independent evidence review; it does not update the accepted matrix itself.
