# AMD64 M11 VM reboot qualification harness

The two `workflow_dispatch` entries are main-only and use fresh Ubuntu 24.04
AMD64 KVM guests, one Docker classic and one containerd. They install the
published v1.7.1 source, upgrade the enrolled helper to published 0.11.1,
and review the published v1.7.2 target through the authenticated operator
surface. The checked-out harness only observes and coordinates the published
helper; it does not replace its executable or journal.

Before the single authenticated Start, a guest watcher reads the durable
journal. At `target_restart_intent` it sends SIGSTOP to the disposable guest's
helper, then verifies that the exact operation still owns maintenance and
protection, migration is verified, one migration intent is recorded, no
replacement creation intent exists, and the retained archive matches its
recorded SHA-256. With the helper stopped, the watcher waits up to 120 seconds
for any already launched Compose child and the named fence oneoff to settle.
It records the five stopped source container IDs and the absent or completed
fence before allowing reboot. If it misses that boundary, the run fails closed.

The host then reboots **the same source VM and disk**. It requires the boot ID
to change while the machine ID stays fixed. After the published helper starts
a new generation, two status reads must show `recovery_required` at the same
checkpoint with custody and holds retained. Only then does the guest request
one explicit `recover-apply`, after checking that systemd started both the
helper and Docker and that the five source containers and fence retain their
pre-reboot states. The final operation must succeed with the same
migration receipt, one migration intent, verified target roles, origin,
support loop, private WSS, and all nine synthetic invariants.

The exact retained source archive, effective keys, latest erasure ledger,
and original TLS/proxy custody go through an integrity-checked private handoff
to a **different fresh VM** for ordinary no-force restore and a separate cold
boot. Only bounded JSON receipts leave the disposable guests. No credentials,
raw logs, disk images, or private archive are uploaded.

A passing harness PR adds no U8 matrix cell. The M01 restore Caddy custody
diagnosis must pass, followed by both main-only M11 VM runs, evidence review,
and merged-main CI before either AMD64 cell can be accepted.
