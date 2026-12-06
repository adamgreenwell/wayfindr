# AMD64 M08 long jobs qualification harness

The two `workflow_dispatch` entries run on `main` only, one with Docker's classic
`overlay2` image store and one with its containerd snapshotter. Each starts a
fresh Ubuntu 24.04 AMD64 KVM source VM, installs the published `v1.7.1`
distribution, upgrades the enrolled helper to published 0.11.1, and reviews
`v1.7.2` through the authenticated operator surface.

The source VM creates a disposable PostgreSQL probe table. Its first transaction
inserts a row and stays active for 200 seconds, across the 120-second drain
deadline. The harness checks the actual backend PID, held fence, stopped source
roles, HTTP status, backup exit 79, absent archive, absent migration, and
`recovery_required / drained`. Once the same backend exits and the row commits,
an explicit `recover-apply` must return to verified previous-source service.
After recording that recovery, the harness checks the exact stopped exit-79
backup one-off, its Compose labels and source image, the absence of an active
operation, and the original five running role IDs. It removes only that
disposable one-off before the next Plan so the unchanged published observer
sees one regular web service. A bounded cleanup receipt records this boundary.

A separately reviewed Start uses a second 70-second transaction. It checks the
backend is still active after drain, with no archive yet, then waits for its
commit. The published target must finish at `succeeded / serving_verified`
with retained source protection, verified migration, five fresh pinned roles,
configured HTTPS, support, private WSS, and the nine synthetic invariants.

The exact retained archive, effective keys, latest erasure ledger, and original
TLS/proxy custody go to a second fresh VM for an ordinary no-force restore.
That VM checks the nine source-matched invariants, five source roles, support,
private WSS, and both committed probe rows before and after a cold boot.
Only bounded JSON receipts are uploaded; private credentials, raw logs, disks,
and the handoff stay within the disposable run.

The shared M01 independent-restore Caddy custody path must pass its separate
diagnosis before these workflows are dispatched. A passing harness PR adds no
matrix cells. Both AMD64 M08 cells require main-only VM evidence and independent
review before acceptance.
