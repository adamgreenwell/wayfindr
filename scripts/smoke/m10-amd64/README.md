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

The copied M10 harness is made root-owned before the published observer writes
private receipts beneath it. The gate exchanges its signals through the
helper's shared `/run/wayfindr-updater` runtime directory, which remains visible
with `PrivateTmp=true`; its original Docker binary copy is executable from
`/usr/local/bin`. The controller verifies the wrapper inside the helper's mount
namespace before starting the operation and verifies the original binary there
after the helper restart.

The early controller carries a private session cookie and bounded 300-second
authorization expiry between its separate operation workdirs and the final
operator Plan. The published server still checks the recent proof for each
write; the harness renews it near expiry instead of spending the shared
one-minute operator throttle budget on every step. If early restart checks fail,
only fixed stage, reason, and (for the nested second Plan) allowlisted step,
HTTP, and terminal-state codes leave the guest. The raw subprocess output,
cookies, operation IDs and helper journal stay private. An ambiguous failed
Plan is not retried on the same VM.

After adoption removes the scoped Actions token, the source web container
makes one anonymous GET to the fixed `v1.7.2` release API endpoint and discards
the body. It requires at least 44 core requests remaining after that probe:
up to 22 for three real M10 operations, up to two for a failed Plan's read-only
diagnostic, and 20 for other users of the public egress. A low budget permits
one wait for a verified reset within 65 minutes and one fresh probe. Unknown
or still-low budget stops before the first Plan; the probe does not supply
metadata to the published planner or replay a Plan or Start. Concurrent users
can still consume the shared quota, so a later planner refusal fails the case.

The earlier protected operation leaves a stopped source-image backup one-off.
Cleanup binds it to the same operation and checked archive digest, then removes
the separately captured stopped target-image assessment one-off. After checking
that the archive and source roles survived, it removes only that exact stopped
backup one-off. It verifies the archive again and requires exactly the same five
serving source container IDs with no one-offs before the published observer's
Plan snapshot. The public cleanup receipt records both removed one-offs and
their checked identities; later M10 steps use the archive and receipt, not a
live backup one-off.

For both held one-offs, the PostgreSQL lock waiter must come from that exact
container's inspected address on its shared database network. The assessment
one-off must also run the verified published target image. An unrelated blocked
database client cannot satisfy the held-one-off checks.

The source VM then verifies nine populated invariants, fresh target roles,
signed origin, private WebSocket and support. The inherited M01 path carries
the exact retained source archive to a distinct fresh VM, restores without
force, verifies the source data and runtime, and checks them again after a
cold boot. Private cookies, raw logs, keys and archives stay inside the VM
handoff; only bounded receipts are uploaded.

The workflow must be dispatched from `main` only after the shared M01 restore
custody issue is cleared. A passing run yields proposed AMD64 cells for
independent evidence review; it does not update the accepted matrix itself.
