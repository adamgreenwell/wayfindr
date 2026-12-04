# Wayfindr Wiki

Wayfindr is an open-source, self-hostable support platform for live chat, email,
a help centre, consent-based cobrowsing, and durable ticketing — with reporting
over the conversations and tickets it handles. The project reached `v1.0.0` on
September 30, 2026.

The latest stable release is [`v1.7.1`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.7.1)
at `c47a3d6f`, published December 3, 2026. It needs no operator action,
migration or configuration change; read its [tagged changelog](https://github.com/adamgreenwell/wayfindr/blob/v1.7.1/CHANGELOG.md).
The tagged source includes host helper `0.11.0` for explicit opt-in
enrollment. Replacing an installed helper remains a separate root-only
upgrade; an application image update preserves it. Two ordinary
`v1.7.0` → `v1.7.1` patch updates passed on separate fresh ARM64 guests
using Docker's classic and containerd image stores, with published images,
trusted HTTPS origin and authenticated private realtime checks. A further
populated ARM64/containerd patch update and independent source-archive
restore passed the [second schema-2 case](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-12-04-m01-stable-patch-arm64-containerd-schema2.json).
A separate populated `v1.6.0` → `v1.7.0`
ARM64/containerd minor update and independent source-archive restore passed
the [first schema-2 case](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json).
The [full acceptance matrix](https://github.com/adamgreenwell/wayfindr/issues/1115)
is **2/100**; managed updates remain **not qualified for production use**.

## October 2026 checkpoint

At the October 12 checkpoint, the latest public release was [`v1.4.4`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.4),
at `8ce37cb4`, dated October 12, 2026. Exact-main CI and the guarded publisher
passed. Separate root and independent audits verified Release/assets, the source
archive, both architecture OCI chains and static baked identities, and stable
aliases. Helper `0.10.0` checks the serving source's trusted configured origin
before maintenance ownership. It remains a separate administrator upgrade;
application image updates preserve the installed helper. No operator action or
migration is required for the application; standing notices remain. See
[Releases](Releases) and the [public receipt](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-10-12-v1.4.4-publication.json).
The October 13 fresh `v1.4.3` → `v1.4.4` attempt passed separate helper 0.10
installation and pre-Start continuity checks, then one Start ended in
`recovery_required` / `runtime_verification_failed` after mutation. Five saved
target-role layout/readiness checks pass; complete runtime verification,
recovery and separate-VM restore remain unaccepted. Its Source and Restore
holds and all older held operations remain preserved. Managed updates remain
**not qualified for production use**, with **0/100** scenarios qualified. The
[dated failure receipt](https://github.com/adamgreenwell/wayfindr/blob/main/docs/self-hosting/evidence/managed-update/2026-10-13-v1.4.4-runtime-verification.json)
separates the later TCP timeout with zero TLS attempts and current firewall-policy
inference from the unknown historical refusal cause. Before Start on a separately
approved additional fresh pair, check web/migration access to its configured
public HTTPS and external object store, then normal TLS; keep any lab rules
scoped and Restore's own CA/bundle independent. Existing holds are not repair
targets. At that checkpoint, development source was `1.5.0-dev`;
that reset published no release.

Earlier `v1.2.0` evidence covers its ARM64 published-source install,
enrollment, idle restart/reboot and separate ordinary restore over
private HTTP. Those observations and older dated evidence remain on
[Disposable VM Evidence](Disposable-VM-Evidence) and [Releases](Releases).

It is a working support desk, but operators should still treat every
installation as an actively managed system rather than a set-and-forget
appliance.

Inbound email depends on which version you are running. Public `v0.9.0` and
later let Mailgun and Postmark post straight to `POST /api/mail/inbound` once
`WAYFINDR_INBOUND_MAIL_PROVIDER` names the matching verification scheme. The
original Wayfindr-signed proxy contract still verifies, so an install that
built one can keep it. On `v0.7.0`, direct provider webhooks are not supported:
that release verifies only Wayfindr's `X-Wayfindr-Signature` scheme, and a
provider's normal webhook returns `401` until a proxy re-signs it.
`docs/self-hosting/inbound-mail.md` covers all three.

## Start Here

- Evaluating Wayfindr or standing up a disposable VM? Start with
  [Quick Start](Quick-Start) and
  [Disposable VM Evidence](Disposable-VM-Evidence).
- Choosing a deployment shape? Read [Installation](Installation) and
  [Runtime and Operations](Runtime-and-Operations).
- Already running it? Read [Upgrading](Upgrading) before pulling a new release.
- Protecting real support data? Read
  [Backup, Restore, and Rollback](Backup-Restore-and-Rollback) and
  [Security and Privacy](Security-and-Privacy) first.
- Wondering what is shipped versus parked? Read
  [Project Status](Project-Status).

## All Pages

- [Quick Start](Quick-Start)
- [Project Status](Project-Status)
- [Installation](Installation)
- [Upgrading](Upgrading)
- [Runtime and Operations](Runtime-and-Operations)
- [Disposable VM Evidence](Disposable-VM-Evidence)
- [Backup, Restore, and Rollback](Backup-Restore-and-Rollback)
- [Security and Privacy](Security-and-Privacy)
- [Operator Runbook](Operator-Runbook)
- [Troubleshooting](Troubleshooting)
- [Releases](Releases)
- [Contributing](Contributing)

## How This Wiki Works

The Wiki is a curated front door, not a second source of technical truth. The
authoritative contracts live in the repository's
[documentation](https://github.com/adamgreenwell/wayfindr/tree/main/docs).
Wiki source is reviewed in
[`docs/wiki`](https://github.com/adamgreenwell/wayfindr/tree/main/docs/wiki)
and published through the documented sync workflow after it reaches `main`.
