# Disposable VM Evidence Contract

Use this contract when a clean install, upgrade, backup/restore, rollback, or
reboot claim needs evidence from a throwaway self-hosted Wayfindr environment.
The goal is repeatability: a second VM should be able to follow the same report
without inheriting state, volumes, images, credentials, shell history, or
assumptions from the first.

This contract is for release-readiness and issue evidence. It is not a
production hardening checklist; production still needs the broader
[runtime requirements](runtime-requirements.md), backup policy, monitoring, TLS,
mail, retention, and security review.

## Minimum Matrix

For the managed updater, use the separate
[managed update qualification matrix](managed-update-qualification.md) and its
strict evidence validator. The installer scenarios below do not exercise
enrolled helper operations, interrupted migration, or same-VM reboot recovery.

For the current reliability cycle, collect evidence from at least two
disposable Linux VMs:

| VM | Purpose | Base operating system | Artifact source |
| --- | --- | --- | --- |
| Clean install VM | Proves a new operator can install the current public artifact from nothing. | Ubuntu Server 24.04 LTS, x86_64/amd64, fresh package state. | Public GitHub release, release manifest, container image, and installer URL. |
| Upgrade VM | Proves an existing supported install can upgrade to the target artifact and preserve operator data. | Ubuntu Server 24.04 LTS, x86_64/amd64, fresh package state before the old install. | Start from the previous supported public artifact, then upgrade through the public installer. |

Optional expansion VMs are useful when a finding is OS-specific or destructive:

- a second clean install VM to confirm a repaired procedure;
- a destructive restore/rollback VM so backup drills do not pollute the upgrade
  evidence;
- a non-Ubuntu Docker host only after the Ubuntu path is boring.

## VM Isolation Rules

Every report must state how the VM was isolated:

- Start from a fresh OS image or a reset snapshot taken before Wayfindr existed
  on the VM.
- Do not reuse Docker volumes, bind mounts, local images, generated `.env`
  files, database dumps, backup archives, or `/opt/wayfindr` directories across
  reports.
- Do not mount a developer checkout into the VM when proving a public artifact.
- Do not copy local `composer.lock`, `package-lock.json`, `.env`, or built
  assets into the VM.
- Do not rely on a cached image as the source of truth. Pull the target image
  during the run and record the resolved image digest.
- Destroy the VM, or destroy all Wayfindr data volumes and images, before
  reusing the machine for another claim.

## Public Artifact Rules

Evidence must come from artifacts an operator can obtain without your local
machine:

- installer: the published `scripts/self-host/install.sh` URL or the exact
  release checkout documented for the run;
- release metadata: GitHub Release URL and `release-manifest.json`;
- image: GHCR image tag plus digest;
- source fallback, if intentionally testing source builds: the public commit SHA
  and the documented source-build Compose overlay.

If a local patch is being validated before publication, label the report
`pre-publication` and do not use it as release evidence until the same steps are
repeated against the public artifact.

## GitHub-Hosted Evidence Harness

