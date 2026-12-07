# AMD64 M06 disposable VM harness

The main-only `m06-amd64-failure-qualification.yml` workflow runs four separate
published-artifact drills: `disk_failure` and `backup_failure` on each Docker
image store. Each drill starts with a fresh Ubuntu 24.04 AMD64 KVM source guest,
then restores the clean recovery operation's exact retained archive on a
distinct fresh guest. The private handoff, keys, logs, and source disks stay
inside the disposable workflow. Only allowlisted JSON receipts are uploaded.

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
