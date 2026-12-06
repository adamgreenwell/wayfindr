# Independent managed-update operator handoff

This is a preparation worksheet for [U9 / #1116](https://github.com/adamgreenwell/wayfindr/issues/1116),
not a completed acceptance result. A person who did not author the updater must
perform the enrollment, browser update, reconnect and bounded recovery on
disposable supported VMs. Authors or automation may provision the starting VMs,
but their own runs cannot be recorded as this human result. Keep the wider
[U8 matrix](managed-update-qualification.md) and production gate separate.

Use the published `v1.7.0` source and `v1.7.1` target for this handoff. Their
release commits are `4b9c621da22c8528173fb585d324ba4afd958f19` and
`c47a3d6f342d4ba98c11b1e7353942320b45f0ec`; their official OCI indexes
are `sha256:d7e7903b0cbfcc6e7f5c29f72cd673e73baca136c4940c049083f7aa6e2c2840`
and `sha256:7c9a2ded545981b0ec99377cb4ee24799212482c4f22045ccde4b539663643d1`.
The source distribution contains helper `0.11.0`, protocol `1`. Review the
[source release](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.7.0)
and [target release](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.7.1)
before acting. This exact ARM64/classic patch span has a bounded
[VM update and restore result](evidence/managed-update/2026-12-04-m01-stable-patch-arm64-classic-schema2.json).
The reversible host-trust refusal and same-operation recovery were separately
[observed on these releases](https://github.com/adamgreenwell/wayfindr/issues/1153).
Those automated and author-led observations do not stand in for the person here.

## Handoff prerequisites

The coordinator supplies three separate, disposable Ubuntu 24.04 ARM64 VMs with
Docker Engine, the classic `overlay2` image store, Compose, systemd, and the
requirements in the [managed updater runbook](managed-updater.md#supported-enrollment).
Each begins with an **unenrolled, already serving**, official installer-managed
`v1.7.0` stack at a root-owned path such as `/opt/wayfindr`, a real configured
HTTPS origin, and synthetic data only. Record who provisioned each VM and how
the source version, release commit and image were verified. Do not reuse an
updater author's retained operation or private harness state.

Give the operator their own platform-operator login, MFA when configured, root
host access, and the public runbook. Arrange a browser that reaches the origin.
For the recovery VM (B), the configured origin must use a **test-only** lab CA with
public certificate at
`/usr/local/share/ca-certificates/wayfindr-u9-lab.crt`. Normal host trust and
both application images must verify that origin before the drill. Keep the
certificate and private key custody separate; only the public certificate is
moved below. Do not use this fault on a shared host or a certificate needed by
other services.

Before either Start, the operator independently checks the running source and
configured-origin `/up`, reads the release notes and actions, confirms the
backup destination and its offsite status, and confirms private custody of the
effective `APP_KEY`, any previous keys, remote attachment access and latest
erasure ledger needed for a restore. Keep those values private. An archive hash and offsite
copy alone do not prove a restore. If enrollment, image identity, TLS, storage
or authority is uncertain, stop and record the refusal without changing
ownership or bypassing a guard.

## A. Enroll, update once and reconnect

On the first VM, the human operator observes the unenrolled update guidance
before enrolling. Stage the running source's reviewed distribution, check its
full commit, and follow the **existing installation** path in
[Enroll an official installation](managed-updater.md#enroll-an-official-installation).
Use this source path in place of that runbook's `v1.7.1` example. Run each
block separately; a failed check is a stop condition:

```bash
(
set -euo pipefail
sudo git clone --depth 1 --branch v1.7.0 https://github.com/adamgreenwell/wayfindr.git \
  /root/reviewed-wayfindr-v1.7.0
test "$(sudo git -C /root/reviewed-wayfindr-v1.7.0 rev-parse HEAD)" = \
  4b9c621da22c8528173fb585d324ba4afd958f19
)
```

Review the complete staged distribution before running its code as root. Check
the installation's ownership requirements, then enroll using the exact staged
source. The repeated commit check gates the privileged action:

```bash
(
set -euo pipefail
test "$(sudo git -C /root/reviewed-wayfindr-v1.7.0 rev-parse HEAD)" = \
  4b9c621da22c8528173fb585d324ba4afd958f19
sudo /usr/bin/python3 /root/reviewed-wayfindr-v1.7.0/scripts/self-host/enroll-updater.py \
  enroll --install-dir /opt/wayfindr
)
```

Review the generated `/opt/wayfindr/compose.updater.yml` against the runbook
before activation. Activation recreates the web container; perform it in the
maintenance window, then compare both status views:

```bash
(
set -euo pipefail
cd /opt/wayfindr
sudo /usr/bin/docker --host unix:///var/run/docker.sock --config /etc/wayfindr-updater/docker \
  compose --env-file .env -f compose.yml -f compose.updater.yml up -d web
sudo /usr/local/bin/wayfindr-updater status --json
sudo /usr/bin/docker --host unix:///var/run/docker.sock --config /etc/wayfindr-updater/docker \
  compose --env-file .env -f compose.yml -f compose.updater.yml exec -T web \
  php artisan wayfindr:updater-status --json
)
```

Confirm host and authenticated application status agree on the installation
identity, helper `0.11.0`, protocol `1`, and no active operation. An enrolled
stack uses the managed updater; do not run the terminal upgrade on this VM.

In **Operator → Updates**, review exact target `v1.7.1`, record the operation
UUID and approved plan, and choose **Start update once**. After the Start is
accepted, close or disconnect only the browser. Reconnect, sign in if needed,
and reopen that same operation from history. Record the last confirmed stage
seen before loss and the first stage seen after return. Do not send another
Start because a response or progress view was uncertain. If the UI is down,
use the runbook's read-only host status and logs with the same UUID.

Require `succeeded / serving_verified`, no error, both holds released, and a
serving **Operator → Overview → System identity** showing target `1.7.1` and
its published commit. Record whether the five service roles, configured signed
origin, private realtime path, support flow and synthetic data are usable. A
green web health check by itself is not a target-verification result.

## B. Recover a bounded failed update

Use the second VM at the same published source, freshly enrolled by the human
operator. First prove the configured origin passes normal host TLS trust and
the source is serving. Prepare and review a new `v1.7.1` Plan while trust is
intact; record its distinct operation UUID. Set these shell variables from the
observed installation and Plan before running the commands below:

```bash
read -r -p 'Configured Wayfindr HTTPS origin: ' origin
read -r -p 'Prepared operation UUID: ' operation
```

The coordinator must have arranged
the test-only CA described above. Remove **only that public lab CA** from the
disposable host's trust store after Plan and before the single Start:

```bash
(
set -euo pipefail
sudo test -f /usr/local/share/ca-certificates/wayfindr-u9-lab.crt
sudo test ! -e /root/wayfindr-u9-lab.crt
sudo mv /usr/local/share/ca-certificates/wayfindr-u9-lab.crt /root/wayfindr-u9-lab.crt
sudo update-ca-certificates --fresh
)
```

Check that ordinary host TLS now fails with curl's **certificate verification**
exit code `60`, while the same origin still returns HTTP 200 when explicitly
pinned to the retained public lab CA. Stop and restore trust if either
observation differs. Do not disable peer or hostname verification:

```bash
(
set -euo pipefail
if curl -q --noproxy '*' --fail --silent --show-error --output /dev/null \
  --max-time 10 "${origin%/}/up"; then
  printf 'Expected a lab-CA trust refusal. Restore trust and stop.\n' >&2
  exit 1
else
  test "$?" -eq 60
fi
response="$(sudo curl -q --cacert /root/wayfindr-u9-lab.crt --noproxy '*' \
  --fail --silent --show-error --output /dev/null --max-time 10 \
  --write-out '%{http_code}' "${origin%/}/up")"
test "$response" = 200
)
```

Choose **Start update once** for the reviewed operation. Inspect that same
UUID with the runbook's host status and logs. This drill passes its refusal
boundary only if it reports `recovery_required / target_verified /
origin_verification_failed`, with `mutation_started`,
`apply.migration_started`, `apply.hold_owned` and `protection.hold_owned` all
false. Confirm the original source remains usable through the pinned-CA route.
In all cases, first restore normal host trust using the next block. If the
checkpoint or mutation flags differ, preserve the operation and private
recovery material and **stop after restoring trust**; seek human review of the
recorded state. Do not force a rollback, repeat Start or run the recovery
command below.

Restore normal host trust and require ordinary HTTPS 200 before recovery:

```bash
(
set -euo pipefail
sudo test -f /root/wayfindr-u9-lab.crt
sudo test ! -e /usr/local/share/ca-certificates/wayfindr-u9-lab.crt
sudo mv /root/wayfindr-u9-lab.crt /usr/local/share/ca-certificates/wayfindr-u9-lab.crt
sudo update-ca-certificates --fresh
response="$(curl -q --noproxy '*' --fail --silent --show-error --output /dev/null \
  --max-time 10 --write-out '%{http_code}' "${origin%/}/up")"
test "$response" = 200
)
```

Only after the exact expected **pre-mutation** refusal and successful trust
repair, use the runbook's `recover-apply` command for that same UUID. Recovery
is asynchronous; read status until it settles:

```bash
(
set -euo pipefail
response="$(curl -q --noproxy '*' --fail --silent --show-error --output /dev/null \
  --max-time 10 --write-out '%{http_code}' "${origin%/}/up")"
test "$response" = 200
sudo systemctl start wayfindr-updater.service
sudo /usr/local/bin/wayfindr-updater recover-apply --operation "$operation"
sudo /usr/local/bin/wayfindr-updater status --operation "$operation" --json
)
```

Require `failed_safe / previous_serving_verified`, the original `v1.7.0`
source and services still serving, both holds released, no migration or
configuration promotion, and normal signed HTTPS and private realtime access.
Keep the failed operation in history. This is a pre-mutation recovery; it does
not qualify an interrupted migration or a production restore.

## C. Check the unenrolled route separately

Keep the third disposable VM unenrolled. The human checks that the running
source is the same official `v1.7.0` release and that no updater enrollment
marker exists. Follow the [terminal installer route](install.md#choose-how-to-upgrade)
with an exact `v1.7.1` target. This is a separate update, with its own backup,
published-image checks and service outcome; do not treat an enrolled console
success as evidence for it:

```bash
(
set -euo pipefail
if sudo test -e /opt/wayfindr/.updater-enrolled || \
  sudo test -L /opt/wayfindr/.updater-enrolled; then
  printf 'This stack is enrolled; stop the terminal-path check.\n' >&2
  exit 1
fi
sudo bash /opt/wayfindr/install.sh --upgrade --dir /opt/wayfindr --ref v1.7.1
)
```

Record the terminal preflight, whether it requested operator action, the
published target identity, and the serving services, signed origin and
synthetic data afterward. A refusal or an incomplete preflight is a result to
report, not permission to bypass it. Separately confirm the public guidance
assigns external Compose, source/host-PHP and platform-managed installs to
their deployment owner. If an external install is part of the acceptance
claim, its owner must supply a separate update result; documentation alone is
not that result.

## Human result to record

The operator records the following in a private worksheet, then publishes a
sanitized result linked from #1116. A reviewer checks the private source
receipts and the person's independent role. Leave the result **pending** when
a required observation is missing; an agent or VM harness cannot fill it in.

| Field | Observation to retain |
| --- | --- |
| Person and handoff | Operator's non-author role; provisioner; date; public docs and release links used; prior familiarity or questions asked. |
| Three VM baselines | Architecture/store, source tag/commit/index, helper version/protocol, ownership, installation identity, origin trust, synthetic data and backup/restore inputs. |
| Update and reconnect | Target tag/commit/index, approved plan and operation identity, one Start, browser loss and return, last/first confirmed stages, target identity, services, HTTPS/WSS, data and backup custody. |
| Refusal and recovery | Controlled CA change and normal/pinned TLS results; same operation status and mutation flags before recovery; trust repair; recovery command and final source identity, holds, services and data. |
| Unenrolled route | Third VM's unenrolled marker check, terminal preflight and outcome, target identity, services, data, and external-deployment ownership guidance; separate external result if claimed. |
| Friction and verdict | Exact instruction that was unclear, unexpected behavior, help received, remaining limits, private receipt hashes, and pass/fail/pending with reasons. |

Do not publish passwords, MFA codes, credentials, key material, private archive
bytes, certificate private keys, customer content, private hostnames/IPs,
installation IDs, operation UUIDs or raw logs. Use stable labels for those
correlators in the sanitized result. Keep a separate
restore drill and the incomplete U8 matrix visible; neither this worksheet nor
a successful human run alone authorizes production rollout or closes the epic.