The manual [nested AMD64 VM capability workflow](https://github.com/adamgreenwell/wayfindr/actions/workflows/nested-amd64-vm-capability.yml)
checks whether a GitHub-hosted AMD64 runner can boot two separate Ubuntu 24.04
KVM guests in sequence. It starts each guest from a fresh disk overlay, verifies
distinct machine IDs, and transfers a checksum-verified synthetic file from the
source guest through the runner to the restore guest. The expanded probe also
grows each sparse guest disk to 20 GiB, installs pinned Docker 29.1.3, and
checks the classic `overlay2` store, empty container inventory, and at least
8 GiB free after setup on both guests. This only tests whether
that runner can support an independent guest handoff. It does not install
Wayfindr, restore a Wayfindr archive, or qualify any managed-update matrix case.
Nested virtualization on GitHub-hosted runners is experimental and can fail as
the runner fleet changes; keep the result tied to the exact workflow run. The
workflow can check the GitHub-hosted Ubuntu 22.04, 24.04, or 26.04 AMD64 runner
label while the disposable guest OS remains Ubuntu 24.04. A missing or
unusable `/dev/kvm` is a capability failure, not a Wayfindr restore result. On
the December 5 Ubuntu 24.04 hosted runner, the device was present as
`root:kvm` mode `660`, but the job user could not access it. The probe now
grants that user ownership inside the disposable runner before launching QEMU.
The [December 5 capability run](https://github.com/adamgreenwell/wayfindr/actions/runs/47576958340)
on main `4bf3dcf7a23aa5448d0de0dfcb37cc8dc5740b4f` passed the original
two-guest boot and checksum handoff. Its receipt records distinct machine IDs,
but predates the Docker resource preflight. The expanded probe requires a new
run before asserting guest Docker readiness.
The first expanded [Docker preflight run](https://github.com/adamgreenwell/wayfindr/actions/runs/47579466599)
failed during guest provisioning and produced no capability receipt. It
did not attempt a Wayfindr installation or independent restore. The probe now
selects the classic Docker store explicitly and reports a fixed failing stage
if guest provisioning stops again.

The repository includes a manual workflow,
[`Disposable VM evidence`](https://github.com/adamgreenwell/wayfindr/actions/workflows/disposable-vm-evidence.yml),
that runs selected public-artifact scenarios on a fresh GitHub-hosted Ubuntu
24.04 x64 runner. It is not pull-request CI; trigger it when you need release
evidence for an install or upgrade claim.

Available scenarios:

- `managed-update-preflight` — accepts exact `managed_source` and
  `managed_target` published tags and checks their public release declarations.
  It installs nothing. An unavailable updater or invalid span exits nonzero,
  retains sanitized gate/incomplete-evidence artifacts and records **blocked**;
  a ready declaration is still **not VM qualification**. This read-only gate
  does not run any of the legacy installer scenarios below.

- `clean-install-latest` — downloads the public one-line installer, installs the
  latest release image, completes synthetic setup, verifies runtime processes,
  signs in as the bootstrap operator and checks the version rendered on
  `/operator` against the public image identity, runs the support-loop smoke, runs a
  backup/restore drill, and restarts the stack.
- `upgrade-v0.2.0-latest-custom-backup-queue` — starts from the `v0.2.0`
  installer and image, sets a custom `BACKUP_QUEUE`, upgrades to the latest
  release, verifies support-loop survival, and proves the backup-worker advisory
  retires once the upgraded worker is observed.
- `recovery-latest-synthetic-skew-restore` — installs the latest public
  release, takes a real backup archive, rewrites a copy of its manifest to carry
  a synthetic older release/commit identity, restores that archive, asserts the
  version-skew warning, runs migrations, and proves the recovered support loop
  before continuing through the normal backup/restore and restart checks.
  This is warning-path evidence, not proof that an arbitrary older archive is
  schema-compatible with the current release.
- `recovery-latest-v0.3.1-image-rollback-retry` — installs the latest public
  release, records the running image, rolls the stack back to
  `ghcr.io/adamgreenwell/wayfindr:0.3.1`, proves runtime and support-loop health,
  then retries the original image and proves runtime and support-loop health
  again before continuing through the normal backup/restore and restart checks.
  This is evidence for the current schema-compatible image rollback/retry span,
  not a promise that every future downgrade is safe.
- `upgrade-v0.1.0-latest` — starts from `v0.1.0` and upgrades directly to the
  latest release.
- `upgrade-v0.1.0-v0.2.0-latest` — starts from `v0.1.0`, steps through `v0.2.0`,
  then upgrades to the latest release.

The workflow uses `scripts/smoke/public-artifact-install.sh`, which can also run
on a disposable VM. For a reboot-capable VM run, use a persistent target
directory and explicit synthetic credentials so the after-reboot smoke can sign
back in:

```bash
sudo mkdir -p /opt/wayfindr-evidence
sudo chown "$USER":"$USER" /opt/wayfindr-evidence

export WAYFINDR_EVIDENCE_TARGET_DIR=/opt/wayfindr-evidence
export WAYFINDR_EVIDENCE_PROJECT=wayfindr-evidence-clean-01
export WAYFINDR_EVIDENCE_APP_URL=http://203.0.113.10
export WAYFINDR_EVIDENCE_AGENT_EMAIL=agent+vm-clean-01@example.test
export WAYFINDR_EVIDENCE_AGENT_PASSWORD="$(openssl rand -hex 24)"
export WAYFINDR_EVIDENCE_SITE_PUBLIC_KEY=site_vm_clean_01
export WAYFINDR_EVIDENCE_KEEP=1

WAYFINDR_EVIDENCE_SCENARIO=clean-install-latest \
  scripts/smoke/public-artifact-install.sh
```

After rebooting and reconnecting to that same VM, run the non-destructive
reverify harness against the persistent install:

```bash
export WAYFINDR_EVIDENCE_TARGET_DIR=/opt/wayfindr-evidence
export WAYFINDR_EVIDENCE_PROJECT=wayfindr-evidence-clean-01
export WAYFINDR_EVIDENCE_APP_URL=http://203.0.113.10
export WAYFINDR_EVIDENCE_AGENT_EMAIL=agent+vm-clean-01@example.test
export WAYFINDR_EVIDENCE_AGENT_PASSWORD="<same synthetic password>"
export WAYFINDR_EVIDENCE_SITE_PUBLIC_KEY=site_vm_clean_01
export WAYFINDR_EVIDENCE_REQUIRE_SUPPORT_LOOP=1

scripts/smoke/public-artifact-reverify.sh
```

For a more guided bare-metal VM run, use the wrapper that records a local log
and creates a Markdown report skeleton:

```bash
WAYFINDR_EVIDENCE_APP_URL=http://203.0.113.10 \
  scripts/smoke/disposable-vm-evidence-runner.sh install clean-install-latest

sudo reboot

scripts/smoke/disposable-vm-evidence-runner.sh reverify
```

The wrapper requires Bash, curl, Docker Engine with the Compose plugin, grep,
OpenSSL, sed, and tee. It does not require PHP on the VM host; all PHP commands
run inside the Wayfindr application container. Its generated synthetic agent
email uses a bounded run-ID prefix so long scenario names remain valid email
addresses. An explicit `WAYFINDR_EVIDENCE_AGENT_EMAIL` still takes precedence.

By default, the wrapper installs into `/opt/wayfindr-evidence`, keeps the stack
running, stores synthetic reverify credentials in
`/opt/wayfindr-evidence/evidence-reports/last-run.env`, tees command output into
a local log, and writes a report skeleton next to it. Review and sanitize the
report before copying it into GitHub; the local state file is for the disposable
VM only.

Use the workflow log as evidence only for what it actually proves. A GitHub
runner is a fresh Ubuntu 24.04 x64 environment and is useful for public-artifact
install/upgrade checks, but it does **not** replace a bare-metal VM reboot,
operator-managed DNS/TLS, real mail delivery, offsite backups, rollback, or a
production restore posture. Record those separately.

## Evidence Rules

Capture facts, not vibes:

- Use UTC or local time with timezone for every dated observation.
- Record exact commands, exit statuses, and trimmed outputs for pass/fail
  evidence.
- Include artifact identities: release tag, release manifest URL, commit SHA,
  image tag, image digest, installer source, and VM OS.
- Include only sanitized hostnames and IPs. Use placeholders such as
  `vm-clean-01.example.invalid`, `203.0.113.10`, or `[redacted-public-ip]`.
- Exclude secrets, tokens, cookies, private repository URLs, real customer data,
  private DNS zones, SSH fingerprints, provider project IDs, and full paths that
  reveal private infrastructure naming.
- Prefer synthetic operator, agent, visitor, site, and ticket data.
- If a command output contains a secret, summarize the relevant pass/fail fact
  instead of pasting the output.

## Required Evidence by Scenario

### Host Baseline

Record this before Wayfindr is installed:

```bash
date -Is
lsb_release -a || cat /etc/os-release
uname -a
docker version
docker compose version
df -h
```

### Clean Install

Record:

- installer command and source URL;
- generated Wayfindr directory path;
- release tag and manifest URL selected by the installer;
- image tag and digest after pull;
- whether the generated env file was reviewed before boot;
- the first successful boot command;
- `/up` response;
- `/setup` reachability;
- successful first operator/account owner creation with synthetic data.

Useful commands:

```bash
docker compose --env-file .env -f compose.yml ps
docker compose --env-file .env -f compose.yml exec -T web php artisan about
docker compose --env-file .env -f compose.yml exec -T web php artisan migrate:status
curl -fsS https://support.example.invalid/up
```

### Process and Runtime Health

Record that the expected processes exist and stay healthy:

- web;
- queue worker;
- backup queue worker on the `backups` connection;
- scheduler;
- Reverb when realtime is enabled;
- Postgres;
- Redis;
- persistent storage volumes.

Useful commands:

```bash
docker compose --env-file .env -f compose.yml ps
docker compose --env-file .env -f compose.yml exec -T web php artisan queue:failed
docker compose --env-file .env -f compose.yml exec -T web php artisan schedule:list
docker compose --env-file .env -f compose.yml exec -T web php artisan wayfindr:upgrade-guard
```

### Support Loop

Use synthetic data and record:

- public widget bootstrap succeeds;
- visitor can create a conversation and send a message;
- agent can sign in, view the conversation, reply, and create or inspect a
  ticket;
- realtime path is either proven or explicitly marked not tested;
- no real support content or credentials appear in the report.

The repository smoke scripts document the expected environment variables in
[testing.md](../development/testing.md#smoke-scripts).

### Backup and Restore

Record:

- backup destination and storage mode with identifiers sanitized;
- operator-triggered backup starts and completes;
- backup queue worker processed the job;
- backup archive exists where expected;
- restore is tested against disposable data;
- post-restore smoke checks pass.

Do not treat a backup file existing as restore proof. A restore claim needs the
restore command, exit status, and at least one post-restore data check.

### Upgrade and Advisory Behavior

Start from the previous supported public artifact, not from a fresh target
install. Record:

- starting release tag, image digest, and manifest;
- synthetic data created before upgrade;
- installer upgrade command;
- preflight output, including required actions and advisory notices;
- target release tag, image digest, and manifest;
- migration result;
- post-upgrade support-loop and data-preservation checks;
- `wayfindr:upgrade-guard` output after upgrade.

If the expected behavior is refusal, record that the old release stayed running
and that the refusal text names the operator action.

### Rollback

A rollback claim needs:

- the release being rolled back from;
- the previous image tag/digest;
- database and storage state before rollback;
- exact rollback command or manual steps;
- whether migrations are forward-only for the tested span;
- post-rollback `/up`, queue, scheduler, and support-loop checks.

If rollback is not supported for a version span, say that directly and record
the safe recovery path instead.

The hosted `recovery-latest-v0.3.1-image-rollback-retry` scenario covers only a
schema-compatible image rollback/retry drill. A destructive schema or data
rollback still needs its own disposable VM evidence and must not be generalized
from that hosted run.

### Reboot Recovery

After a clean install or upgrade, reboot the VM and record:

```bash
sudo reboot
```

After reconnecting:

```bash
date -Is
export WAYFINDR_EVIDENCE_TARGET_DIR=/opt/wayfindr-evidence
export WAYFINDR_EVIDENCE_PROJECT=wayfindr-evidence-clean-01
export WAYFINDR_EVIDENCE_APP_URL=https://support.example.invalid
export WAYFINDR_EVIDENCE_AGENT_EMAIL=agent+vm-clean-01@example.test
export WAYFINDR_EVIDENCE_AGENT_PASSWORD="<same synthetic password>"
export WAYFINDR_EVIDENCE_SITE_PUBLIC_KEY=site_vm_clean_01
export WAYFINDR_EVIDENCE_REQUIRE_SUPPORT_LOOP=1
scripts/smoke/public-artifact-reverify.sh
```

The report should state whether services restarted automatically and whether any
manual intervention was required.

## Report Template

Copy this template into an issue comment, pull request comment, or private
release-readiness note. Replace placeholders with sanitized values only.

```markdown
# Disposable VM Evidence — <scenario> — <YYYY-MM-DD>

## Summary

- Scenario:
- Result: pass / fail / partial
- Reported by:
- Date/time and timezone:
- Related issue(s):
- Public artifact tested:

## VM Baseline

- VM purpose: clean install / upgrade / backup-restore / rollback / reboot
- Base OS:
- CPU/RAM/disk class:
- Docker version:
- Docker Compose version:
- Network shape: public HTTPS / private LAN / tunnel / local-only
- Isolation statement:

## Artifact Identity

- Installer source:
- Starting release, if upgrade:
- Target release:
- Release manifest URL:
- Commit SHA:
- Image tag:
- Image digest:

## Steps and Evidence

| Step | Command or action | Expected | Observed | Result |
| --- | --- | --- | --- | --- |
| 1 |  |  |  | pass/fail |

## Scenario Checks

- [ ] Clean install completed from public artifact.
- [ ] `/setup` was reachable and first synthetic operator/account owner was created.
- [ ] `/up` returned success.
- [ ] Web, queue, backup queue, scheduler, Reverb, Postgres, Redis, and storage were checked.
- [ ] Support loop passed with synthetic visitor and agent data.
- [ ] Backup completed.
- [ ] Restore completed and post-restore data check passed.
- [ ] Upgrade preflight/advisory behavior matched expectation.
- [ ] Upgrade preserved synthetic data.
- [ ] Rollback behavior matched documented support for the tested span.
- [ ] Reboot recovery required no manual intervention, or intervention is documented.

## Findings

| ID | Severity | Finding | Evidence | Proposed follow-up |
| --- | --- | --- | --- | --- |
| VM-001 | blocker/high/medium/low |  |  |  |

## Redaction Confirmation

- [ ] No secrets, tokens, cookies, private DNS, private IP inventory, provider IDs, or real support data included.
- [ ] Hostnames/IPs are sanitized.
- [ ] Synthetic users/sites/conversations/tickets used.
```

## Pass/Fail Language

Use narrow claims:

- Good: "Clean install passed on Ubuntu Server 24.04 LTS using release
  `v0.4.0` image digest `sha256:<redacted-prefix>` on 2026-08-11."
- Good: "Backup archive creation passed; restore was not tested in this run."
- Bad: "Self-hosting works."
- Bad: "Upgrade is good" when only a fresh target install was tested.

When evidence is partial, leave it partial. A precise partial result is more
useful than a heroic full-pass story held together with vibes and duct tape.
