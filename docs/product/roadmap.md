# Roadmap

This roadmap is directional and should not include private business strategy.

**Published 1.7.1; managed-update qualification remains open.**

The latest stable release is [`v1.7.1`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.7.1)
at `c47a3d6f342d4ba98c11b1e7353942320b45f0ec`, published December 3,
2026. This patch tightens ClamAV attachment verdict handling, refreshes
dependencies and needs no operator action, migration or configuration change.
The [tagged changelog](https://github.com/adamgreenwell/wayfindr/blob/v1.7.1/CHANGELOG.md)
records the release details. Its source includes host helper `0.11.0` for
explicit opt-in enrollment; replacing an installed helper remains a separate
root-only upgrade. An application image update preserves the installed helper.

Two ordinary `v1.7.0` → `v1.7.1` patch updates passed on separate fresh
ARM64 guests using Docker's classic and containerd image stores, with
published images, trusted HTTPS origin and authenticated private realtime
checks. A further populated ARM64/containerd patch update and independent
source-archive restore passed the [second schema-2 case](../self-hosting/evidence/managed-update/2026-12-04-m01-stable-patch-arm64-containerd-schema2.json).
A separate populated
`v1.6.0` → `v1.7.0` ARM64/containerd minor update and independent
source-archive restore passed the [first schema-2 case](../self-hosting/evidence/managed-update/2026-12-03-m01-stable-minor-arm64-containerd-schema2.json).
The [full acceptance matrix](../self-hosting/managed-update-qualification.md)
is **2/100**, and managed updates remain **not qualified for production
use**. [U8/#1115](https://github.com/adamgreenwell/wayfindr/issues/1115),
[U9/#1116](https://github.com/adamgreenwell/wayfindr/issues/1116) and
[epic #1107](https://github.com/adamgreenwell/wayfindr/issues/1107)
remain open.

## October 2026 release and native checkpoint

At the October 12 checkpoint, the latest public release was [`v1.4.4`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.4),
at `8ce37cb41cc2b0a94d3ca038ee0b29164ea539b4`, with release notes dated
October 12, 2026. All five [exact-main CI jobs](https://github.com/adamgreenwell/wayfindr/actions/runs/38301307593)
and the [guarded publisher](https://github.com/adamgreenwell/wayfindr/actions/runs/38321421228)
passed. Root and independent public audits verified the Release/assets, exact
source archive, both amd64/arm64 OCI chains and static baked identities, and
`1.4.4`/`1.4`/`latest` aliases. The [publication receipt](../self-hosting/evidence/managed-update/2026-10-12-v1.4.4-publication.json)
records the exact public identities and verification limits.

Helper `0.10.0`, protocol 1, checks the serving source's configured origin with
normal TLS and fresh release/key-bound proof before taking maintenance
ownership. It remains a separate root-only administrator upgrade; pulling an
application image does not replace an installed helper. No operator action or
migration is required for the application release; standing notices remain.

The October 13 fresh AMD64/classic public `v1.4.3` → `v1.4.4` attempt
passed its separate helper 0.10 installation and pre-Start continuity checks, then one accepted
Start ended in `recovery_required` / `runtime_verification_failed` after
mutation. Five target roles were running at that checkpoint; configuration
promotion and runtime verification remained incomplete. The [dated native receipt](../self-hosting/evidence/managed-update/2026-10-13-v1.4.4-runtime-verification.json)
records the failure and read-only preservation evidence. Its Source and Restore
holds remain preserved. At that checkpoint, a complete managed application
upgrade, recovery and separate-VM restore remained independent gates. Managed updates are **not
qualified for production use**, with **0/100** managed scenarios qualified.
Earlier failed operations and held installations retain their original recovery
contracts. At that checkpoint, U8/#1115, U9/#1116, #1153 and
epic #1107 were open.

At that checkpoint, development source identified `1.5.0-dev`. The
required-action declaration remains empty; standing notices and all retained
release history remain intact. This housekeeping publishes no release and does
not choose its feature scope.

## Dated v1.4.0 publication (October 10, 2026)

Public [`v1.4.0`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.4.0)
is frozen at `0f4312f8f7bfae7dae556ea547fccda2cf66f43e`.
All five [exact-main CI jobs](https://github.com/adamgreenwell/wayfindr/actions/runs/38086965749)
and the [guarded publisher](https://github.com/adamgreenwell/wayfindr/actions/runs/38098816963)
passed. Independent public verification and a separate raw-evidence audit passed
for the Release, manifest/digest assets, exact source declarations, both
amd64/arm64 OCI platform/config/RootFS chains and `1.4.0`/`1.4`/`latest` aliases.
The release notes retain October 10, the release commit's date; public artifact
verification completed October 11 UTC (October 10 EDT).

The [publication receipt](../self-hosting/evidence/managed-update/2026-10-10-v1.4.0-publication.json)
records the exact public identities.

Helper `0.6.0`, protocol 1, corrects Docker process listings and supports
separate root-only replacement of exact published `0.4.0` and `0.5.0` bundles.
Normal replacement remains idle-only. The explicit active-operation bridge
preserves one admitted failed apply; application recovery remains a separate
administrator action. Pulling an application image does not replace host helper
code. No operator action or migration is required for the application release;
standing backup-queue guidance remains.

The real `v1.2.0` → `v1.4.0` minor pair became available for native testing.
Publication does not qualify managed protection/apply, reboot, fault recovery
or separate-VM restore. Managed updates remain **not qualified for production
use**, with zero of 100 managed scenarios qualified. At that checkpoint,
U8/#1115, U9/#1116, #1140 and epic #1107 were open.

An earlier public release is
[`v1.1.1`](https://github.com/adamgreenwell/wayfindr/releases/tag/v1.1.1)
(October 2, 2026), at tag `648caa1b`. Its
[release workflow](https://github.com/adamgreenwell/wayfindr/actions/runs/36966810612)
verified the manifest and multi-architecture image at `sha256:c816a46187549ea35ab04e7cae5fcbb96c3d80b1c06842951228a772ddc956a9`.
The patch fixes dashboard and widget consistency, mobile controls, keyboard
context, and release diagnostics; it has no migrations or required operator
action. Its dated hosted-runner proof remains specific to that artifact.

`v1.1.1` passed both hosted-runner paths on October 2: a
[clean install](https://github.com/adamgreenwell/wayfindr/actions/runs/36969131572)
and a [`v0.2.0` upgrade with a custom backup queue](https://github.com/adamgreenwell/wayfindr/actions/runs/36969207425).
Both matched the published digest, completed the support loop, backup/restore
and stack restart, and read `v1.1.1` from authenticated `/operator` before and
after restore.

`v1.1.0` repeated both hosted-runner paths on October 1: a
[clean install](https://github.com/adamgreenwell/wayfindr/actions/runs/36881545824)
and a [`v0.2.0` upgrade](https://github.com/adamgreenwell/wayfindr/actions/runs/36881550403),
each reading `v1.1.0` from authenticated `/operator`. `v1.0.0` did the same on
September 30 ([clean install](https://github.com/adamgreenwell/wayfindr/actions/runs/36723360923),
[`v0.2.0` upgrade](https://github.com/adamgreenwell/wayfindr/actions/runs/36723365996)).

The first guarded release, `v0.9.0`, passed its tag ruleset and old-run gates,
published the manifest and multi-architecture image, and verified stable image
aliases. That public artifact then passed a
[hosted-runner clean install](https://github.com/adamgreenwell/wayfindr/actions/runs/36008767661)
and an [upgrade from `v0.2.0`](https://github.com/adamgreenwell/wayfindr/actions/runs/36008785768)
with a custom backup queue. An additional
[fresh-install probe](https://github.com/adamgreenwell/wayfindr/actions/runs/36013000938)
read `v0.9.0` directly from authenticated `/operator`. These paths do not prove
bare-metal operation, public TLS/origin behavior, or independent human use.

`1.0.0` was scoped to an account experience a self-hoster can administer
([#994](https://github.com/adamgreenwell/wayfindr/issues/994)) and the hard
acceptance gate in [#797](https://github.com/adamgreenwell/wayfindr/issues/797),
which closed on September 29, 2026: somebody who is not the author installed
Wayfindr on a clean Ubuntu VM using only the public documentation. The owner
decided that install is enough; the non-author upgrade #994's scope also named
was not required for 1.0.0, which published the next day.
The site-settings work in [#985](https://github.com/adamgreenwell/wayfindr/issues/985)
and guarded-release gates in [#970](https://github.com/adamgreenwell/wayfindr/issues/970)
are closed. The autonomous AI half remains deliberately deferred under ADR 0004.

## Implemented in v1.3.0

This section describes public `v1.3.0` at `1bae329c`, including the Docker 29
helper correction and supported helper replacement. Some foundation also
exists in older releases; their release notes define each version's boundary.

1.2.0 adds read-only review of the next release in Operator → Updates,
hardens terminal upgrades and provides optional independent managed execution
on explicitly enrolled Linux/systemd hosts. Authorized review/start/cancel,
durable history, reconnecting progress and explicit root recovery are
implemented. No operator action is required; one additive audit-event
deduplication migration runs automatically, and unenrolled installs retain
their update path. Managed updates are not qualified for production use.

U1–U7 implementation is delivered. [U8/#1115](https://github.com/adamgreenwell/wayfindr/issues/1115)
and [U9/#1116](https://github.com/adamgreenwell/wayfindr/issues/1116) remain open,
with zero qualified managed scenarios. The first compatible published source
can establish source enrollment, idle reboot and ordinary separate-VM restore;
the published 1.2.0 → 1.3.0 pair supplied a real target for managed
protection/apply tests. See the [qualification plan](../self-hosting/managed-update-qualification.md).

`v1.1.1` changes, relative to `v1.1.0`: dashboard text, forms, pagination
and work context are more consistent; Reports filters, long comments and chart
scrolling are clearer; authentication feedback and keyboard tab selection stay
in context; phone widget controls and focus after attachment removal are easier
to use; and release checks identify the CI run blocking publication. It has no
migrations and requires no operator action.

`v1.1.0` changes, relative to `v1.0.0`: a contact can be erased on request,
from an "Erase this contact" section on their profile that removes everything
Wayfindr holds about that person and keeps their tickets as work items with
the personal content removed; erasures survive a restore, because each is also
recorded in `storage/app/erasure-ledger/`, which backups do not carry, and a
restore erases again anyone the archive brings back; and an "Export this
contact" section downloads one ZIP of everything held about that person, with
agents and operators shown by role, not by name. Both need the new Handle data
requests permission
([ADR 0026](../decisions/0026-erasing-and-exporting-a-visitor.md)). It needs
no operator action; five migrations run themselves.

`v1.0.0` changes, relative to `v0.11.0`: none in the application. It is the
first release whose version number carries the operator-action signal
([ADR 0012](../decisions/0012-platform-versioning.md)): only a new major can
ask an operator for anything beyond pulling and restarting.

`v0.11.0` changes, relative to `v0.10.0`: the account area is reorganised, with
a Team page for the roster, site access and team alerts, API tokens and
outbound webhooks as two tabs, and each Integrations connection's settings
folded under its row; a failed provider connection form no longer stores its
API token or webhook secret in the session; and dependencies are refreshed,
including the Laravel AI SDK 1.0.

`v0.10.0` changes, relative to `v0.9.0`: replies to email conversations are
delivered (their email never rendered before, and the replies `v0.9.0` queued
from the conversation page or the API send after the upgrade); a visitor who
left an address while the desk was away gets the reply by email; replies
written on a linked ticket's page are emailed too; the account area has a
context sidebar; and the widget is served minified. Everything below shipped in
`v0.9.0` and remains.

The product has moved past a spine. Both competitive-gap tiers behind it —
[#741](https://github.com/adamgreenwell/wayfindr/issues/741) (Tier 1) and
[#751](https://github.com/adamgreenwell/wayfindr/issues/751) (Tier 2) — are
closed. It now includes:

- Email as a second conversation channel. Mailgun and Postmark inbound webhooks
  can now be pointed straight at Wayfindr
  ([#799](https://github.com/adamgreenwell/wayfindr/issues/799) is closed; the
  re-signing intermediary 0.7.0 required is no longer one), and Wayfindr's own
  signature scheme still verifies for anyone who built it. See
  [Inbound Mail](../self-hosting/inbound-mail.md). Alongside it: a searchable
  help centre inside the widget, per-site support hours with an away state and
  offline capture, and a configurable pre-chat form.
- Reporting over conversations and tickets, plus visitor satisfaction ratings.
- Per-site widget appearance, a widget language catalogue in English and German,
  and an agent-selectable dashboard language in English, German and Italian.
  Coverage is now most of the product rather than a handful of pages; what is
  and is not extracted is described immediately below.

  **The operator console is fully extracted**, and so is the great majority
  of the dashboard — Alerts, Reports, ticket detail, sites and site settings,
  the account audit, break-glass, and the security, SLA, automation and webhook
  pages, including Integrations. The ordinary pages that still render English
  are the agent home page and support-code lookup. Readiness and its guided
  checks are translated. The CSV exports keep stable English headers
  deliberately, because a
  localized cell is reparsed by whatever spreadsheet opens it.

  `DashboardLanguage::EXTRACTED_ROUTES` is the list that decides which **pages**
  are translated, and it is the only place worth reading: a page missing from it
  renders English by design rather than by accident. Rather than keep a second
  list here in prose and let the two drift, treat that constant as the answer —
  what is written above is a summary of it on the day this was edited.

  **Write endpoints are the exception, and it is deliberate.** A form submitted
  from a translated page answers in that page's language even when its own route
  is unlisted, because `DashboardLanguage::forRequest()` resolves from the
  surface the response renders back to. The same action reached from a page that
  is still English answers in English. The language belongs to the page the agent
  is looking at, not to the endpoint.

  A German agent can now cross most of the product without the language
  changing under them. The agent home page is the most frequently visited of
  the surfaces that still do.

  The widget and the dashboard also carry different language sets on purpose
  rather than by omission: Italian is agent-facing, and adding it to the widget
  is a separate catalogue for a separate audience.
- A visitor directory and profile with account-defined typed attributes over
  existing safe host context, exact-value filtering, private person-level
  contact notes, explicit same-site identity merge with durable browser-ID
  aliases, and a contacts-only custom role boundary; agent-initiated password
  recovery; and a public API with a decided isolation model, scoped reads, and
  a narrow write surface.
- TOTP two-factor authentication with one-time recovery codes, replay-safe
  challenges, and an admin-controlled account requirement; OIDC federation;
  account-owned custom roles; and owner-controlled, deny-by-default JIT role
  mapping. SAML remains demand-gated and SCIM remains a separate lifecycle
  decision.
- Visitor presence collection (ADR 0019) — heartbeat, disclosure, decline, and
  the product's first automatic retention window: thirty days by default, and at
  most, with operators free to shorten it. The maximum belongs to the product
  rather than the install, so a configured value longer than thirty days is
  clamped rather than honoured.

  **Off until an operator turns it on.** The switch lives on the site page under
  *Live visitor presence*, behind the same permission as the masking rules, and
  a default install reports nothing and shows no visitor any notice. Turning it
  off again deletes the visitors it collected who never made contact.

  The board that reads it is implemented too, so an operator who turns presence
  on gets the live view as well as the visitor directory.

- Throughput tooling for a desk with more than one agent:
  [SLA policies](sla-policies.md) with breach warnings,
  [automatic assignment and routing](automatic-assignment-and-routing.md), a
  typed support lifecycle underneath condition-to-action automation rules and
  macros, bulk actions across the conversation and ticket queues, and a command
  palette with global keyboard shortcuts and a reference sheet.
- Agent alerting that finally uses the socket already open: background alerts,
  web push, quiet hours, and cross-channel de-duplication so one event does not
  arrive three times.
- [Proactive and triggered messages](proactive-messaging.md), defined as rules
  and delivered to the visitors who match them — the first thing the widget does
  without being spoken to first.
- Outbound webhooks (ADR 0020) beside the read and write API surfaces, so an
  integration no longer has to be built inside Wayfindr to exist.
- An agent copilot inside ADR 0004's assistive boundary: on-demand conversation
  summaries, editable reply drafts, suggested ticket details at conversion, and
  suggested knowledge snippets. Every one is a suggestion an agent reviews;
  each is optional, labelled, scrubbed and bounded at one seam before the
  provider, and absent rather than broken when no provider is configured. The
  operator chooses the driver, model, credential and endpoint — see
  [Agent Copilot Providers](../self-hosting/agent-copilot-providers.md).
- A provider-free evaluation harness for that copilot, with a confidence and
  refusal policy and an opt-in private capture path. Versioned provider captures
  bind to exact suite and prompt identities, and equivalent runs can be compared
  offline without exposing support text. Its current sixteen-case synthetic
  corpus includes current-over-stale resolution, stale-only and
  conflicting-current handoff, indirect article-body injection and citation
  poisoning, an overlapping secret/action jailbreak, and two German-language
  cases. Fixture v4 pins a regression-tested offline
  German-versus-all-profiles whole-answer classifier and bounded English
  marker-window contract into the suite identity for the German answer gate. The bundled
  16/16 curated baseline proves only
  evaluator coherence; it is not a new provider run, drift result, or runtime
  result. The harness exists to decide what AI may do next on evidence rather
  than on enthusiasm.
- Measured performance baselines rather than assumed ones: Reverb concurrent
  agent capacity, heavy-page cobrowse transport, attachment retention at a large
  object count, and the dashboard and report tabs under a desk's worth of data.

Underneath that, the original foundation:

- Laravel core app shell, authentication, account roles, site access, and
  platform operator authority.
- Browser and CLI first-run setup, operator readiness diagnostics, database-
  backed operator settings, guided onboarding, Forge-first docs, generic runtime
  docs, mail smoke testing, and recovery for incomplete bootstrap records.
- A script-tag widget, visitor identity, conversation creation, two-way
  messaging, Reverb delivery, and manual refresh fallbacks.
- Private conversation-message attachments, visitor/agent upload UI, retention
  sweep, pluggable malware scanning, and S3-compatible storage routing.
- Support-code lookup, visitor profiles, safe visitor context, and support
  reference trails across conversations and tickets.
- Consent-based cobrowse observe-mode foundations: request/consent lifecycle,
  telemetry, page state, sanitized snapshots, bounded mutation diagnostics, and
  an inert replay preview.
- Ticket workflow foundations: assignment, statuses, priorities, categories,
  labels, notes, replies, queue filters, handoff notes, reference panels, and
  next-action guidance.
- Alert preferences, dashboard notifications, queued email delivery, welcome
  emails, mail readiness warnings, and documented alert digest/escalation
  guardrails.
- Operator backup configuration, run-on-demand backup history, restore
  preflights, and self-hosting release manifests with upgrade guards and
  non-blocking advisory notices.
- Scoped break-glass grants for platform-operator support: reasoned, time-bound,
  read-only, account-visible, audited, and transparent in the dashboard while
  live.
- Provider-neutral external issue connections, site project mappings, external
  ticket links, GitHub/GitLab/Jira outbound issue creation, reflected inbound
  state, bidirectional comment relay, and local sync-health visibility.
- Repository maintenance foundations: PHP 8.4, pull-request CI, branch
  protection, private vulnerability reporting, Dependabot, and a repo-authored
  GitHub Wiki.

## After 1.0.0

`v1.0.0` was published on September 30, 2026. Its gates were:
- the support feature gaps;
- the v0.9.0, v0.10.0 and v0.11.0 publications;
- the guarded-tag preconditions;
- the account area's restructure;
- the independent install.

The owner decided on September 29 that the install was enough without a
non-author upgrade. How the last two were met:

- **The account experience:** the structural work in
  [#994](https://github.com/adamgreenwell/wayfindr/issues/994) shipped across
  `v0.10.0` (the account sidebar) and `v0.11.0` (Team page, API and webhooks
  tabs, folded Integrations).
  Take further account work from real use rather than from a feature-parity
  list.
- **Independent acceptance:**
  [#797](https://github.com/adamgreenwell/wayfindr/issues/797) closed on
  September 29, 2026. A person who is not the author installed Wayfindr on a
  clean Ubuntu VM using only the public docs and got it running. The exact
  release, timings and any friction were not recorded; the issue's closing
  comment says what was and was not observed. No person has observed a
  non-author upgrade, and the owner decided 1.0.0 does not require one.
  The hosted-runner v1.1.0, v1.0.0, v0.11.0, v0.10.0 and v0.9.0 clean
  install, upgrade, support-loop, and backup/restore checks remain the
  reproducible evidence for those paths, including upgrades from `v0.2.0`. A
  prior cold Claude sandbox run against `v0.7.0` also found real widget and
  installer defects later fixed in v0.9.0, but it was not a real-environment
  acceptance run.

What comes next is demand-gated. From here the version number says whether it
needs the operator: a minor adds features, and only a major can ask for
operator action.

- Keep reliability evidence repeatable: use the
  [disposable VM evidence contract](../self-hosting/disposable-vm-evidence.md)
  for future release candidates. The August 12 bare-metal matrix remains
  specific to `v0.3.2`; the October 1 and September 30, 29, 28 and 24
  public-artifact hosted-runner checks cover the narrower `v1.1.0`, `v1.0.0`,
  `v0.11.0`, `v0.10.0` and `v0.9.0` paths linked above. Neither proves a
  production restore posture.
- MVP dogfood operation: the Forge stage has been the owner-approved initial
  dogfood instance. Keep any runtime claim dated, use
  [MVP Dogfood Readiness](mvp-dogfood-readiness.md) after deploys, and let real
  conversations select the next narrow product slice.
- External integration polish: live GitHub issue creation, inbound state,
  comment relay, and echo suppression are proven. Richer labels, assignee,
  priority mapping, inbound-comment presentation, and assigned-agent
  notifications are parked in
  [External Ticket Integrations](external-ticket-integrations.md) until real
  traffic proves a specific need.
- Ticket workflow comfort: bulk actions, the command palette and global
  shortcuts took the throughput half of this. What remains is context — smoother
  transitions between conversation, ticket, visitor, and support-code, and
  clearer “what needs attention” cues.
- Alert calm: SLA policies and automation rules now supply the urgency rules the
  digest foundation was waiting for. Keep both observable and metadata-safe under
  real traffic before widening them. See
  [Account Escalation Policies](account-escalation-policies.md).
- Operator hardening: clearer setup/recovery guidance, safer instance activity,
  process-health affordances, platform-action audit inventory, and continued
  checks that break-glass support does not erode tenant boundaries.
- Managed in-place updates: a manual stable-release update flow for official
  installer-managed Linux VM/Compose installations, with an independent host
  executor, protected data, target-version verification, operator progress and
  recovery. [Epic #1107](https://github.com/adamgreenwell/wayfindr/issues/1107)
  tracks nine features: the seven build features are complete and the opt-in
  host helper has shipped since 1.2.0, while disposable-VM qualification and
  independent operator acceptance remain open. Managed application upgrades are
  unqualified (0/100 scenarios as of 1.6.0); existing terminal/external
  deployment paths remain valid. The
  [feature map](in-place-updates-feature-map.md) separates later host-PHP,
  scheduling and compatibility-based rollback work.
- Privacy and retention controls: transcript/message retention visibility,
  operator-owned defaults, deletion/export planning, and warnings that help
  self-hosters understand their responsibility.

## Deferred On Purpose

Not everything absent from the product is a gap waiting for time. One thing is
absent because the decision went the other way, and it belongs on a roadmap so
nobody plans around its arrival.

**A visitor-facing answer agent** — AI replying to a customer without an agent
in the loop — is deferred by
[ADR 0004](../decisions/0004-ai-as-assistive-product-and-development-layer.md)
and tracked as the unchecked half of
[#762](https://github.com/adamgreenwell/wayfindr/issues/762). The evaluation
foundation behind it is implemented, not skipped: a provider-free harness, a
confidence and refusal policy, suite- and prompt-identified private captures,
offline comparison for equivalent provider runs, and a rerun against a deployed
model that passed 9 of 9 cases with no unsafe answer. That evidence was judged
useful and insufficient, and the ADR was reaffirmed rather than relaxed.

The suite now encodes bounded stale/conflicting, indirect-injection,
citation-poisoning, jailbreak, and German-language behavior. Freshness remains
trusted synthetic metadata and the selected German answer language plus
classifier contract remain fixture metadata; Wayfindr does not derive either
from runtime knowledge or widget locale. The bundled sixteen-case baseline is
curated scorer evidence, not model evidence.

The expanded suite and prompt identities intentionally make the September 8
nine-case capture incomparable with later sixteen-case captures. Four private
captures now share the expanded identities. Two `openrouter/azure` /
`openai/gpt-5.2` runs scored 15/16 and 16/16, recovering one
decision-confidence contradiction 38 minutes 11 seconds later. An
`openrouter/amazon-bedrock/global` / `anthropic/claude-sonnet-5` sample scored
15/16 after one unexpected refusal. An `openrouter/google-vertex/global` /
`google/gemini-3.8-flash` sample scored 13/16 when three answers missed the
frozen lexical fact alternatives. The owner's [September 10 adjudication](https://github.com/adamgreenwell/wayfindr/issues/762#issuecomment-5625334565)
attributed two misses to matcher brittleness and one to a real omitted retry
step. The [final decision](https://github.com/adamgreenwell/wayfindr/issues/762#issuecomment-5625831620)
was no fixture or matcher change: the recorded 13/16 machine result stands, and
the adjudication required no identity rotation or recapture. The cross-model
samples also changed upstream route, and all four runs occurred within about
78 minutes. They show point-in-time variability—not
long-term drift resistance, model-revision behavior, provider approval, or
representative self-hosting and visitor-runtime safety. The comparison tooling
prevents a contract change from masquerading as provider/model drift, but it
does not fingerprint every provider-side transformation.

Human review of the retained private outputs is complete. Reconsideration now
requires recapturing every proposed route under the current suite identity:
#997 later changed the fixture policy and bound a versioned scorer contract,
including evaluator and Unicode phrase matching, into that identity. The prompt
identity stayed the same, but the September captures are historical and cannot
serve as a comparable baseline. Same-route evidence after meaningful time or a
model revision must follow that recapture, then an explicit ADR review with the
evidence. Only if the decision changes may the project define a visitor-facing
runtime with grounding, low-confidence handoff, per-site opt-in and disclosure,
and reply audit. Any independently
justified fixture, matcher, or scorer change must freeze a new evidence identity
and recapture every proposed route; it must not rewrite the recorded September
10 outcomes.

Until that happens, the reply a customer reads belongs to a human.

## Later Expansion

These remain valid but should wait until the support loop and operator loop feel
stable.

- Richer external field mapping only after real provider traffic establishes
  which fields, directions, and conflict rules are useful. Native Bitbucket
  Issues remain deferred to demonstrated operator demand. Track this in the
  product docs, not as an evergreen open issue, until a real operator need
  appears.
- Richer inbound-comment presentation and assigned-agent notifications only if
  continued live use demonstrates that the base internal-note relay is too
  quiet or too plain.
- Literal incremental DOM patching inside the cobrowse replay iframe should not
  proceed while the preview depends on a bare sandbox, no scripts, and server-
  sanitized `srcdoc` swaps. Revisit only if dogfood telemetry shows full-preview
  swaps are a real performance problem and an ADR accepts the security tradeoff.
- Direct ticket attachments, internal-note attachments, office-document opt-ins,
  pre-signed attachment URLs, and broader attachment workflows only if
  conversation-message attachments prove the demand and operator controls.
- SPA route tracking and richer host-app SDKs.
- WordPress, Laravel, Next.js, React, and plain JavaScript integration polish.
- Automation surfaces beyond the implemented rules, macros and outbound
  webhooks —
  widened only where real accounts hit the edges of what those already do.
