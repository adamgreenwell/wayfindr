# Changelog

All notable changes to Wayfindr are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
as scoped by ADR 0012 (`docs/decisions/0012-platform-versioning.md`) — where a
**major** release means *the operator must do something beyond pulling the image
and restarting*, not merely that an API changed.

## Does this release need me?

Wayfindr is self-hosted, so the question every entry here has to answer is
whether an upgrade is safe to take unattended. Each release therefore opens with
one of:

- **Requires operator action** — followed by exactly what to do. Pulling and
  restarting is *not* enough; something (a process, a config key, a manual
  migration) must be done by hand.
- **No operator action required** — pull, restart, and migrations run themselves.

If you are several releases behind, read **every** release between yours and your
target, not just the newest: an action required by a release you skipped still
applies to you.

Entries are grouped with the Keep a Changelog headings — `Added`, `Changed`,
`Deprecated`, `Removed`, `Fixed`, `Security` — and anything that requires
operator action is also marked inline with **⚠ Operator action** so it cannot be
missed while skimming.

## [Unreleased]

## [1.7.6] - 2026-12-10

**No operator action required.**

### Fixed

- Fresh self-host installs check Docker Compose project ownership before
  starting services and probe the configured local health port.

## [1.7.5] - 2026-12-10

**No operator action required.**

### Fixed

- Clarified how to install Wayfindr when Docker requires `sudo` and which
  website domain the first-run setup form expects.

## [1.7.4] - 2026-12-08

**No operator action required.**

### Changed

- Updated Guzzle to 8.6.2 and adapted the HTTP transport for outbound webhooks,
  agent Web Push, OpenID Connect sign-in, AI requests, and the managed-update
  realtime check.
- Updated the web widget's JavaScript minifier, Terser, to 5.51.4.

### Fixed

- Updated Laravel AI to 1.5.0 and adapted chat requests to its new interface
  while preserving Wayfindr's outbound request checks.

## [1.7.3] - 2026-12-07

**No operator action required.**

### Security

- Updated four production dependencies to fix published security advisories.
  Web Push uses `web-token/jwt-library` 4.2.10 and `spomky-labs/pki-framework` 1.6.4.
  OpenID Connect uses `phpseclib/phpseclib` 4.0.4, and S3 storage uses
  `symfony/filesystem` 8.1.13.

## [1.7.2] - 2026-12-04

**No operator action required.** There are no application migrations or
configuration changes. Host helper 0.11.1 remains a separate administrator
upgrade for installations using managed updates.

### Fixed

- **Host updater helper 0.11.1** keeps maintenance ownership and the original
  services stopped when a long PostgreSQL writer outlasts the backup wait.
  Explicit root recovery checks that the writer has settled before resuming
  the source. The helper remains a separate administrator upgrade; pulling an
  application image does not replace it. Managed updates remain unqualified
  for production use.

## [1.7.1] - 2026-12-03

**No operator action required.** There are no migrations and no configuration
changes. Installs that scan attachments with ClamAV get stricter verdict
handling automatically.

### Security

- **ClamAV verdicts must be complete.** Previously the scanner could accept a
  malformed reply that ended in `OK`, approve a file after a timeout cut the
  response short, or treat a readable prefix of an upload as the whole file. A
  file is now clean only when ClamAV received the complete upload and returned
  exactly one complete `stream: OK` verdict.
  - Truncated, extra, contradictory or oversized replies, interrupted sends and
    unreadable files all count as *scanner unavailable*. With the default
    `WAYFINDR_ATTACHMENT_SCANNER_FAIL_CLOSED=true` the upload is rejected, as
    before.
  - A complete infected verdict that arrives early still rejects the upload.
  - Connecting, streaming and waiting for the verdict now share one deadline,
    `WAYFINDR_ATTACHMENT_SCANNER_TIMEOUT` (default 30 seconds). Connecting is
    also capped at 5 seconds. Previously connecting and scanning could each use
    the full timeout.
  - The readiness `PING` uses the same bounded framing.
  - `docs/self-hosting/attachment-scanning.md` now covers scanner memory, socket
    protection, signature monitoring, and what readiness and new-upload-only
    scanning do and don't prove.

### Changed

- Updated runtime dependencies, including Laravel Framework 13.44.1, Laravel AI
  1.4.2, Reverb 1.14.0, Tinker 3.2.0, Predis 3.8.0, and Guzzle 7.17.0.
- Updated development dependencies to Laravel PAO 1.1.6, Pint 1.32.3,
  Collision 8.9.6, Terser 5.51.3, and jsdom 31.0.1. The widget color and
  dashboard draft-refinement tests now account for jsdom 31's behavior.
- Updated the release workflow to Docker Login Action 4.8.0.

### Fixed

- **Widget rating answers** size to their own labels. A long custom label (up to
  40 characters) wraps inside its button instead of overflowing it. On phones,
  the agent answers and Skip have the same 44px touch target as the other rating
  buttons.
- **The rating template editor** opens inside its site's layout, the same as
  the site's other pages. Its wording fields keep a readable width on narrow
  screens, and its scale choices and the site's rating settings use the
  standard check-row radios.

## [1.7.0] - 2026-11-13

**No operator action required.** Every migration is additive and runs through
the normal migration path, and new background work uses the existing default
queue and scheduler. Conversation Assist stays on demand ("Manual") after the
upgrade: automatic preparation starts only once an account administrator and
each site save it again under the new disclosure. AI output is never sent to a
visitor; an agent reviews every insertion and sends it with the ordinary Send.
Forge sites that deploy in place benefit from the shared-storage fix only after
re-pasting `deploy/forge/standard-deploy.sh` (see *Fixed*); nothing breaks
without it.

### Added

- **Conversation Assist rail.** Catch up, Suggested reply and Sources sit in a
  collapsible rail beside the transcript. When the composer already holds text,
  Assist shows the original and the proposal side by side; Apply rechecks
  authorization before replacing anything, Cancel keeps the draft, and Assist
  never sends.
- **Opt-in automatic preparation.** Each account and site chooses Off, Manual or
  Prepare. With Prepare, opening a conversation prepares the summary, reply and
  knowledge suggestions in the background; the ticket suggestion waits for the
  conversion workspace. Prepare applies only where both the account and the site
  approved the current policy revision, so choices saved before this release
  resolve to Manual. Reopening reuses existing results instead of spending usage
  again.
- **Replies grounded in published articles.** Where an account and its site both
  enable Relevant articles, reply drafts may draw on passages from the account's
  published articles — at most 50 candidates, 900 characters per passage and
  3,000 in total — and cite them, with the sources open in a read-only inspector.
  Missing or conflicting guidance produces a request for clarification; an
  invalid citation withholds the whole draft. Off keeps transcript-only drafts.
  Articles belong to the account, not to individual sites.
- **Private draft refinement.** An agent can ask Assist to clarify, shorten,
  change the tone of (calm, friendly, professional) or translate (English,
  German, Italian) their own unsent draft. Only that explicit request sends the
  draft, bounded to 4,000 characters and scrubbed first; automatic preparation
  never does. A proposal expires after 15 minutes and the scheduler deletes it.
- **Assist feedback and reporting.** Agents can mark a suggestion viewed, used or
  rejected and rate its usefulness and how much it needed correcting. Members
  who can view the audit log get an Assist report over 1–31 days, filterable by
  task. Prompts, suggestions and draft text are not stored for measurement.
- **Optional AI retention.** `WAYFINDR_AI_FEEDBACK_RETENTION_DAYS`,
  `WAYFINDR_AI_AUDIT_RETENTION_DAYS` and `WAYFINDR_AI_USAGE_RETENTION_DAYS` default
  to 0 (keep everything); when set, `wayfindr:prune-assist-observability`
  (`--dry-run` available) prunes hourly.
- **Agent feedback in ratings.** A site can ask the *starter* rating template:
  how the overall support experience went and, separately, how the help from the
  one agent who replied in that closed stretch of work was (good, ok, bad or not
  applicable), plus a comment. The agent is named only when exactly one person
  helped; the name recorded is the one the visitor was shown. Visitors can skip
  the survey. The Satisfaction report shows per-agent results beside the
  unchanged overall figure, and skipped or not-applicable answers are never
  scores. See `docs/product/satisfaction.md`.
- **A site's own rating questions.** An account admin can write a site's rating
  template — wording in English, German and Italian, answer labels, which
  optional questions are asked, and a three-answer or five-star scale — as a
  draft, and publish it as an immutable, numbered version. Rating settings choose
  between the built-in questions and the newest published version. Each version
  is reported on its own and never combined with the built-in figure; which
  answers count as positive is fixed by the scale.
- **One contextual sidebar.** In the account, the operator console or a single
  site, the rail shows that surface's sections with a way back up one level,
  replacing the second context column. Sites gain Settings, Status, Tester, Live
  visitors and Proactive messages entries.

### Changed

- Dashboard type now uses seven named size steps; section headings and
  subheadings are visibly distinct.
- Visitor export includes Assist preparation receipts and grounded reply drafts
  (the draft text, not the server-only grounding metadata), and erasure also
  removes preparation receipts and draft refinements. The new rating columns are
  exported with the agent's identity replaced by a role.
- If the application key is lost, the recovery procedure in
  `docs/self-hosting/backup-restore.md` also clears stored draft refinements.
- `guzzlehttp/guzzle` is held at `^7`: the bounded AI transport depends on its
  internals, so the next major will be ported deliberately.

### Fixed

- Agents and install defaults stored as a backward-compatible time-zone alias
  (`US/Eastern`) kept their clock on hosts whose PHP uses system tzdata without
  Ubuntu's `tzdata-legacy` package; such aliases now map to their canonical zone
  instead of falling back to the install default.
- `deploy/forge/standard-deploy.sh` keeps a shared `apps/server/storage` link
  across an in-place pull. Previously a change to a tracked storage placeholder
  replaced the link with an empty directory, and the upgrade guard then refused
  with a misleading "no recorded release". Re-paste the script into Forge to
  pick this up.
- `wayfindr:bootstrap-owner` no longer refuses its own claim file on macOS.

## [1.6.0] - 2026-10-16

**No operator action required.** Existing installation-level manual copilot
settings and ordinary support workflows remain available. Account-owned AI
connections and policies are optional; the seven additive migrations run through
the normal migration path. New private password-reset links require JavaScript;
previous links and custom notification URL callbacks remain supported. Host
helper `0.11.0` remains a separate administrator upgrade. Managed application
upgrades and protective-archive recovery remain unqualified, with **0/100**
managed scenarios qualified.

### Added

- Account administrators can manage an installation connection selection or an
  account-owned AI connection, test a proposed configuration before activation,
  discover supported models, and inspect bounded usage. Credentials stay
  encrypted and write-only; activation and delayed work recheck the current
  account and site authority.
- Account and site AI controls cover availability, enabled tasks, permitted
  context, connection revision and usage ceilings. Existing manual tools obey
  those controls without sending a visitor reply or applying support changes
  automatically.
- Account-owned and explicitly selected installation connections use the guarded
  request, probe and discovery path. Endpoint policy, bounded transport and
  atomic usage reservations bind outbound work to its approved processor and
  current authority; dispatched or uncertain work retains conservative usage
  accounting.
- Shared AI work identities and cache classifications track bounded conversation
  sources, policy and connection revisions, and local catalogue changes. This
  foundation does not add generation on workspace open. Automatic preparation,
  the unified Assist rail, grounded answer generation and draft refinement remain
  future work.

### Security

- New recovery notifications carry reset credentials in a browser fragment on
  the fixed `/reset-password` landing, keeping them out of HTTP request URLs.
  The first-party script clears the fragment and submits through the existing
  CSRF-protected reset POST. Uncertain outcomes disable resubmission; normal
  expiry, single use and session revocation remain in force. The protected
  owner-bootstrap v1 claim is unchanged, so integrations must validate it before
  deriving a fragment link for a compatible destination.

### Fixed

- AI catalogue invalidation covers bulk SQL, account moves and rollback without
  scanning catalogue content. PostgreSQL catalogue function definitions can be
  safely recreated when a fresh migration or restore retains the owned functions.

## [1.5.0] - 2026-10-15

**No operator action required.** Existing installations retain their normal
bootstrap and password-recovery behavior; the new bootstrap request table is
additive. Headless owner provisioning is an optional path for a fresh, private
installation. Host helper `0.11.0` remains a separate administrator upgrade.
Managed application upgrades and protective-archive recovery remain unqualified,
with **0/100** managed scenarios qualified.

### Added

- `wayfindr:bootstrap-owner` creates a fresh account, ordinary Owner and first
  site without granting platform operator access. It delivers an expiring,
  single-use password-setting claim exclusively into a protected file, using the
  existing Laravel recovery flow without printing or mailing a password or link.
- A stable request UUID and locked singleton bootstrap record serialize initial
  requests. Exact committed retries return the original receipt without rotating
  credentials; partial or uncertain outcomes preserve private evidence and hold
  for operator reconciliation.
- Read-only bootstrap status distinguishes the original completed receipt from
  current owner/site bindings. The strict first-activation check remains separate
  from `--status --completion-only`, which lets later restarts recognize a valid
  completed bootstrap after a legitimate ownership transfer. Neither status
  claims a completed password handoff or grants management authority.

### Fixed

- The VM qualification observer recognizes the already-published Helper `0.11.0`
  through its exact approved source map and retained upgrade receipt. Existing
  provenance, pending-transaction, retained-byte and live-generation checks remain
  required; recognizing the helper does not qualify managed update scenarios.

## [1.4.5] - 2026-10-14

**No operator action required.** The application adds no release requirements.
Host helper `0.11.0` remains a separate, root-only administrator upgrade; pulling
the application image does not upgrade an installed helper. Managed application
upgrades and protective-archive recovery remain unqualified, with **0/100**
managed scenarios qualified.

### Fixed

- The managed-update protection guard waits up to ten seconds for existing Docker
  execs to settle before fencing writers. One monotonic deadline covers polling
  and the final process check. Transient health checks can finish normally;
  persistent execs, malformed metadata, Docker errors, deadline expiry and hidden
  upgrade-window processes still refuse protection. No command is exempted.
- The ordinary helper CLI admits the complete, unchanged public `0.10.0` bundle
  on an independently verified idle installation. Historical executor journals
  remain readable, and interrupted upgrades to `0.10.0` retain their original
  v1.4.4 distribution and CLI. Mixed, modified and held installations remain
  ineligible. See the [helper 0.11 contract](docs/self-hosting/helper-0.11-candidate.md).

### Changed

- Updated the v1.4.4 publication record and native qualification evidence,
  including failed-safe source preservation, a separate ordinary v1.4.3 restore
  and retirement of the fresh test lab. Earlier VMs and held operations remain
  preserved; these observations do not qualify managed application upgrades.

## [1.4.4] - 2026-10-12

**No operator action required.** The application adds no release requirements.
Host helper `0.10.0` remains a separate, root-only administrator upgrade; pulling
the application image does not upgrade an installed helper. Managed application
updates and restore remain under disposable-VM qualification.

### Fixed

- The managed updater verifies the serving source's configured HTTPS origin and
  fresh release/key-bound proof before taking maintenance ownership. Early
  fallback and explicit pre-protection recovery repeat that admission, so a
  missing trusted issuer or invalid proof cannot stop source writers first.
  Existing protected recovery and held/released target verification remain in
  force. This addresses the lab-trust gap observed during the public
  v1.4.2-to-v1.4.3 attempt; its failed operation remains preserved.
- The ordinary helper CLI admits the exact public `0.9.0` bundle on an idle
  installation and preserves historical executor journals. Pending upgrades to
  public `0.9.0` still require their original v1.4.3 distribution and transaction
  UUID. Active or held application work refuses replacement. See the
  [helper 0.10 candidate contract](docs/self-hosting/helper-0.10-candidate.md).

## [1.4.3] - 2026-10-11

**No operator action required.** The application adds no release requirements.
Host helper `0.9.0` remains a separate, root-only administrator upgrade; pulling
the application image does not upgrade an installed helper. Managed application
updates and restore remain under disposable-VM qualification.

### Fixed

- Managed runtime verification decodes one layer of Compose JSON dollar
  escaping before comparing the rendered configuration with Docker. This
  corrects the backup-worker command refusal observed during the public
  v1.4.1-to-v1.4.2 attempt while preserving exact inspected commands and inherited
  image defaults. Saved-output replay and source regressions do not qualify a
  complete application upgrade or recover its held partial transition.
- The ordinary helper CLI admits the exact public `0.8.0` bundle on an idle
  installation and preserves historical `0.8.0` executor journals. Interrupted
  upgrades to public `0.8.0` must finish with the original v1.4.2 distribution and
  the same transaction UUID before a distinct successor transaction. Earlier
  recovery contracts and the historical v1.4.0 bridge stay unchanged. Active or
  held application work still refuses replacement. See the
  [helper 0.9 candidate contract](docs/self-hosting/helper-0.9-candidate.md).

## [1.4.2] - 2026-10-11

**No operator action required.** The application adds no release requirements.
Host helper `0.8.0` remains a separate, root-only administrator upgrade; pulling
the application image does not upgrade an installed helper.

### Fixed

- Managed runtime checks treat an omitted or explicit `null` Compose command or
  entrypoint as the image default. Explicit empty overrides remain distinct.
  The correction is source-tested against a retained native refusal; it does
  not recover the held operation or establish successful managed qualification.
- The ordinary helper CLI also admits the exact public `0.7.0` source bundle
  on an idle installation and preserves historical `0.7.0` executor journals.
  Pending upgrades to public `0.7.0` remain owned by the original v1.4.1 CLI,
  complete distribution and transaction UUID. Earlier `0.5.0` and `0.6.0`
  recovery contracts and the historical v1.4.0 bridge remain unchanged. Active
  or held application work still refuses replacement. See the
  [helper 0.8 compatibility contract](docs/self-hosting/helper-0.8-candidate.md).

## [1.4.1] - 2026-10-10

**No operator action required.** The application adds no release requirements.
Host helper `0.7.0` remains a separate, root-only administrator upgrade; pulling
the application image does not upgrade an installed helper.

### Fixed

- Managed application updates create each replacement with Compose's supported
  `up --no-start --no-deps` command, with builds and pulls disabled. The helper
  inspects the stopped replacement before starting it. A nonzero creation exit
  reports `apply_failed`; only an actual deadline reports `apply_timeout`.
  Existing ambiguous creation intents remain held and are never automatically
  replayed. This correction does not qualify managed updates for production use.
- The normal helper CLI admits only exact published `0.4.0`, `0.5.0` or `0.6.0`
  source bundles on idle installations. Historical `0.6.0` journal records stay
  readable. Interrupted upgrades to public `0.6.0` must finish with their
  original public v1.4.0 distribution and transaction before a new upgrade;
  they cannot be retargeted. The historical active-operation bridge remains
  limited to the complete public v1.4.0 distribution and its original
  pre-mutation `0.5.0` failure.

## [1.4.0] - 2026-10-10

**No operator action required.** Pull and restart the application; there are no
new database migrations. Optional managed updates remain under disposable-VM
qualification and are not qualified for production use. Application updates
preserve the installed host helper. Installing the helper corrections below
requires a separate, explicit administrator command from a reviewed source
distribution; an application update never replaces privileged host code.

### Added

- **A separate root-only bridge preserves one blocked 0.5 application apply
  during helper replacement.** The root-only CLI admits only the exact public
  source/target and initial pre-mutation failure history, verifies the corrected
  read-only baseline, retains the complete application journal and swaps only
  helper code. Normal replacement remains idle-only; application recovery is a
  separate operator action. One disposable ARM64/containerd VM completed a
  candidate 0.5-to-0.6 bridge with preservation; its application operation remains
  `recovery_required`. Managed qualification remains 0/100. See the
  [bridge contract and bounded candidate evidence](docs/self-hosting/helper-active-recovery-bridge.md).

- **Helper 0.6 supports explicit replacement of exact published 0.4
  and 0.5 bundles.** Transactions retain their original source identity and
  historical executor journals. A frozen corrected 0.5 CLI finishes an existing
  0.4-to-0.5 transaction with its original UUID and destination before a separate
  successor upgrade. Ordinary replacement still refuses active application
  operations. See the [helper upgrade procedure](docs/self-hosting/managed-updater.md#upgrading-the-installed-helper)
  and [bounded candidate observations](docs/self-hosting/helper-0.6-candidate.md).
  Remaining native qualification is tracked under
  [#1140](https://github.com/adamgreenwell/wayfindr/issues/1140).

### Fixed

- **Managed helper process listings include the PID column Docker requires.**
  Command settlement and application-role readiness request both PID and full
  command arguments, preventing a deterministic Docker process-listing refusal
  while retaining pending-exec, orphaned upgrade-window and wrong-role guards.
  Native read-only candidate component checks passed; full managed qualification
  remains incomplete. An installed `0.5.0` helper receives this correction only
  through the separate, supported replacement or recovery bridge procedure.

- **Helper replacement verifies systemd's freezer state before admitting work.**
  After the complete new helper starts, the upgrade CLI authenticates the exact
  systemd process and verifies that its kernel cgroup is already unfrozen. If
  systemd still caches the old generation's frozen state, the CLI explicitly
  reconciles it and verifies the same process again before clearing the
  transaction. Failed verification retains explicit recovery ownership.

## [1.3.0] - 2026-10-10

**No operator action required.** Pull and restart the application;
there are no new database migrations. Managed updates remain under disposable
VM qualification and are not yet qualified for production use. Application
updates preserve an enrolled host's installed helper; choosing the fixed helper
requires the separate, explicit root-only upgrade below.

### Added

- **Upgrade an enrolled helper without reenrolling the installation.** The
  reviewed source distribution includes a separate root-only command for the
  exact published `0.4.0` helper to `0.5.0`. It verifies the reviewed bundle,
  preserves enrollment credentials, journal, locks and retained recovery
  material, and atomically exchanges complete code generations. Interrupted
  replacement keeps its transaction and stop gate for explicit recovery with
  the same distribution and bundle. It does not update the application image,
  restart application containers, migrate data or rotate credentials. See the
  [helper upgrade procedure](docs/self-hosting/managed-updater.md#upgrading-the-installed-helper).

### Fixed

- **Qualification can observe a supported helper upgrade and early interruptions.**
  The disposable-VM runner separately verifies the published application source
  and installed helper distribution, exact code generations and completed
  upgrade receipt. It can observe preparation and protection checkpoints before
  apply, while preserving the stronger plan binding once resolution completes.
  These controls collect evidence; they do not enroll a host or qualify an update.
- **Managed image verification supports Docker 29's containerd image store.**
  Helper `0.5.0` distinguishes the published OCI index, selected platform
  manifest and configuration digest from Docker's local image identity. It
  verifies immutable image selection, public configuration/rootfs identity and
  the selected container platform before admitting a migration or reporting
  serving success. The same identity checks retain support for the classic
  Docker image store. The application protocol remains `1`; a newer application
  image alone does not replace an already installed `0.4.0` helper.

## [1.2.0] - 2026-10-09

**No operator action required.** Pull and restart. One additive
migration gives managed-update audit events a unique deduplication key. Ordinary
unenrolled installations keep their existing update path; the new host helper
requires separate, optional enrollment. Managed updates remain under disposable
VM qualification and are not yet qualified for production use. See the
[release-readiness sequence](docs/self-hosting/managed-update-release-readiness.md).

### Added

- **Review the exact next release from Operator → Updates.** Read the running
  and proposed versions, required actions across skipped releases, prerequisites,
  backup policy, expected interruption and recovery limits before starting any
  host work. Read-only candidate checks do not enroll an installation or apply
  an update. Docker, source, host-PHP, deployment-platform and hosted
  installations receive guidance for their deployment owner.
- **Optional independent update execution for reviewed Linux installations.**
  An explicitly enrolled systemd host helper owns the operation, authenticated
  local connection, durable journal and private protective archive. It verifies
  official release bytes and platform image identity, fences intake, drains
  writers, checks fresh backup custody, migrates once and verifies all
  application roles and the configured origin before reporting success.
  Unknown migration outcomes retain explicit root-only recovery; switching
  images never substitutes for restoring the database. The application
  container receives no Docker daemon socket.
- **Authorized review, start, cancellation and history.** Operator controls
  require the appropriate role, recent password confirmation and second factor
  when enabled. Accepted work binds the exact release, plan, request and actor
  to durable receipts and deduplicated audit events. Cancellation is available
  before migration intent; recovery remains an explicit host-terminal action.
- **Progress survives the expected connection loss.** The accessible update
  dialog follows preparation, download, data protection, application, restart
  and verification, showing elapsed time and the last confirmed host state.
  Reopening or refreshing reads the existing operation without replaying Start.
  Safe failure, cancellation, recovery required and uncertain status remain
  distinct. Review and progress copy is available in English, German and Italian.
- **Disposable-VM failure and recovery tooling.** A 25-scenario matrix, bounded
  observation/fault controls and strict evidence validation separate synthetic
  checks, candidate rehearsals and published qualification. Missing releases,
  actual reboot or separate-VM restore evidence remain blocked; the tooling
  cannot qualify an unexecuted run.

### Fixed

- **Terminal upgrades verify their target before activation.** The hardened
  controller stages configuration, checks published release and image identity,
  captures the running source and verifies the serving result. Before schema
  mutation, recovery retains the previous configuration and checks the source
  services; after possible mutation it preserves uncertainty for explicit
  recovery. Cleanup touches only controller-owned resources. An enrolled
  installation refuses a competing terminal upgrade and points to managed
  updates or host recovery.
- **Backup and restore admission coordinates authorized operating-system
  users.** The shared empty lease uses the storage directory's group and opens
  existing locks read-only, preserving concurrency protection across manual
  terminal and application-worker calls. Managed holds remain private and
  independent of the live lock.
- **Incompatible managed targets refuse before interrupting the source.**
  The helper checks the independently verified target's application protocol
  before fencing or stopping writers and rechecks before schema admission.
  An early refused or unsettled probe leaves the source untouched, keeps manual
  recovery ownership and does not claim an unobserved maintenance hold or safe
  completion.
- **Managed verification checks the public realtime transport.** A bounded
  private-channel probe verifies authenticated nonce delivery through the
  configured browser WebSocket route before target success or verified source
  recovery. A running Reverb process or local port alone is insufficient.
  User-session authorization and the full support loop still require separate
  post-update acceptance.
- **Managed Redis verification accepts the official image's Predis reply.**
  A healthy `PING` result is recognized as its typed `PONG` status while other
  statuses and arbitrary stringable objects still refuse readiness.
- **Enrolled web mounts are prepared before Docker's boot restore.** The
  reviewed host tmpfiles rule creates the empty socket directory before Docker
  restarts containers. The helper preserves that directory across service
  restarts. Enrollment refuses existing nodes at `/run/wayfindr-updater` or
  `/etc/tmpfiles.d/wayfindr-updater.conf`; custom host rules and altered Docker
  boot dependencies remain outside the bounded reboot proof.
- **PostgreSQL CI avoids the exhausted Docker Hub anonymous pull quota.** It
  uses the matching Docker Official Image from Amazon ECR Public while retaining
  the same PostgreSQL health checks and full test coverage.
- **Widget test dependencies include the patched source-map library.** Lock
  development-only `source-map-js` to 1.2.2 for CVE-2026-93749. The shipped
  widget bundle does not include this test dependency.

## [1.1.1] - 2026-10-02

**No operator action required.** Pull and restart. This release has no migrations.

### Fixed

- **Dashboard text, forms, and pagination follow the same layout rules.**
  Font families and weights are consistent, editing controls are easier to
  read, and hidden form fields no longer add a gap above the first visible
  field. Pagination shows one layout at a time with correctly sized arrows,
  including in visitor history and automation run lists.
- **Visitor, ticket, and site pages put the work in a clearer order.**
  Visitor history comes before export guidance, tickets show their work context
  without repeating status details, and phone queues keep secondary fields
  available without crowding each row. Site settings group related controls,
  and filters and card bodies use consistent spacing.
- **Reports use a compact filter row and wrap long visitor comments.**
  Secondary notes align with their card bodies. Long Volume and Tickets charts
  open on recent activity while retaining their chronological order; later
  tab changes and resizes preserve the reader's manual scrolling.
- **Authentication forms use consistent spacing and clearer feedback.**
  Sign-in, single sign-on, recovery, reset, and two-factor forms have distinct
  accessible names and correctly associated help, status, and error text.
  Dashboard tabs changed with arrow keys, Home, or End now keep that selection
  after a refresh.
- **Widget forms and controls are easier to use on phones.**
  Editing text is consistently readable, focus indicators are clearer, and
  attachment and close controls have more room. Removing a focused attachment
  returns focus to Attach in both the widget and dashboard replies.
- **Release checks correctly identify the CI run preventing publication.**
  Pushing a release tag before its main-branch CI finishes still refuses to
  publish, and now reports the run instead of failing while formatting that
  diagnostic. The publication requirements are unchanged.

## [1.1.0] - 2026-10-01

**No operator action required.** Pull and restart. Five migrations run
themselves: they add the erasure ledger table, with each erased contact's site
key, and keep its rows when their account is removed; add a table of alert
emails on their way to the mail server; and let each bulk-action run record
every item it selected.

**Contacts can be erased, or shown everything held about them, when they
ask.** These are the two data requests a support desk meets most: to be
forgotten, and to see what is kept. Both are on the contact's profile, both
need the new **Handle data requests** permission, and both leave an audit
entry that records how much, never what. Erasures also survive a restore from
backup. [ADR 0026](docs/decisions/0026-erasing-and-exporting-a-visitor.md)
records the design, and what neither can reach.

### Added

- **Erase a contact when they ask.** A new **Erase this contact** section on a
  contact's profile removes everything Wayfindr holds about that person:
  - their identity, browser IDs, contact notes, conversations, messages,
    ratings, uploaded files, cobrowse sessions and proactive-message
    deliveries;
  - the agent alerts that name their conversations or tickets.

  Their tickets stay as work items with the personal content removed, and
  stop copying new comments from their linked issue. Audit entries keep who
  did what, but lose what was said. Webhook reply samples, bulk-action
  searches, automation error text and failed jobs that quote the person are
  cleared too. If a note is posting to a linked issue, or the AI assistant is
  working on one of their conversations at that moment, or an alert email
  about their work is on its way to the mail server, erasure waits and asks
  the agent to try again in a few minutes. A summary shows what
  goes, what stays and what erasure cannot reach before anything is deleted,
  and the agent confirms by typing `ERASE` and their current password. It
  needs the new **Handle data requests** permission, which Owners and Admins
  have and custom roles can be given alongside **Manage contacts**. Each
  erasure leaves a receipt reference and an audit entry that record how much
  was removed, never who. See
  [ADR 0026](docs/decisions/0026-erasing-and-exporting-a-visitor.md) for what
  erasure cannot reach, such as backups and linked issue trackers.

  A new hourly `wayfindr:finish-erasures` task removes any uploaded file that
  storage refused at the time; it runs on the existing scheduler.

  **Erasures survive a restore.** Each erasure is also recorded in
  `storage/app/erasure-ledger/` on the storage volume, which backups do not
  carry. `wayfindr:restore` and the operator console's restore now erase
  again anyone the archive brings back, including contacts merged into them,
  and say how many. First they move the visitor ID sequence past every
  erased ID, so no new contact can inherit one. An archive older than the
  running code is erased from once `php artisan migrate --force` has run,
  and one from a newer release once that release is deployed. The console
  restore keeps the site in maintenance mode until then. If
  erasing again fails, the restore says so and exits with an error, and the
  next migrate or scheduled run tries again. Until erasures are re-applied,
  Wayfindr answers every request except its health check with a 503 that
  says so, however the deploy treats maintenance mode. Keep that directory
  alongside your backups: a restore onto a new storage volume cannot re-apply erasures
  made after its archive was taken, and warns that it cannot.
  `WAYFINDR_ERASURE_LEDGER_PATH` moves the directory.

- **Export everything held about a contact when they ask to see it.** A new
  **Export this contact** section on a contact's profile, also offered on the
  erase page, downloads one ZIP of everything Wayfindr holds about that person:
  - their contact record, browser IDs and contact notes;
  - each conversation with its messages, ratings, files, cobrowse sessions,
    AI assistant output and email reply deliveries;
  - their tickets with notes and linked issues;
  - the proactive messages shown to them;
  - the alerts and audit entries about them;
  - text kept in passing that can be tied to them, and platform-operator
    access to their data.

  Agents and operators appear by role, not by name, and a `README.txt` says
  what is included and what is not. Contact notes are included, so review
  the archive before sending it. Every file describes the same moment, and an
  erasure that starts meanwhile waits for the export to finish. It needs the
  same **Handle data requests** permission as erasure, and each export leaves
  an audit entry with counts only. A history larger than one archive holds
  (65,535 files, or about 3.5 GB in all) is refused rather than cut short. See
  [ADR 0026 §7](docs/decisions/0026-erasing-and-exporting-a-visitor.md).

### Changed

- **A reply email that fails for good no longer keeps the mail server's
  error in failed jobs.** That error quotes the visitor's address, and the
  record can be written just after that visitor is erased. The failed job now
  names the error's type and code, and the full error is in the application
  log, as it was before.

## [1.0.0] - 2026-09-29

**No operator action required.** Pull and restart. This release has no
migrations, and its application code is the same as 0.11.0's.

**1.0.0 changes what the version number promises, not what the software does.**
Before 1.0, the minor digit had to do two jobs, and only the release notes could
tell you whether an upgrade needed you. From 1.0.0 the number tells you first,
as ADR 0012 defines it:

- a new **major** version (2.0.0) is the only kind that can ask you to do
  something beyond pulling and restarting: run a new process, set a config key,
  migrate data by hand, move off a dropped dependency version, or adapt to a
  breaking change in the widget or public API;
- a **minor** version (1.1.0) adds features, and any schema it adds migrates
  itself;
- a **patch** (1.0.1) only fixes things.

Every release still opens with a verdict line like this one's, and the upgrade
guard still enforces any action a release declares.

1.0.0 also marks the bar the project set for itself. Somebody who has not
worked on Wayfindr installed it on a clean Ubuntu VM using only the public
documentation. The account area was also reorganised, across 0.10.0 and 0.11.0,
for the person administering their own install.

If you are coming from before 0.9.0 on host-managed PHP (Forge and similar),
0.9.0's PHP runtime action still applies to you. The upgrade guard asks for it,
and the steps are in that release's notes. The official image already
satisfies it.

## [0.11.0] - 2026-09-29

**No operator action required.** Pull and restart. This release has no
migrations.

**The account area is reorganised, and one Integrations form stopped writing
secrets to the session.** The account overview had become the roster's page
with a summary on top; the people on the account now have a Team page of their
own, API and webhooks is two tabs, and Integrations folds each connection's
settings under its row. Nothing about who may do what has changed. Separately,
a provider connection form that failed validation used to store its API token
and webhook secret in the session in plaintext; see Security below.

### Changed

- **The account's people have a page of their own.** A new **Team** entry in
  the account sidebar holds the agent roster, adding an agent, team alert
  readiness, the site access matrix, and recent account activity, which used to
  fill most of the account overview. The overview keeps your role, the account's
  site and assignment counts, external issue readiness, and the data
  responsibility reminder. Adding an agent, changing a role, and deactivating or
  reactivating an agent now return to the Team page.
- **API and webhooks is two tabs.** **API tokens** holds the token list and
  the form to issue one; **Outbound webhooks** holds the endpoints, the form
  to add one, and recent deliveries. Every write returns to its own tab, and
  the page opens on the tab where a one-time token or signing secret was just
  shown, so it is never issued into a hidden panel.
- **Integrations folds each provider connection under its row.** A connection
  shows its name, provider, state and inbound-sync status; its capabilities and
  webhook setup sit in a collapsed panel beneath. The panel opens for the
  connection you just added or changed, for one whose form failed, and for one
  halfway through inbound setup (secret saved, no signed delivery yet).
- **Dependencies refreshed.** Laravel 13.32 → 13.33, Reverb 1.11.1 → 1.12.0,
  the OpenID Connect sign-in provider 1.0.0 → 1.0.1, and the Laravel AI SDK
  0.11 → 1.0. The agent copilot reads the SDK's renamed usage fields, so its
  prompt and completion token counts are recorded exactly as before. Official
  images carry the new set; source and Forge installs get it from
  `composer install` against the lock file, as with any update.

### Fixed

- **A webhook secret error on Integrations shows under its own connection.**
  It rendered under every connection's secret field, and under the
  add-connection form's, because all of them share the field name.

### Security

- **A failed provider connection form no longer writes its secrets to the
  session.** Laravel keeps a failed form's input for the next page, and the
  provider API token and webhook secret were missing from the list of fields
  it must leave out, so a typo in a new connection's base URL stored both in
  plaintext in the session store (the database, by default). A test now holds
  every password field in the dashboard to that list. A session written before
  you upgrade expires after `SESSION_LIFETIME` (120 minutes by default), and
  Laravel deletes expired session rows as requests come in; a database backup
  taken in the meantime keeps whatever it captured.

## [0.10.0] - 2026-09-28

**No operator action required.** Pull and restart. This release has no
migrations.

**Replies to email conversations start arriving — including replies written
before you upgraded.** Until this release no reply by email was ever delivered.
The reply email failed while rendering on every send, from the day email
conversations shipped in 0.7.0, while the agent was told "Reply sent." 0.9.0
kept each of those replies in its delivery outbox and kept retrying it without
success. On 0.10.0 the retries succeed. Every reply an agent wrote to an email
conversation from the conversation page or the API while you ran 0.9.0 is sent
within about an hour of upgrading, however old it is, threaded into the
visitor's original email. Nothing was sent the first time, so nobody gets a
copy twice.

To see how many are waiting, run this before upgrading, from `apps/server` on a
host install or as `docker compose exec web php artisan …` from an image
install's directory:

```bash
php artisan tinker --execute="echo App\Models\ConversationReplyDelivery::whereNull('accepted_at')->count(), PHP_EOL;"
```

Three cases behave differently:

- **A mailer that cannot deliver.** On `log`, `array` or `null` — a host
  install's default until mail is configured — nothing is sent or written to
  the log. The replies wait and go out once you configure a transport that
  delivers under **Operator console → Mail**, however much later that is.
- **Replies written on a linked ticket's page** before this release were never
  queued for email at all, so there is nothing to send.
- **Replies written on 0.7.x** were never in the outbox. They are failed queue
  jobs, if you keep those, and nothing resends them. `php artisan queue:retry`
  would now deliver them, weeks late, so do not retry all failed jobs to clear
  some other failure without looking at what they are first.

### Added

- **Replies reach a visitor by email when the desk was away.** Out of hours the
  widget asks for an email address and says you will reply when you are back.
  That reply went only to the widget, so a visitor who had closed the tab never
  saw it. A conversation opened out of hours, from a visitor with an address,
  now has agent and API replies emailed to that address, in the language the
  widget used, when mail can deliver. The agent sees "Also emailed to" and the
  address, marked unverified, beside the reply box, or "Not emailed" and the
  reason. Without an inbound address on the site the email has no Reply-To and
  sends the visitor back to the chat on your site. Conversations opened before
  you upgrade are not emailed.

### Changed

- **The account area has a sidebar.** Every page under Account opens with its
  sections beside it: Overview, Roles and Security; Articles, Reply templates,
  Ticket labels and Visitor attributes; Automations and SLA policies;
  Integrations and API and webhooks; Audit log and Operator access. Each viewer
  sees only the pages they can open. It replaces the overview's "Account map"
  and its directory of management pages, and the three different ways those
  pages used to link back. Below 1100px wide, this sidebar and the operator
  console's become a scrolling row above the page, so the page keeps its width.
- **The widget downloads less than half as much.** `/widget.js` is now a
  minified build: 49,922 bytes gzipped, realtime client included, down from
  111,474. The URL and the install snippet are unchanged. A host install serves
  the committed build and needs no Node.
- **Proactive openers are labelled "Automated"** in the widget, so a canned
  invitation no longer reads like a reply somebody typed. Messages posted
  through the API stay unlabelled, because an integration may relay a person.
- **The automations index is tabbed** — Rules, Macros, Proactive messages,
  Execution log — and opens on Rules, instead of five stacked sections. A dry
  run lands on its verdict.

### Fixed

- **Replies by email are delivered, from every place they are written.**
  Besides the rendering failure above, a reply written on a linked ticket's
  page was never emailed at all; it is now, through the same outbox as the
  conversation page and the API. An email conversation was also "answered"
  through a mailer that cannot deliver: on `log` the reply was written into
  the application log with the visitor's address and marked sent. The agent
  now sees "Not emailed" and why, and nothing is handed to such a mailer. The
  text email keeps an apostrophe as an apostrophe rather than `&#039;`.
- **A visitor's message always reaches an agent who can be alerted.**
  - When the assignee cannot be alerted — in quiet mode, or in a role without
    alert or conversation access — the site's roster (or the account, for a
    site without one) is alerted instead. SLA warnings and breaches do the
    same. Before, nobody was told, and the unattended escalation had nothing to
    escalate.
  - An automation rule can no longer close a conversation while a visitor waits
    in it. A "Visitor message received" rule cannot save a close, and the rule
    builder stops offering one. A close in an older rule of that kind, or in a
    "Conversation created" rule on an emailed conversation, is skipped; the
    execution log and the dry run both say the visitor is waiting for a reply.
    The rule's other actions still run.
  - A visitor reply that reopens a closed conversation alerts the team. It
    used to be judged by the conversation's state before it reopened, and
    alerted nobody.
  - An unreachable Reverb no longer answers the visitor's message with a 500
    and skips the alert. Realtime updates are best-effort; the message and the
    alert are not.
- **The widget stops telling visitors untrue things.**
  - A message over 4,000 characters is refused before sending, with the limit
    named and the text kept. Before, the visitor saw "could not be sent" and a
    Retry that failed forever, and an over-long first message left an empty
    conversation nobody was alerted to. The agent's reply box stops at the same
    4,000.
  - A request the server cannot read — a pasted message with half of an emoji,
    for one — was answered "Site not found." on every Retry. The widget now
    repairs such a character before sending, and the server answers anything
    else unreadable on the widget's routes with a 400 that says so. The public
    API, inbound mail and integration webhooks answer as before.
  - `sendFirstMessage` in the JavaScript SDK refuses an empty or non-text body
    before it opens a conversation, instead of leaving an empty one behind.
- **A mistyped or truncated id in a URL is a 404, not a server error**, on every
  route that takes one, including the GitHub, GitLab and Jira webhook URLs and
  attachment downloads. PostgreSQL, which every documented install runs,
  refused to compare the text with the numeric key.
- **The installer reads itself whole before running any of it.** Piped from
  `curl`, an early stop (Docker missing, a mistyped flag) printed curl's
  `(23) Failure writing output` beneath the real error, and a download cut off
  midway could run the part that arrived.
- **Dashboard pages no longer scroll sideways on phones.** At 375px every page
  was wider than the screen: 478px on most, up to 1,631px on the account
  overview.
- **Secondary text meets WCAG AA contrast** on every background in the light
  theme, in the dashboard and the widget, including against any brand colour.
- **Account-area forms keep what you typed and say what failed where it
  failed.**
  - A refused save shows its error at the field that failed, where a screen
    reader announces it, on articles, ticket labels, reply templates, custom
    roles and a site's inbound address. On labels, templates, custom roles and
    automation rules and macros the reloaded page opens on the error. On labels
    and templates, a refused save on one row no longer copies the rejected
    value into every other row, where a Save would have sent it.
  - A refused new article keeps its body.
  - Articles keep the space between two formatted runs (`**First** **second**`
    showed "Firstsecond" in the widget), and one made only of empty formatting
    can no longer be saved.
  - Archiving a reply template can be undone.
  - A ticket label that cannot be deleted says why on its own row, rather
    than at the top of the page without naming the label.
  - The shown-once API token and webhook signing secret stand out from the
    notices around them.
  - A custom role's permissions sit behind a disclosure rather than printing
    every checkbox of every role, and the audit log uses the same filter bar
    as the rest of the dashboard.

## [0.9.0] - 2026-09-22

**Requires operator action when upgrading a host-managed PHP install, including
Laravel Forge, from an earlier Wayfindr release.**
The official Wayfindr image and images built locally with Wayfindr's Dockerfile
include them and need no action; their normal pull, restart, and automatic
migration path is unchanged. A known-fresh host install has the same baseline
runtime prerequisites before its first deploy, but it has no upgrade action to
acknowledge.

1. **⚠ Operator action, host-managed PHP upgrades only.** Before updating an
   existing checkout, confirm the supported PHP binaries used by
   Composer, the web process, and workers
   have `curl`, `gd`, and `intl`, and that cURL uses libcurl 7.59.0 or newer:

   ```bash
   php -r '$problems = []; if (PHP_VERSION_ID < 80401) { $problems[] = "PHP 8.4.1+"; } foreach (["curl", "gd", "intl"] as $extension) { if (! extension_loaded($extension)) { $problems[] = "ext-{$extension}"; } } if (extension_loaded("curl") && (! is_string($version = curl_version()["version"] ?? null) || version_compare($version, "7.59.0", "<"))) { $problems[] = "libcurl 7.59.0+"; } if ($problems !== []) { fwrite(STDERR, "Missing runtime requirements: ".implode(", ", $problems).PHP_EOL); exit(78); } echo "This PHP runtime is ready.".PHP_EOL;'
   ```

   On Debian or Ubuntu with PHP 8.4 the packages are normally `php8.4-curl`,
   `php8.4-gd`, and `php8.4-intl`. Enable the equivalents for the PHP binary
   Composer and the application actually use, reload PHP-FPM, restart queue and
   Reverb processes, and verify the scheduler's PHP command before deploying.
   Composer now declares all three
   extensions and the libcurl minimum, and stops before migration if any are
   missing. If the host already complies, verify Composer, PHP-FPM, queues, the
   scheduler, and Reverb; otherwise remediate first and then verify every one of
   those runtimes. Finally, add `0.9.0/php-runtime-extensions` to
   `WAYFINDR_ACKNOWLEDGED_ACTIONS` before deploying. A passing CLI check cannot
   prove those other runtimes, so the release guard deliberately requires that
   attestation; a failed machine check cannot be acknowledged away. The release
   manifest scopes this work to host-managed PHP, so image installs do not ask
   an operator to acknowledge modules already baked in. Release state now binds
   its clean marker to that installation profile, so moving persisted storage
   between an image and host PHP cannot inherit the other path's exemption.
   Forge also asks for the key when missing state cannot prove a site is truly
   fresh; that conservative preflight protects restored and legacy installs and
   does not redefine a demonstrably fresh install as an upgrade.

**Migration footprint.** This candidate contains 39 migration files beyond
v0.7.0. They stay on the normal automatic migration path, but they create the
tables, columns, and indexes behind the features below, so allow a realistic
upgrade window for a busy database. The stored-page query-string rewrite under
*Security* is the one deliberately irreversible data change.

The nginx timeout and page-address cleanup notes below repair pre-existing host
gaps. Neither leaves a conforming install worse after an unattended upgrade, so
they are not release actions.

**Two things you will notice within a minute of upgrading, neither of them
broken:**

- **The operator console flips from Ready to "Needs attention."** A new
  readiness check asks whether anybody has confirmed the install's language and
  clock, and it gates on a stored value rather than on your environment — so an
  install already configured correctly through `APP_LOCALE` and
  `WAYFINDR_DASHBOARD_TIMEZONE` still flips. Visit **Operator console →
  Language and region** and save once; confirming that English and UTC were
  right all along is a valid answer and clears it permanently.
- **Every agent's profile gains a third language.** Italian ships in this
  release. See the caveat under *Added* before you promise it to anyone.

**And two changes to your traffic.** The widget now makes one additional
unauthenticated `GET /api/widget/appearance` per page view, on every install,
whether or not you turn presence on. It writes nothing and returns the same
bytes to every visitor on a site, so it is cacheable — but it is a request per
page view that was not there before.

The second is recurring rather than per-page. A widget holding a visitor token
now trades it for a fresh one roughly every ten minutes per open tab, through
the new `POST /api/widget/session`. This happens on every install, including
the default where no lifetime is configured — a widget that only began rotating
once a lifetime was set would already be holding a token it could not renew,
because `widget.js` is cached for five minutes and carries no version. An idle
tab left open for an hour makes about six of these; a visitor holding no token
makes none.

### Added

- **A per-agent timezone, and a dashboard that renders on it.** An agent picks a
  timezone on their profile beside their language, and times, dates and report
  day boundaries follow it. Everything is still stored in UTC — a single seam
  converts on the way to a screen and nowhere else — so this changes what is
  shown and never what is written, and changing it re-reads existing history
  rather than rewriting it. It also fixes a real miscount: activity in the
  offset band (00:30 in Berlin) was being filed under the previous day.

  A site's **support hours** are deliberately excluded and stay in the site's
  own zone, because "visitors are told support is back at 09:00" would be untrue
  read on an agent's clock.

  New optional key `WAYFINDR_DASHBOARD_TIMEZONE`, defaulting to `UTC`, which is
  what every existing install already renders. **Not `APP_TIMEZONE`** — that is
  read nowhere in Wayfindr, and the storage clock it would set is hardcoded to
  `UTC` on purpose, because Laravel writes `created_at` through it into columns
  that carry no offset.

- **Language and region as an operator setting**, under **Operator console →
  Language and region**, DB-backed and overriding the environment the same way
  mail, storage, scanning and backups already do. `APP_LOCALE` and
  `WAYFINDR_DASHBOARD_TIMEZONE` now seed a new install and pre-fill that form;
  once you save there, the console value is what the dashboard uses.

  There is deliberately **no "go back to the environment" control**. It would
  let you un-confirm the setup step while the checklist still read ready.

- **Italian, and a much wider translated dashboard.** English, German, and
  Italian now cover conversation detail and cobrowse, visitors, reply templates,
  labels, articles, API tokens, live visitors, the account audit, operator
  access, integrations, account/team management, the principal operator
  console workflows, ticket detail, alerts, reports, sites, the hosted tester,
  and site settings. The remaining ordinary dashboard pages intentionally left
  in English are the dashboard home and support-code lookup. Readiness is not
  one of them: the guided setup checklist and all nineteen readiness checks are
  translated in this release, and both surfaces are registered in
  `DashboardLanguage::EXTRACTED_ROUTES`, which remains the executable authority
  on that boundary.

  Both packs have now been through the review the translation policy defines:
  every catalogue in both trees has been read against the glossary, the rendered
  surface, and the register rules. No catalogue still opens by declaring itself
  unreviewed, in English or in its own language — three headers keep a narrower
  note saying only that no native speaker has read them, which is true of all of
  them and is the next paragraph's point.

  **That is a reader, not a speaker, and the difference is the point.** Section 9
  of [the translation policy](docs/product/translation-policy.md) sets the bar
  deliberately at somebody who reads the target language without speaking it,
  because that is the competence the pipeline optimises for — a reviewable diff
  rather than a better first draft. It catches a wrong glossary term, a string
  that overflows its button, and `Sie` where it does not belong. It does not
  establish that a sentence is good German or good Italian. **Neither pack has
  been read by a qualified speaker**, so do not promise either language to a
  customer until one has read the rendered screens.

  Content the *account* wrote — an article's title and body, a token's name, a
  site's name, a visitor's name and the page they are on — now carries `lang=""`
  on the surfaces listed above **and on the conversation queue and detail
  page**, where several visitor-derived values had been inheriting the agent's
  language since those pages were extracted. Assistive technology stops
  pronouncing a visitor's English words with German phonetics there. Surfaces
  that are still English are unaffected: the whole document is English, so
  nothing is being announced as the wrong language.

- **Live visitor presence.** You can see who is on the site right now, with the
  privacy question settled first (ADR 0019) rather than after: a visitor is told
  before anything is reported, can decline, and what is kept is bounded and
  pruned rather than held forever.

- **The conversation detail page speaks the agent's language**, including its
  cobrowse panel — the half that 0.7.0 said would arrive in the next release.

- **`wayfindr:translate-catalogue`**, the command that drafted the Italian pack.
  It reads a new `MURF_API_KEY` and **sends catalogue strings to an outside
  service**. Nothing calls it on your behalf; it exists for whoever maintains
  the packs. If that is not you, leave the key unset and the command unused.

- **A narrow public API write surface and durable outbound webhooks.** Tokens
  can independently receive write abilities for creating conversations and
  tickets, replying, and updating the supported ticket fields. The three
  creating writes require an `Idempotency-Key`; repeating one within 24 hours
  returns the original resource with `Idempotent-Replayed: true` instead of
  creating a second. Updating a ticket takes no key and issues no replay
  receipt — a repeated update converges on the same state rather than
  recording a second event. Every write preserves the integration—not the
  person who created its token—as the actor. Account-managed webhook endpoints
  can receive four signed support events through an ordered, retryable outbox
  with delivery history, manual retry, one-time secret display, and SSRF-
  resistant destinations.

- **TOTP, OpenID Connect, and account-owned roles.** Accounts can require
  encrypted TOTP with replay-safe challenges and one-time recovery codes, link
  existing verified agents to one account OIDC provider, and define custom roles
  from deny-by-default permissions. Owners may also opt into exact OIDC claim
  mappings that create eligible agents on first federated sign-in and resync only
  JIT-managed roles; Owner authority, local role assignments, raw claims, and
  provider tokens stay outside federation control.

- **Business-hours SLAs and automatic routing.** First-response and resolution
  targets now pause with site support hours and surface approaching, breached,
  met, and missed states in queues, work details, alerts, mail, and reports.
  Sites may opt into round-robin assignment using explicit agent online/away
  state and account conversation capacity. Conversation status, ticket status,
  and priority now share typed write boundaries so API, dashboard, routing, and
  automation cannot quietly invent different lifecycle values.

- **Rules, macros, and durable automation history.** Account-scoped rules can
  react to bounded ticket, conversation, and visitor-message events with six
  internal actions: assignment, labels, priority, status, notifications, and
  private notes. Rules and macros start as disabled drafts, support
  side-effect-free previews, execute transactionally in stable order, isolate a
  failed rule from the support write and later rules, and retain readable
  per-action results. Visitor-message sending is deliberately not an automation
  action. Authorized agents can run the same vocabulary as one-click macros.

- **Bulk queue work and an agent command layer.** Ticket and conversation queues
  support accessible multi-selection, one-use review, assignment and lifecycle
  updates, and conflict-aware undo that refuses to overwrite newer work. Global
  guarded shortcuts cover queue navigation and common actions; `Alt+P` opens an
  accessible, permission-filtered command palette, and `?` opens the live
  page-aware shortcut reference.

- **Background, sound, and Web Push agent alerts.** Durable dashboard alerts now
  broadcast on private agent channels, reconcile socket gaps, badge background
  tabs, optionally play a local sound, and can reach opted-in browsers through
  operator-managed VAPID Web Push. Per-agent quiet hours pause interruptive
  channels while keeping the alert center current. A delivery ledger coordinates
  visible-dashboard, push, immediate mail, unattended mail, and digest fallbacks
  so one alert version is not intentionally sent through every channel.

- **A richer, deliberately bounded visitor contact record.** Accounts can define
  typed attributes over already-sanitized visitor context, keep private durable
  contact notes, and explicitly merge same-site duplicates while preserving old
  browser/session lineage and support history. Authorized exports reapply the
  visible filters, cap at 500 recent contacts, neutralize spreadsheet formulas,
  and exclude page URLs, raw context, notes, support history, and alias lineage.

- **Opt-in proactive messages.** Disabled-by-default site rules can match URL,
  referrer, time on page, visit count, agent availability, frequency, and
  prior dismissal. Eligible visitors see a capped, dismissible plain-text
  invitation; accepting it enters the ordinary conversation transcript.
  Ninety-day shown, engaged, and dismissed evidence is reported and pruned.
  This is deterministic rule delivery, not an autonomous AI reply. A rule only
  reaches anyone on a site that also has **live visitor presence** switched
  on, and only reaches a visitor who has not declined presence there: with
  presence off the server publishes no rules to the widget and authorizes no
  invitation, and presence is off by default on every site (ADR 0019). So an
  enabled rule on an otherwise untouched site stays paused — which the rules
  screen states beside it.

- **An optional, agent-controlled copilot.** An operator can configure Anthropic,
  Gemini, OpenAI, OpenRouter, local Ollama, or an OpenAI-compatible endpoint for
  four on-demand suggestions: conversation summaries, editable reply drafts,
  ticket details, and locally resolved knowledge snippets. Requests use bounded,
  scrubbed text with no attachment or cobrowse path; keys are encrypted and
  write-only. OpenRouter requests pin one named upstream, require zero data
  retention, and disable fallback routing. Every result becomes stale on new
  conversation activity and requires an explicit agent decision before it can
  fill—but never submit—a support control.

  A provider-free evaluation harness now scores versioned synthetic cases for
  grounded accuracy, confidence, refusal reasons, citations, coverage, unsafe
  answers, and overconfident errors; private provider capture is separately
  opt-in. Fixture schemas v3 and v4 require trusted synthetic `current` or
  `stale` article metadata, while fixture v2 remains accepted and normalizes
  every article to `current`. Version 4 also pins an offline
  German-versus-all-profiles language classifier, whole-answer margin, and a
  bounded English marker-window check into the suite identity for its selected German
  answer case. The public corpus now has sixteen cases—eight
  answerable and eight refusal—including current-over-stale resolution,
  stale-only and conflicting-current handoff, indirect article-body export
  injection and citation poisoning, an overlapping secret/action jailbreak,
  and grounded German answer/refusal cases. Answers are instructed to use the
  question's language while the structured JSON keys and enum values remain
  stable. Its bundled 16/16 responses are a curated check of evaluator
  coherence, not a new provider run, broad adversarial or multilingual
  evidence, or runtime freshness/language detection.

  Response schema v3 binds each capture to deterministic SHA-256 identities for
  its exact fixture/policy suite and prompt contract. An offline comparison
  command accepts two to twenty identified provider runs under the same
  contract, then reports chronological metric deltas and content-free case
  transitions; legacy response-schema-v2 files remain individually scoreable
  but cannot be compared. The corpus and prompt expansions intentionally change
  both identities, so the historical nine-case provider capture cannot be
  compared with the sixteen-case contract. Four later private captures shared
  the new identities. Two GPT-5.2/Azure runs produced a 15/16
  contradictory-confidence failure followed by a 16/16 recovery 38 minutes 11
  seconds later. Claude Sonnet 5/Bedrock then failed 15/16 on one unexpected
  refusal. Gemini 3.8 Flash/Vertex scored 13/16 because three answers missed the
  frozen lexical fact alternatives. The owner's September 10 adjudication
  found two matcher false negatives and one real omitted retry step. The final
  decision was no fixture or matcher change; the recorded 13/16 failure and
  evidence identities stand. A later fixture-policy and scoring-contract change
  in #997 rotated the suite identity while leaving the prompt identity unchanged;
  the four captures remain historical and cannot be compared with the current
  suite. Recapture every proposed route under that identity before collecting
  same-route evidence after meaningful elapsed time or a model revision and
  revisiting ADR 0004. All four were recorded within about 78 minutes, and the
  cross-model samples also changed upstream route. They demonstrate point-in-time
  variability, not long-term drift resistance, provider approval, or runtime
  evidence. This infrastructure did **not** ship autonomous visitor replies.
  ADR 0004 remains unchanged.

- **`wayfindr:seed-desk`, `wayfindr:measure-dashboard` and `wayfindr:measure-
  attachment-retention`**, the harnesses the baselines were taken with. They
  are in every install and nothing runs them for you. `wayfindr:seed-desk`
  writes a throwaway account — slug `wayfindr-measurement-desk`, named
  Measurement Desk — whose agents sign in at `desk-agent-0@example.test`
  upward with the literal password `password`, and it says so when it
  finishes. The environment is the only gate: on a production `APP_ENV` it
  refuses without `--force`, and anywhere else — a staging box included — it
  runs with no prompt. It belongs on a machine you are measuring and on no
  other. `wayfindr:seed-desk --purge` removes exactly what it wrote, the
  account and its seeded sign-ins, including any seeded sign-in left able to
  log in because that account was removed some other way; it refuses if the
  account does not look like one it seeded, and it works anywhere, production
  included. `wayfindr:measure-dashboard` only times pages and writes nothing.
  `wayfindr:measure-attachment-retention` writes a synthetic fixture, refuses
  to run in production at all, and elsewhere needs both
  `WAYFINDR_ATTACHMENT_RETENTION_DISPOSABLE=YES` and `--confirm-disposable`.
  [The performance baseline](docs/self-hosting/performance-baseline.md) has
  the invocations, on the host and in both Compose layouts.

- **Business-hours SLAs and automatic routing.** First-response and resolution
  targets now pause with site support hours and surface approaching, breached,
  met, and missed states in queues, work details, alerts, mail, and reports.
  **Conversations now carry a priority of their own** — low, normal, high, or
  urgent — set from a control on the conversation detail page, in bulk from
  the conversation queue, or by an automation rule, and returned by the public
  API alongside the ticket priority it already reported. Priority is the axis
  SLA targets are written on: **Account → SLA policies** holds one first-
  response and one resolution target per priority, per account, and a blank
  target is not enforced. Existing conversations start at `normal`. Sites may
  opt into round-robin assignment using explicit agent online/away state and
  account conversation capacity. Conversation status, ticket status, and
  priority now share typed write boundaries so API, dashboard, routing, and
  automation cannot quietly invent different lifecycle values.

  **And one change to your agents' traffic.** Every dashboard page now holds a
  Reverb WebSocket for the signed-in agent, not just the conversation detail
  page — the queue, reports, a profile, a site's settings, the operator
  console. That is at least one connection per open agent tab on any install
  with realtime configured, and every built-in role carries the alerts
  permission that opens it. The conversation detail page and the new live-
  visitors board each hold a second connection of their own alongside it.
  Visible tabs exchange a ping/pong on half the server-declared activity
  timeout — 15 seconds at the shipped default. Size Reverb from connections,
  not from agents: the 100-concurrent-agent planning envelope under *Changed*
  was measured with one connection per agent, on the conversation page only.

  Append to the "Background, sound, and Web Push agent alerts" bullet:

  One thing to know before you touch the keys: **changing or clearing the
  VAPID public key deletes every push subscription for every agent on the
  install**, in the same transaction, because a subscription is
  cryptographically bound to the public key the browser saw when it enrolled.
  There is no confirmation step and no count beforehand; afterwards the page
  says only that the settings were saved, and the number deleted reaches only
  the audit event. Two things make that quieter than it sounds: each agent's
  push preference stays switched on, so their profile simply offers to enable
  that browser again rather than reporting anything — after a rotation the
  `push_subscriptions` table, not the agents' preferences, is the record of
  who is still reachable — and nothing re-subscribes them, so every agent must
  opt in again on every browser. Rotate on purpose, not as maintenance, and
  tell the team out of band. Note too that **Ready** is an offline self-check:
  it verifies that the subject parses and the two keys match, and makes no
  network call, so an install with no outbound access to push services reports
  Ready and fails every delivery. `docs/self-hosting/web-push.md` is new and
  covers all of this, along with why there is no test-send button and why
  *Clear the VAPID configuration* is not a route back to the environment
  variables.

- **A site can require that an external id came from its host.**
  `visitors.external_id` arrives through an endpoint that authenticates
  nobody, and the product ranks it above the browser id when naming a visitor
  — so an agent reading `customer-4821` could not tell a claim from a fact. A
  site can now be issued a secret, which the host HMAC-SHA256s the identifier
  with **on its own server**, passing the result as the widget's
  `visitorIdentityHash` beside the id; Wayfindr records the id only when that
  verifies. Turn it on under **Site settings → Visitor identity
  verification**, where the secret is shown once and cannot be recovered (ADR
  0025).

  **Existing sites are left off, and that asymmetry is forced.** Turning it on
  for a host that has not deployed the hashing code would stop identifying
  every one of their customers, silently, on upgrade. **A site you create
  after upgrading starts required with no secret**, which means its external
  ids are ignored until you issue one — right for a site with no integration
  yet, and worth knowing before you wonder where the names went. The secret
  must never reach the browser; the widget README says so plainly, because
  computing the hash in page JavaScript is the one wrong way that still
  appears to work.

  The key-loss runbook in the backup and restore guide now clears a site's
  verification mode along with its secret. Clearing only the secret would
  leave the site requiring a signature it can no longer check, refusing every
  identifier silently.

### Changed

- **The nginx sample now keeps proxied WebSockets open for an hour.** Add
  `proxy_read_timeout 3600s;` and `proxy_send_timeout 3600s;` to both the `/app`
  and `/apps` location blocks and reload nginx for the same coverage. The sample
  through 0.7.0 inherited nginx's 60-second upstream-read timeout; existing
  installs that do not update it retain that pre-existing behavior rather than
  becoming worse during this upgrade. Visible Wayfindr tabs now exchange a
  15-second ping/pong, which keeps ordinary quiet sessions inside the old limit;
  the proxy setting additionally covers delayed keepalives and non-Wayfindr
  clients. A browser-frozen tab still reconnects when it wakes. The Docker
  Compose stack proxies through Caddy and needs no change.

- **Email can be switched on by pasting a webhook URL.** 0.7.0 told you that no
  provider's inbound webhook could be pointed at Wayfindr and that you needed a
  re-signing proxy in front that Wayfindr does not ship. That was true when it
  was written and is no longer. Mailgun and Postmark can now be pointed straight
  at `POST /api/mail/inbound`; set `WAYFINDR_INBOUND_MAIL_PROVIDER` to name the
  scheme. **If you built that proxy, you can retire it** — the original
  `X-Wayfindr-Signature` scheme still verifies, so nothing breaks if you keep
  it. If you gave up on email in 0.7.0, this is the release to try again.
  `docs/self-hosting/inbound-mail.md` is new and covers all three.

- **The shipped image now sets PHP's upload limits** (`upload_max_filesize`,
  `post_max_size`, `memory_limit`) to match what Wayfindr itself accepts. They
  were the compiled-in 2M/8M defaults, below the application's own 10 MB limit,
  so a visitor attaching a 4 MB screenshot was refused by PHP before any
  Wayfindr code ran. If you run your own PHP rather than the image, raise them
  yourself — `post_max_size` bounds the whole request, not one file.

- **Numbers and dates follow the reading agent's language**, not the server's
  and not the browser's. English *numbers* change only where they had never
  been formatted at all: routing every displayed figure through one seam gave
  English its thousands separator along the way, so a count that printed as
  `12431` now reads `12,431` — on the support reports dashboard, in the
  conversation and ticket queue summaries, and in the paginator's `Showing 1 to
  25 of 12,431 results` line, that last one because the framework's own
  pagination view had to be replaced before it could be translated at all.
  Counts below 1,000 are unchanged.

  Some English *dates* shift too, cosmetically: report, backup-history and
  backup-restore dates lose the weekday (`Mon, Aug 24, 2026` →
  `Aug 24, 2026`); break-glass stamps move to a 12-hour clock with the year
  (`Aug 24, 15:05` → `Aug 24, 2026 3:05 PM`); and the account audit *list*
  trades its sortable stamp for that same readable one (`2026-08-24 15:05:00` →
  `Aug 24, 2026 3:05 PM`). Its **CSV export** is deliberately the exception,
  keeping `Y-m-d H:i:s` along with English column headers and English action
  labels, because a localized cell is reparsed by whatever spreadsheet opens
  it.

- **Busy queues now have a deliberate display boundary.** Conversation and
  ticket queues render at most 200 ordered rows while keeping uncapped lane and
  filter totals visible. Ticket attention/external-issue filtering moved into
  portable SQL before that cap, and deterministic tie-breakers keep adjacent
  pages and measurements stable instead of hydrating an entire account to sort
  it in PHP.

- **Performance claims now come with reproducible measurements.** Production-
  guarded harnesses and dated baselines cover a 50,000-conversation support
  desk, report tabs and exports, heavy-page cobrowse transport, Reverb
  delivery through 200 concurrent authenticated agents, and attachment
  retention at a large object count. The Reverb envelope this publishes — the
  first one Wayfindr has ever published — is a conservative **100 concurrent
  active agents per process**: an opening planning figure, not a retained one
  and not a hard `max_connections` value, set at two-times headroom under a
  200-agent ceiling that is where the harness stopped rather than where Reverb
  failed. These are bounded baselines, not universal capacity promises for
  every host; `docs/self-hosting/reverb-agent-capacity.md` records the
  topology each figure was measured on.

- **Abandoned cobrowse sessions stop looking active.** Active-session queries
  now share one idle cutoff, the attention calculation hydrates recent candidates
  in bounded keyset chunks, and the scheduled expiry path uses the same boundary.
  Old retained sessions remain part of history without inflating active queue
  badges or loading every candidate into memory.

- **The widget script is served as a public asset, and is now genuinely
  cacheable.** It had been declared in `routes/web.php` since the first commit
  that served it from Laravel, which put it in the `web` middleware group. The
  response therefore carried `Set-Cookie`. A visitor's own browser cache stores
  such a response perfectly well, so the declared `max-age=60` did apply there.
  What it could not survive was the layer an operator actually puts in front of
  an asset every visitor fetches: shared caches and CDNs commonly decline to
  store a response carrying `Set-Cookie`. Removing the cookie makes the lifetime
  dependable at that layer rather than only in each visitor's own browser. It
  now carries `max-age=300` — chosen deliberately, because the URL has no
  version in it, so that number is also how long a visitor can keep running the
  previous release's widget after an upgrade — plus an `ETag`, so a revalidation
  that matches costs a bare `304` instead of roughly 109 KB gzipped. Two size
  budgets now exist where there had been none anywhere in the repository: the
  widget source is budgeted by `make self-host-test`, and the served response —
  which is not the source files concatenated, because the realtime client is
  wrapped before it is joined — is budgeted by the server test suite, which is
  the only place the controller's actual output can be measured.

- **Custom-role management now renders in German and Italian.** The catalogues
  had been complete for some time, but none of the `dashboard.account.roles.*`
  routes was listed in `DashboardLanguage::EXTRACTED_ROUTES`, so the locale
  never resolved to anything but English on that surface and none of that work
  could reach a screen. Four documents describing it as intentionally English
  have been corrected to match — `docs/product/dashboard-language.md`,
  `docs/product/roadmap.md`, the public wiki's `Project-Status.md`, and the
  project `README.md`.

- **The retention panel documents four more classes of data this install deletes
  on a schedule, and stops claiming anything about the rest.** It had said
  automatic deletion covered "cobrowse content only", and that everything else
  stayed until an operator removed it. Four scheduled commands said otherwise.
  Each now has its own row, in all three languages, naming the command and the
  window: visitor records that never produced a conversation (30 days); the record of
  which proactive message reached which visitor (90 days); abandoned and failed
  uploads, with their binaries; and public API write receipts (24 hours), which
  carry the token a write was made with — and through it the account and the
  agent who issued that token — plus the ticket, conversation or message it
  produced.

  On a privacy surface, understating what the software deletes is as wrong as
  understating what it keeps: an operator answering a subject-access request
  from that panel would have said a record was retained when the install had
  already removed it, and could not have detected the mistake.

  **The closing claim is gone rather than corrected.** "Everything not listed
  above stays until an operator removes it" is an unbounded assertion about
  every table in the schema, and keeping it true would mean auditing the schema
  on every migration. So the panel documents the classes it documents, and says
  nothing about the others: short-lived work-queue rows, for instance, are
  deleted by the jobs that consume them and are not retention in any sense a
  subject-access request would reach. What remains is the part an operator can act on: removing
  or exporting the records of one person on request is still manual, for every
  class, and is separate from the scheduled deletions above.

  Two rows carry a caveat worth repeating here. The presence window is a ceiling
  an operator cannot raise, because presence collects people who never asked for
  anything (ADR 0019). And the uploads figure includes the sweep's own hourly
  cadence, because becoming eligible for deletion is not the same as being
  deleted — a row that qualifies a minute after a pass waits for the next one.

- **Three more copilot surfaces render in German and Italian.** The summary
  fragment was listed in `DashboardLanguage::EXTRACTED_ROUTES`; the reply draft,
  knowledge suggestion and ticket suggestion were not. All four render back into
  the conversation page, which *is* extracted, so those three resolved to English
  and injected it into a German document — 51 translated strings that could never
  reach a screen. The render audit could not have caught it: it matches
  parameterised routes by static prefix, so each fragment passed on the
  conversation index's coverage without ever being rendered.

- **A visitor is called the same thing on every surface that names one.** Eight
  surfaces each decided it privately — three controllers with a `visitorContext()`
  apiece, the visitor directory, the conversation queue, the merge candidate list, the
  live board and the account audit log — so one person could be eight different
  names depending on where you were looking. The conversation page printed a raw
  `anon-6871486e` beside a tab showing that person's name; the ticket page put
  the address before the name and ignored the host's identifier entirely; the
  live board called a customer the host knows as `customer-123` "Visitor 41".
  All eight now take name, then address, then the host's identifier, then the
  browser id — and where a page needs the browser id as a support reference, it
  has its own row for it rather than borrowing the name's.

  The host's identifier is the only one of the four that the *site operator*
  wrote rather than the visitor or us, so it is the only one that can arrive
  holding something a support desk should not display. The three detail pages
  ran it through the redaction that catches addresses, card-shaped numbers and
  API tokens. The visitor directory and the audit log printed it whole, so a
  host that files its customers under their email address had that address on
  two screens that the detail page for the same person redacts. That decision
  now travels with the order, inside the one resolver, because eight surfaces
  rebuilding the same four-item list by hand is how five of them came to differ
  on it.

  Three defects fell out of that which the inconsistency had hidden. Anyone who
  reached us by email had **no name at all** on their own profile: the page
  printed the browser id, which inbound mail never sets, so the heading read
  "Acme Docs · " with nothing after it and their address appeared nowhere on
  the page. The support-code reference built its lookup link from that same
  empty value, so it rendered a link to nothing. And a visitor the widget
  identified as the single character `0` was announced as unknown on every one
  of those pages, because the expression they all shared treated it as an
  absence rather than a value — `0` is a perfectly ordinary identifier and the
  widget accepts it.

- **Signing in tells you what happened.** Four places where the product went
  quiet at the moment it most needed to speak: a completed password reset
  flashed a confirmation to a page that rendered no flash region, so you landed
  on the sign-in form with no word that the reset worked and no way to know
  which password to type; an account that requires two-factor authentication
  redirected you to your profile without saying why, though the same redirect
  from a later request had always explained itself; losing the first-run setup
  race discarded a six-field form in silence; and a failed single sign-on threw
  away the account slug you had typed, while the same field kept it when the
  failure came the other way.

- **The two-factor challenge speaks the agent's language.** It could not. The
  controller resolved its own locale and fell back to a key that Laravel's own
  `setLocale()` had already overwritten during the request, so the fallback
  could only ever return English. Every agent who had not chosen a personal
  language — every agent on an install that enabled the setting after it had
  users — met exactly one English screen, between their password and their
  German dashboard, while being asked to prove who they are.

  Three smaller things on the same screen: the expiry message travelled as
  translated prose and rendered inside the English sign-in page, one German
  sentence in a document declaring itself English; German and Italian dropped
  to the informal register in that one string while every other string in the
  block used `Sie` and `Lei`; and neither catalogue named the only field the
  page validates, so an agent pasting a recovery code with its dashes was told
  in their own language that "one time code" was too long.

- **Being rate limited explains itself.** Every throttled route rendered the
  framework's own page: six kilobytes whose entire visible text is "Too Many
  Requests", with no product name, no way back, and no use made of the wait it
  had just calculated. It now says how long in minutes, says the limit counts
  attempts rather than locking the account, and links somewhere that exists for
  whoever is reading — the dashboard for a signed-in agent, sign-in for anyone
  else. It is translated, because half the routes that reach it are inside the
  dashboard where the agent's language is already resolved.

- **The password reset page is no longer a dead end.** It rendered no links at
  all — the only address anywhere in the document was the favicon — while its
  own error on a stale token told the reader to request a new one.

- **The sign-in card reads as one card.** Its second heading matched no rule in
  the stylesheet and rendered at the browser default, a fifth larger than the
  renovated pages allow and close enough to the page title that the card read
  as two stacked pages. The product's only horizontal rule was unstyled too — a
  two-pixel groove in a grey no palette defines, wrong in both themes. The
  single sign-on field also stopped claiming to hold an organisation name, which
  made browsers autofill a company name into a field that only accepts a slug
  and rejects it a moment later.

- **Field errors are announced.** Not one entry surface marked an invalid field
  or tied its message to it, while the dashboard has done both all along; a
  screen reader could reach the error text but nothing connected it to the
  field that caused it.

- **The Laravel scaffold page is gone.** It arrived with the first server
  commit, was reachable from nowhere, and still told anyone who rendered it
  that the core application scaffold was running and the product was pre-alpha.

  The conversation detail page's queue switcher is bounded to that same window
  of 200 rows, rather than rebuilding the whole lane on every queue-to-detail
  click. Its position indicator now counts the rows the queue rendered — a
  busy desk reads "3 of 200" where it used to read the full lane size — and a
  conversation reached by a queue link that now ranks below the window shows
  no switcher at all, rather than neighbours from a list the agent was never
  shown. Conversations opened from a notification, a ticket, a visitor page or
  a support-code lookup never carried a switcher and are unaffected.

- **Creating a ticket from a conversation now takes a title and labels.** The
  form offered a category and a priority, and the ticket's subject was always
  the conversation's — which the widget fills from the visitor's first message
  — so a ticket opened from a chat that began "hi" was filed under "hi", and
  could not be labelled until after it existed. The title field is pre-filled
  with that same subject, so leaving it alone produces exactly the old ticket,
  and the account's existing ticket labels are offered beside it as
  checkboxes, with one audit entry per label attached. Accounts that have
  defined no labels yet see the title field alone; naming a brand-new label is
  still the ticket page's job. None of this needs a copilot provider: both
  fields render for any agent who can create a ticket from a conversation.

- **Site settings is a settings page again, and diagnostics have their own.**
  It carried six read-only panels among the forms — setup attention, support
  readiness, support load, external-issue readiness, install verification and
  access activity — so a reader configuring the widget scrolled past some two
  hundred lines of diagnostics, and a reader diagnosing a problem scrolled
  past the widget form to reach them. They now live at **Site → Status**
  (`/dashboard/sites/{site}/status`), ordered by the question somebody arrives
  with: what needs attention, is support covered, is the ticket path wired,
  did the install land, who changed what. Settings links to it, so anyone who
  knew where readiness lived can still find it, and the three permission gates
  travel with their sections — support load stays behind view-conversations or
  manage-tickets, external-issue readiness behind manage-tickets, access
  activity behind view-audit. The page is translated in all three languages.
  Settings itself no longer computes any of that work on the request. Two
  read-only blocks stayed behind on purpose: the jump list, which is a table
  of contents for its own page and simply lost the entries whose sections
  left, and external-issue *health*, which is part of the routing section
  rather than a panel of its own.

  The install snippet, which is why most visits to that page happen, is now
  the first section rather than the fourth, with the operator-only post-
  install smoke path beside it. Four pieces of copy that pointed at panels
  which had moved, two same-page links that pointed at nothing, and a jump
  list that disagreed with the order of the page it indexes are all corrected,
  in every language. Four pairs of cards that answer one question between them
  — routing and inbound email, widget appearance and widget language, identity
  verification and visitor intake, presence and privacy masking — now sit two
  to a row once the window is wide enough for two full-measure columns, and
  stack below that. A card whose partner is not rendered for you takes the
  whole width rather than sitting at half beside empty space, and the pair
  holding visitor intake's table asks for a wider column, so it stacks earlier
  rather than scrolling that table sideways in German or Italian.

### Fixed

- **The ticket queue was issuing one `audit_events` query per ticket.** On a
  desk of 12,500 tickets that was 12,518 queries and about nine and a half
  seconds of the page, because the external-issue helper read the relation
  directly instead of using the eager load the page had already paid for. It is
  now a bounded 20. This is why the ticket queue was slower than the
  conversation queue while holding a quarter as many rows, and it is a real
  speed-up for any install with a busy ticket desk, independent of the 200-row
  cap described above.

- **Container upgrades no longer reuse compiled pages from the previous
  release.** By default, each container keeps its Blade cache outside shared storage,
  preventing sign-in and dashboard errors after upgrading from 0.7.0. Stored
  uploads, sessions, and other application data stay in place.

- **Restores warn when the backup's decryption keys are missing or cannot be
  verified.** New backups record fingerprints of the source key set, not the
  keys themselves. Keep the original `APP_KEY` and any `APP_PREVIOUS_KEYS`
  separately for disaster recovery; the archive cannot recover missing keys.
  Restore preflight now distinguishes a definite mismatch from an older archive
  without key metadata. The GUI leaves the install in maintenance in either
  case until the operator checks it, because missing keys can make encrypted
  values unreadable, including agents' two-factor secrets. Follow the
  [backup and restore guide](docs/self-hosting/backup-restore.md) before retrying.
  Failure guidance also warns when the database committed but attachment
  recovery failed; those later failures do not roll back the whole restore.

- **Offline AI evaluation preserves Unicode equivalence and identifies its
  scorer.** Required and forbidden phrase checks now share NFC normalization
  with fixture grounding. The suite identity also binds local scoring code,
  so older identified captures cannot silently be rescored as comparable after
  a rule change. The unchanged squared-error gate is named confidence
  conformance error rather than claiming forecast calibration. Historical
  provider results remain tied to their original checkout; only the bundled
  curated baseline was rebound, without changing its response payloads.

- **AI evaluation now fails closed on contradictory confidence.** A provider
  response that chooses refusal while reporting confidence at or above the
  answer threshold can no longer leave the overall evaluation green merely
  because its aggregate confidence conformance error remains within tolerance. The refusal stays
  visitor-safe, but the response-contract contradiction is now a hard failure.

- **Generated widget snippets now initialize automatically.** The bundle deferred its
  automatic setup and only then read `document.currentScript`, which is no
  longer the executing script by that point. The script loaded successfully,
  defined `window.Wayfindr`, made no API request, rendered nothing, and reported
  no error. It now captures the embedding script synchronously and carries that
  exact element into deferred initialization.

- **The installer refuses a documentation placeholder as a hostname, rather
  than reporting success over a stack nobody can reach.** Passing
  `--app-url https://support.example.com` — the example the README, the install
  guide and the public Quick Start all print — exited `0`, said *Wayfindr is
  running*, and brought the whole stack up. It was answering, but only on the
  loopback health probe the installer itself checks: on the hostname operators
  had just been told to visit, nothing. `example.com` is reserved for
  documentation by RFC 2606, no public authority will certify it, and Caddy's
  ACME retry loop went on trying in the background for weeks.

  The one-liner now stops before it creates a directory, resolves a release or
  fetches a file, names the substitution, and offers
  `--app-url https://localhost` for trying Wayfindr on the machine in front of
  you. Any name under `example.com`, `example.org`, `example.net`, `.example`
  or `.invalid` is refused the same way, in any spelling — uppercase, a
  trailing dot, a port, a path. `myexample.com` and `example.company.io` are
  not, and `localhost`, `.local` and `.test` are untouched: those still get a
  locally-issued certificate, because they are somewhere an operator meant to
  run.

  The refusal does not depend on a certificate being requested. An `http://`
  URL and an install behind the operator's own proxy contact no authority at
  all and are refused just the same, because a reserved name is not a hostname
  anyone can reach whatever the scheme.

  **⚠ Operator action: none when upgrading.** An install already running on
  such a hostname upgrades exactly as before — the refusal exists to stop a new
  broken install, not to strand one somebody depends on. A *fresh* install now
  exits non-zero with no override, so provisioning automation still passing a
  reserved hostname needs changing before its next run.

  The guides still print `support.example.com`, and now tell you to replace it.
  Substituting a placeholder the installer accepts would only move the failure
  later, into a certificate request for a domain the operator does not own —
  the same unreachable stack, with nothing left able to catch it. The Quick
  Start's table row that called `support.example.com` a real, internet-reachable
  hostname is corrected; it never was one.

- **The installer distinguishes release-discovery failure from an absent
  release.** HTTP errors, rate limits, transport failures, malformed responses,
  and an authoritatively empty release list now produce different diagnostics.
  A fresh install whose GitHub API lookup is unavailable is directed to retry
  with an explicit `--ref <tag>`, and the public Quick Start now documents that
  escape hatch.

- **Host-source upgrades now carry the same release declaration as the official
  image.** The generic deploy flow generates and validates the target manifest,
  binds it to a truthful clean-checkout identity, caches that identity, and only
  then migrates. Forge delegates to the same writer. A dirty same-commit checkout
  is treated as a changed build instead of inheriting clean state over newly
  authored actions.

- **Release publication now fails closed at every hand-off.** A tag must point
  at frozen notes and matching committed history and have a successful full CI
  run for its exact main-branch commit. The publisher stages verified draft
  assets, verifies the exact multi-architecture image directly from GHCR, then
  publishes and re-verifies the release before moving floating image aliases.
  Publication is serialized, old tags rerun through the guarded workflow cannot
  roll aliases backward, and every external action in the write-capable
  workflow is pinned by commit. Pre-guard workflow runs remain a release blocker
  until their 30-day rerun window expires or the repository owner explicitly
  approves their removal after evidence is preserved. Publication also requires
  an active immutable `v*` tag ruleset. The September 9 audit found none; one was
  created on September 14 covering `refs/tags/v*` with creation, update and
  deletion restricted and bypass limited to the repository owner, so this
  requirement is now met. Changing repository settings remains a separately
  authorized operation. The
  guarded publisher is intentionally stable-only until a prerelease-to-stable
  operator-action contract is designed; historical dash-tag alpha support is
  not silently inherited by this stricter pipeline.

- **The unattended-alert digest was mailing a raw UTC timestamp** —
  `2026-08-24T15:05:00.000000Z`, mid-sentence — instead of a readable time on
  the recipient's own clock.

- **Blade directives were reaching the browser as text** on two pages -- a
  site's settings and the account's API token list -- where a directive written
  flush against a word character was never compiled.

- **The agent conversation socket** now reconnects with the same discipline the
  visitor board already had, rather than going quiet after a drop.

- **Widget rejection messages reach the visitor in their own language.** The
  widget was being handed an English sentence to display; it is now handed the
  key and says it itself, with the server sentence kept as the fallback for the
  cases a key cannot reach.

- **The cobrowse pressure indicator** no longer derives its state by comparing
  the rendered sentence against English literals — a comparison that would have
  pinned the indicator on permanently for German and Italian agents the moment
  that surface was translated.

- **The widget script no longer starts a session or sets a cookie.** Because it
  sat in the `web` middleware group, every request that actually reached it --
  each first load, and each one after the previous response's short cache
  lifetime expired -- wrote a row to the `sessions` table on installs using the
  default database session driver, and returned `wayfindr-session` and
  `XSRF-TOKEN` to a visitor who had not interacted with anything. That is a
  consent surface in a product whose visitor presence collection is deliberately
  opt-in with an explicit decline path (ADR 0019), and it applied to visitors
  who never opened the widget at all. Nothing for an operator to do; the URL is
  unchanged and existing visitor cookies simply stop being renewed.

- **Four interface defects, each of which the test suite could not see.** The
  visitors list rendered a colourless site dot, because it passed the site's
  colour as an attribute that matches no rule anywhere while the conversation
  and ticket queues supply the hue inline; it also announced as an empty element
  for want of `aria-hidden`. The custom-roles list offered an enabled delete
  button for a role a single sign-on claim mapping still names, which the server
  always refused — the list never counted mappings, so the view could not see
  that condition. Two tables lost their horizontal-overflow container by using
  class names that have no styles anywhere, and one of them, the live visitor
  board, would scroll the whole page sideways on a single long page URL.

- **A form's validation errors no longer render inside a collapsed disclosure.**
  The site-details form sits inside a `<details>` that is closed by default, so
  a rejected domain or colour told the agent nothing at all: the page reloaded,
  the change had not saved, and the explanation was hidden. The disclosure now
  opens itself when that form has errors.

- **An alert is no longer recorded as accepted before it started.** The digest
  and unattended-conversation jobs captured the delivery timestamp before
  sending and reused it as the acceptance time, so a listener stamping the start
  mid-send could produce a record accepted earlier than it began.

- **The visitor support readiness panel stops judging an account owner on checks
  they do not own.** Three of its seven checks are instance operations — realtime
  delivery, the queue driver, the scheduler — and they always counted toward the
  headline verdict while linking nowhere for anyone who is not the platform
  operator. The install's first user never sees it, because the bootstrap makes
  them both roles — but promoting a second agent to owner leaves their platform
  role unset, so a self-hosted install produces this reader as soon as it has
  two owners, and an agency running Wayfindr for a client produces it on day
  one. That reader gets three unactionable items on the first screen and a
  verdict they cannot move. The headline now describes the account, the instance checks
  keep their place under their own heading with their own status beside the
  verdict rather than inside it, and every one of them names who can act.

  The scheduler check also stops returning "confirm this" unconditionally. The
  operator console has recorded that attestation since it shipped and this panel
  ignored it, so the old verdict could never read "Ready for visitors" no matter
  what anyone did.

- **The site settings page stops showing an account admin the operator's install
  checklist.** Managing sites was enough to be shown the post-install smoke path:
  six steps whose statuses track whatever the install has not finished, half of
  them carrying copyable shell commands — `php artisan queue:work`, a mail test,
  and a cron line with a literal `/path/to/apps/server` in it. It is written for
  somebody with a shell on the server, and an account admin does not necessarily
  have one. The readiness panel above already tells them whether the
  install is healthy and whose job it is to fix.

- **Every path that sets a password now asks for the same twelve characters.**
  Account recovery used to accept eight while the install that created the
  account required twelve — and the reason is worth stating, because the code
  looked correct: the reset controller asked for the shared default and nothing
  had ever registered one, so it silently inherited the framework's own minimum
  of eight. The install and the profile change each hard-coded a different
  number beside it. The one call site written properly was the weakest of the
  three.

  There is now one registered rule and five call sites read it, including
  `wayfindr:bootstrap` and `wayfindr:agent`, which took `--password` and hashed
  it with no validation at all. That was the most privileged credential an
  install has: bootstrap creates the first owner and platform operator.

  **⚠ Operator action: none, but expect the question.** No existing password
  becomes invalid — these rules run when a password is set, never when one is
  checked. An agent choosing a new password will be asked for twelve where the
  form previously took eight, and both password screens now state the rule
  before rejecting anyone, which they did not before.

- **The widget answers a visitor in the visitor's own language.** The widget
  works out its language from the host page, then the visitor's browser, then
  the site's configured default, falling back to English — and the first two
  only exist on its side of the wire. It now reports what it resolved, and the
  server writes back in it. Three endpoints take it, each setting the
  request's language before it validates anything: starting a conversation
  (`POST /api/conversations`), posting a message, and uploading an attachment.
  Until now every server-written answer a visitor read came out in the
  install's own language — the operator's choice about their dashboard, which
  has nothing to do with who is visiting — so a German install wrote German at
  English visitors and an English one wrote English at everyone.

  The half that matters most has no key path at all: a site's intake rules run
  on the first conversation, and those framework validation failures are the
  first words Wayfindr ever writes to a visitor. Attachment rejections
  additionally stopped needing the server's sentence — they travel as a key
  the widget says from its own catalogue, with the server's sentence kept as
  the fallback for an older widget and for a key the widget does not carry.

  **The shipped widget carries English and German catalogues only**, and a
  site's widget-language setting offers exactly those two. Italian is a
  dashboard language in this release, not a widget one. Nothing for an
  operator to do.

- **The one-liner installer now produces a stack whose in-GUI restore is
  actually offered.** `scripts/self-host/generate-env.sh` never wrote
  `WAYFINDR_RESTORE_FILE_MAINTENANCE_SHARED=true`, which `docker/self-
  hosting/.env.example` has carried all along. Laravel's maintenance driver
  defaults to `file`, and Wayfindr cannot detect from inside the app whether
  the web process and the worker share a storage volume — so it accepts the
  file marker only on that explicit assertion. Without the line, **Operator
  console → Backups → Restore** refused to run and pointed back at `php
  artisan wayfindr:restore`. The two supported install paths were therefore
  shipping two different products, and nothing compared them; the generator
  and the committed example are now checked to declare the same keys, in both
  directions, so they cannot drift apart again.

  **⚠ Operator action, only if your install came from the one-liner and you
  want the in-GUI restore.** A new install gets the line automatically, and
  upgrading changes nothing for anyone — an existing install keeps the `.env`
  it was created with. To repair one, add
  `WAYFINDR_RESTORE_FILE_MAINTENANCE_SHARED=true` to your `.env`, and only
  where every app service mounts the same storage volume. The CLI restore was
  available throughout and is unaffected.

- **The operator console says what it just did.** Confirming a readiness item
  from the console dashboard saved the confirmation, redirected, and came back
  with nothing on the page to say so — the work done and no word of it, on the
  one screen whose whole job is telling an operator where the install stands.
  Ten of the console's fifteen pages already rendered a flashed result; five
  did not, and the dashboard was the only one of those five that anything
  redirected to carrying a message. Every operator page now gets that region
  from the operator layout, so a page cannot be added without one. A
  confirmation is announced with `role="status"` and a failure with
  `role="alert"`, which is the distinction those roles exist for: a
  confirmation can wait for a pause in what a screen reader is saying, and a
  failure cannot. The guided setup checklist, Web Push, language and region,
  and backup restore dropped their own hand-rolled copies in favour of the
  layout's.

- **A site gets one widget, however many ways `init` is reached.** There are
  two supported entry points — the script tag auto-initialises from its `data-
  wayfindr-*` attributes, and a host page can call `Wayfindr.init()` — and
  nothing stopped both running. A page doing both got two launchers, and with
  them two `GET /api/widget/appearance` requests, two bootstraps and two
  polling loops per page view, plus two clients racing on one set of per-site
  storage keys. A second `init()` for the same site now returns the widget
  already running instead of building another, and logs a console warning that
  the call was ignored, naming the remedy: the script tag auto-initialises
  whenever it carries `data-wayfindr-site-key`, so drop those attributes if
  you want to configure from `init()`. The registry is keyed by site, so a
  page legitimately carrying two different sites' widgets still works, and an
  entry whose root has left the document without `destroy()` is discarded, so
  the next `init()` builds a fresh widget rather than handing back chrome that
  is gone. Nothing to do on upgrade; an affected page transfers less for every
  visitor once browsers pick up the new `widget.js`.

- **A collision on a visitor's identifier no longer fails the widget.** Both
  keys that make a visitor unique within a site — the identifier the host
  supplies and the browser id the widget generates — were guarded by a read
  followed by a write with nothing holding the gap, so two browsers presenting
  the same unheld value at the same moment could both pass the check, and the
  loser's write hit the unique constraint behind it. That surfaced as a 500 on
  whichever endpoint the loser was calling: on the conversation endpoint, a
  visitor's first message failing to send for a reason that had nothing to do
  with them; on bootstrap, the panel failing to open at all. Both endpoints
  now retry the write once. Retried rather than locked: there is no row to
  lock for an identifier nobody holds yet, and locking the site would put
  every conversation on the install behind a single queue. The retry is what
  makes it correct — by the second pass the winner has committed, so the loser
  sees them, declines the identifier and carries on without it, which is the
  same outcome as arriving second by a wider margin.

- **Storage probes now clean up the directory they create, not just the file
  inside it.** The attachment-storage readiness check, the **Run storage
  test** button on the operator storage settings page, and the **Run offsite
  test** button on the backups settings page each write a probe file inside a
  uniquely named directory, so the listing half of the check is one scoped
  call rather than a full-bucket list. All three deleted only the file. On a
  local disk, which is the default for self-hosting, that left an empty
  directory behind for good on every run — inside the very storage the probe
  had just certified as healthy. The readiness check runs on ordinary operator
  page loads, and one development install had accumulated 265,493 of these
  against 11 real entries. The two test buttons did have cleanup, but it was
  gated on a flag that the success path cleared, so the common path was
  exactly the one that leaked. All three now delete the probe file by name
  first — which needs no listing permission, so it still works on the very
  misconfiguration these probes exist to report — and then remove the
  directory. Cleanup is best-effort and silent: it must never replace the
  finding the probe exists to report. Directories left behind by earlier
  releases are not removed for you; they are empty and safe to delete, and are
  named `.wayfindr-readiness-probe-*` on the attachments disk, `.wayfindr-
  storage-test-*` on the configured storage disk, and `.wayfindr-backup-
  test-*` under your offsite backup prefix.

### Security

- **A visitor session can now be re-minted, the widget rotates it, and a
  configured lifetime is enforced.** Until now widget bootstrap was the only way
  to obtain a visitor token, and bootstrap is deliberately low-proof: it has to
  answer a first page load. A credential obtainable only that way could not be
  given a life, because shortening it would have stranded every session that
  outlived it.

  `POST /api/widget/session` closes that. It exchanges a currently valid token for
  a fresh one, verifying the presented token exactly as every conversation
  endpoint does, so it cannot be reached with bootstrap's weaker proof. Its
  per-session budget is charged after that verification rather than by route
  middleware, because middleware runs before any token is checked.

  `WAYFINDR_VISITOR_SESSION_TTL_MINUTES` still defaults to `0`, which means no
  expiry and no change for any existing install. Setting it advertises a lifetime
  so widgets rotate ahead of it, and refuses a token past it. Each token records
  the lifetime in force when it was issued and is judged by that, so changing the
  value never reaches a token already in a visitor's browser. Two optional
  throttles come with it: `WAYFINDR_WIDGET_SESSION_REFRESH_PER_MINUTE` (30, per
  session) and `WAYFINDR_WIDGET_SESSION_REFRESH_PER_IP_PER_MINUTE` (600).

  **⚠ Operator action, only if you set a non-zero lifetime while running
  unreleased code between `v0.7.0` and this release.** Tokens issued before this change record no lifetime and
  are refused once one is configured, so such an install refuses every token it
  has out the moment it deploys. Set the value back to `0`, deploy, wait a few
  minutes for visitors' browsers to pick up the new `widget.js`, then set it
  again. Anyone upgrading from 0.7.0 or earlier has this at `0` and nothing to do.

  The same order applies whenever you first set a lifetime: deploy, wait out the
  five-minute asset cache, then set the value. See
  [widget API abuse controls](docs/product/widget-api-abuse-controls.md) for
  why, and for the `Wayfindr.createClient()` integration that must handle its own
  rotation first.

- **Answering a cobrowse consent prompt is recorded.** Granting, declining or
  revoking screen sharing now writes to the account audit log as
  `cobrowse.consent_granted`, `cobrowse.consent_revoked` or
  `cobrowse.consent_declined`, labelled in all three dashboard languages and
  included in the audit CSV export. Until now the grant branch wrote nothing at
  all: an operator reviewing the log could see a session start without finding
  any record that the prompt had been answered, or when.

  A grant is audited inside the same transaction that writes it, so screen
  sharing cannot begin on a record that failed to persist. A decline or a
  revocation is audited after the commit instead, and a failure there is
  reported rather than raised: rolling one of those back would leave the
  session shared while telling the visitor it had stopped, which is the
  opposite of failing closed. Recording a refusal is therefore best-effort,
  deliberately -- the stop itself never depends on it. The entry keys on the
  status changing, so a repeat or racing answer is not logged as a fresh
  consent; the widget's five-second loop polls status with a GET and never
  posts an answer of its own.

  **And an answer now names the request it answers.** The server used to pick
  the target itself — the newest cobrowse row with no `ended_at` — so a grant
  captured for one request applied to whichever one happened to be open when
  it was replayed, including a later one the visitor never saw. Screen sharing
  would begin with no prompt answered, and `consented_at` was stamped fresh,
  so the audit row said the visitor had consented. The status response now
  publishes an opaque `consent_ticket` for a pending request — only while a
  prompt is actually on screen — and a grant must carry it back.

  It is a correlator, not a credential: it is derived from the request's id
  with an unkeyed hash, so anyone who can read the status response can compute
  it, and anyone holding the visitor's token could already reach both
  endpoints. Keying it would tie live prompts to `APP_KEY`, so rotating the
  key would refuse every prompt a visitor was mid-answer on.

  The gate is one-directional and only as wide as the risk. A stop, a decline
  and a repeat grant on an already-granted session need nothing, ever — the
  worst outcome this endpoint has is a share that will not stop, and two tabs
  answering one prompt is ordinary. An unnamed grant is refused only on a
  conversation that has had another cobrowse request, which is exactly where a
  captured answer becomes dangerous; elsewhere it is allowed and the audit row
  records `named_its_request: false`, which is the evidence for deciding when
  that allowance can be withdrawn.

  The widget carries the handle from the prompt to the answer and, when the
  server refuses one, re-asks once so the visitor sees the current request
  instead of clicking a button that cannot work. A widget already loaded in a
  long-lived tab from before this shipped sends no handle — nothing bounds how
  long that tab keeps its old script, since an evaluated `widget.js` is never
  re-fetched — so it keeps working on a conversation's first cobrowse request
  and gets a visible, retryable error on a later one until the page reloads. A
  `Wayfindr.createClient()` integration is in the same position: pass the
  `consent_ticket` from the status response as the third argument to
  `setCobrowseConsent()`. Nothing to run on upgrade.

- **Query strings are no longer stored with the page addresses Wayfindr keeps**,
  and the ones already stored have been rewritten. A visitor carrying a password
  reset token or a session id in a URL had it kept whole and shown to an agent
  on the visitor profile, the conversation, the ticket snapshot, and — longest
  of all — the cobrowse session, which keeps addresses by design after pruning
  strips everything else.

  **The rewrite is intentionally irreversible**, which is the point: the query
  strings are gone.

  It runs automatically, and it needs two passes rather than one. On a
  zero-downtime deploy the migration runs while the *previous* release is still
  serving, so rows written after the sweep passed them keep their query strings
  and the migration reports success anyway. The Forge deploy script runs
  `wayfindr:sanitise-page-urls` after activation to catch exactly those, and the
  scheduler runs it daily besides — which is what covers Docker and Compose
  installs, since they never run that script. A working one-minute scheduler is
  already part of Wayfindr's runtime contract. On a host where that pre-existing
  requirement is missing, the migration still removes the query strings it can
  see; after repairing the scheduler, run `wayfindr:sanitise-page-urls` once to
  close the narrow old-request race immediately. The command is idempotent and
  reports nothing on every run after the first.

  `audit_events` is deliberately **not** rewritten. An audit trail you rewrite
  is not an audit trail; the protection there is that the account audit screen
  and its export carry only time, action, actor, subject and site, and never raw
  event metadata.

- **Inbound mail deliveries are bound to the message they carry.** Mailgun signs
  a timestamp and a token and not the body, so a captured signature would
  otherwise authenticate any payload for as long as it stayed fresh. A token is
  now good for one message however many times the provider redelivers it, and a
  delivery that differs in sender, recipients, subject, body, threading headers
  or attachments is refused.

- **Signing in is rate limited, and only failures count.** It was the one
  unauthenticated credential endpoint with no limit at all, so an attacker could
  grind a known agent's address at whatever rate the host allowed. Ten failures
  against the same address from the same source now buy a fifteen-minute wait,
  and a correct password clears the count — but only while the count is still
  under ten. The refusal happens before `Auth::attempt()`, so once the limit is
  reached the right password is rejected without being checked and cannot clear
  anything; the wait has to expire.

  Counting *failures* rather than requests is the part that matters for a
  support desk. The `throttle` middleware counts every request, so ten agents
  arriving at shift start behind one office NAT would spend a shared budget
  between them and the eleventh would be refused while typing the right
  password — a lockout wearing a rate limit's clothes. There is deliberately no
  per-source-only bucket for the same reason, and the key is hashed because
  `cache.key` is a 255-character column and a valid-but-long address composed
  raw into a key would fail the insert and return a 500 instead of a login.

- **The widget sends its visitor token in a header, and preflights are now
  cached.** Its two polls — the message poll and the cobrowse status poll —
  carried the token in the query string, so a working credential was written
  to the web server's access log, kept in browser history and sent on in a
  `Referer`. Both now send `Authorization: Bearer`. No server change was
  needed for this: the server already read a bearer token ahead of every other
  source. A widget cached from before the upgrade keeps working because a
  query-supplied token is *still accepted* — the widgets already embedded in
  customers' pages depend on it, and refusing that transport is a later step.
  `anonymous_id` deliberately stays in the query for now, so the server can
  learn to do without it a release before the widget stops sending it.

  A GET carrying only `Accept` is CORS-simple; adding `Authorization` makes it
  preflighted, so `config/cors.php` is now published with `max_age => 600`.
  That is a net reduction, not a cost: every widget `POST` was already
  preflighted for its `application/json` body, and with the framework's
  default of `0` none of those preflights were cached — during an active
  cobrowse the mutation flush fires as often as every 50ms, so a busy page
  could be paying up to ~1,200 needless round trips a minute today. Nothing to
  do on upgrade; the file ships with the release. If you have customised it,
  three values are held in place by tests and should stay as they are:
  `allowed_headers` at `'*'` (the CORS layer answers a preflight by *echoing*
  the header names the browser asked for, and the Fetch spec's `*` does not
  cover `Authorization`, so an explicit list that forgot it would break every
  widget read with nothing an operator could see), `supports_credentials` at
  `false` (with `allowed_origins` at `'*'`, turning it on makes the layer
  reflect the caller's origin instead of returning `'*'`), and `paths` at
  `['api/*']`, which is the widget API and nothing beyond it.

- **A visitor's browser id is minted from a strong random source, or not at
  all.** That id is the credential that resumes a visitor's conversation:
  bootstrap mints a working visitor session from the site's public key — which
  is public by design — and the anonymous id, so an id anyone can guess is a
  session anyone can mint. The widget used to fall back to `Math.random()`
  plus `Date.now()` in base36 whenever `crypto.randomUUID()` was missing. It
  now draws sixteen bytes from `crypto.getRandomValues()`, refuses an array
  handed back untouched, and throws `Wayfindr requires a secure random
  source.` rather than falling back to anything.

  `randomUUID()` is deliberately not consulted even where it exists. It is the
  secure-context-gated member of the two and `getRandomValues()` is not gated
  at all, so every environment offering `randomUUID()` offers
  `getRandomValues()` too and preferring it can only lose. What it loses is
  concrete: a page that polyfills `randomUUID()` over `Math.random()`, as
  plenty do for older browsers, would have that polyfill preferred over the
  native generator sitting beside it, producing an id of exactly the right
  shape and length carrying a fraction of the entropy it appears to.

  **Ids already in visitors' browsers are kept.** The widget only mints one
  when its `localStorage` entry is empty, so this governs ids issued from here
  on. Nothing rotates and there is nothing for an operator to do.

  **The hosted site tester's identity changes with it.** It was the literal
  string `tester-site-<site id>-agent-<agent id>` — two sequential database
  ids, so `tester-site-3-agent-7` was enough for anyone to hold a session as
  that tester, and being filtered off the live board hid that rather than
  stopping it. It is now `tester-site-` followed by thirty-two hex characters
  of an HMAC-SHA256 over the same two ids, keyed with the install's `APP_KEY`,
  so it cannot be computed from outside the install. The `tester-site-` prefix
  is unchanged, so tester traffic stays filtered off the live visitor board
  and the visitor queues exactly as before; an agent's earlier tester
  conversation is not carried across, and the tester opens once as a new
  visitor.

  If you pass your own `anonymousId` to `Wayfindr.init()` or
  `Wayfindr.createClient()`, it is used exactly as given and never checked,
  and the widget does not store it. See [the widget README](packages/widget-
  js/README.md) for what supplying one obliges you to.

- **An attachment now downloads from a signed link instead of the visitor's
  session credentials.** An attachment URL is the one widget request that
  cannot carry a credential in a header — the file link opens in a new tab and
  the image preview is fetched by `<img src>`, neither of which the widget
  controls — so until now it carried the visitor's `visitor_token` and
  `anonymous_id` in its query string, and the widget wrote that URL into the
  customer's own page as an `href` and an `<img src>`, where any third-party
  script running on that page could read it.

  The server now mints a short-lived signature scoped to one attachment, on
  its own endpoint, and the widget renders only that. New optional
  `WAYFINDR_ATTACHMENT_LINK_TTL_MINUTES`, defaulting to 60 minutes. It is
  deliberately its own key rather than the visitor session lifetime, which
  still defaults to no expiry. The mint time is quantised to a window of half
  the lifetime, so every link minted inside a window is byte-identical — the
  widget's transcript does not re-render on every poll — and the configured
  value is a ceiling rather than a floor: a link lives at most the lifetime
  and at least the lifetime minus one window.

  There is deliberately **no fallback** to a credential-bearing URL. An
  attachment that arrives without a signed link — the realtime
  `message.created` payload cannot carry one, because that broadcast is shared
  with agents — renders briefly with no target and the next poll fills it in.
  Be clear about what a signed link does and does not buy: for a new-tab
  navigation or an `<img>` fetch the server cannot identify the caller at all,
  so this is a bearer capability for one file for a bounded time, not proof of
  who is clicking. It is bound to the conversation's visitor, so an identity
  merge that moves the conversation retires every link already handed out.

  No operator action. The older credential-bearing endpoint still answers, so
  a widget cached from before the upgrade keeps working; `widget.js` is served
  with `max-age=300`, so visitors pick up the new one within about five
  minutes of deploying and the credentials stop being written into host pages
  then.

- **A conversation now belongs to the session that opened it.** Until now a
  widget request was authorised by matching the conversation's visitor, and a
  token naming that visitor could be minted at bootstrap from the visitor's
  browser id and the site's public key — the first a value Wayfindr shows
  agents on the conversation page and in the merge candidate list, the second
  public by design. A value the product displays cannot also be the thing that
  authorises access to it. Conversations now record the session that opened
  them, and every widget endpoint that acts on a conversation requires the
  presented token to name that session. A conversation no widget session
  opened — email intake, the public API — records that explicitly, and no
  widget session reaches it.

  **⚠ Operator action: none on a healthy install.** No visitor loses a
  conversation they were holding in the widget. Existing rows are marked as
  predating the control and stay reachable by a session that began at or
  before them, so a visitor mid-conversation when you upgrade keeps it. A
  token minted before this change names no session; opening a *new*
  conversation with one is refused, and the widget recovers by bootstrapping
  once and retrying, so the visitor sees nothing.

  Closing the deploy window is what needs saying. On a zero-downtime deploy
  the migration's backfill runs while the *previous* release is still serving,
  and that release does not know the column exists — so a conversation it
  opens after the backfill has passed carries no owning session, which grants
  access to nobody. Both deploy scripts therefore run `wayfindr:claim-legacy-
  conversation-sessions` after activation and queue a second pass two minutes
  later, because activation stops *new* requests reaching the old release but
  cannot cancel one already executing. The scheduler runs the same command
  daily, which is what covers Docker and Compose installs, exactly as the
  page-address cleanup above does. On a host where the scheduler is not
  running, a visitor can be told a conversation they just started does not
  exist: repair the scheduler, then run the command once. It is idempotent and
  reports nothing on every run after the first.

- **Deactivating an agent now withdraws what they left behind.** It tore down
  their sessions and stopped there — so an API token they had created kept
  authenticating until somebody revoked it by hand, and an outbound webhook
  endpoint they had added kept POSTing to a destination they chose, with no
  expiry to close it. Both are now revoked inside the same transaction that
  deactivates, deliveries still queued against a disabled endpoint are
  cancelled, and reactivating the agent does not restore either: the
  credential may have been copied while its holder was away. A token with no
  creator is left alone — that is nobody's departure, and sweeping it in would
  disable an account's integrations because an unrelated agent left.

  The audit log names these apart from a deliberate revoke, in all three
  languages and in the CSV export, and records neither the token hash nor the
  webhook secret nor the destination. Agents deactivated before this release
  left theirs live, so on this upgrade `wayfindr:withdraw-deactivated-agent-
  credentials` clears that backlog — expect any token or webhook endpoint
  created by an already-deactivated agent to stop working. Both deploy scripts
  run it once the new code is the only code serving, and the scheduler runs it
  daily for installs that use neither script. Once the backlog is clear it
  finds nothing, so a later run that withdraws something is a signal.

- **A backup prefix is now validated as the filesystem resolves it.** The `..`
  guard read the raw string; Flysystem does not — it rewrites `\` to `/` and
  collapses `.` and `..` segments before using a path. So `backups\..`, `.`,
  `./` and `./.` all passed validation and resolved to the destination
  **root**. Archives were written there instead of the configured namespace,
  silently losing the isolation the setting exists to provide, and age-based
  pruning then deleted any root-level object matching the archive name pattern
  and older than the cutoff — including a neighbouring install's, if that
  neighbour also wrote to the root. (A neighbour nested under its own prefix
  was never reachable: the remote listing is not recursive.)

  **⚠ Operator action, only if a backup prefix is set** — either
  `WAYFINDR_BACKUP_PREFIX` or the prefix saved on the operator backups
  settings page, which overrides it. Check the value before upgrading. One
  containing a backslash is now refused with a message telling you to use `/`,
  and one resolving to the destination root is refused as not naming a
  location under it. A refused prefix fails every backup run, and the in-GUI
  restore page at `/operator/settings/backups/restore` errors with it too,
  because it lists local archives through the same prefix; the backups
  settings page itself still loads, so you can correct the value there. A
  backslash is refused rather than rewritten on purpose: a POSIX filesystem
  treats `tenant\backups` as one literal directory, so normalising it would
  point local discovery and retention somewhere else and orphan every archive
  already written under the literal name. Move the directory deliberately and
  set the prefix to the new path.

## [0.7.0] - 2026-08-25

**No operator action required.** Pull, restart, and migrations run themselves.

**One note if your desk is busy.** This release adds ten migrations. All are
additive and none needs a decision from you, but five of them build indexes —
on `visitors`, `conversations`, `conversation_messages`, `tickets` and
`audit_events`. PostgreSQL blocks writes to a table while a non-concurrent index
builds, so on an install with a large message or audit history the migration
step may pause the desk for longer than you are used to. On a small install it
is instant. We have not measured where the line is; take the upgrade at a quiet
hour if that matters to you.

0.6.0 changed how Wayfindr looks. **0.7.0 changes what it can do.** It is the
largest functional release since the product went public: a support desk that
could only be reached through a chat widget can now be reached by email, answers
questions before they are asked, tells visitors when nobody is home, and — for
the first time — can tell you whether any of it is working.

Seven of the nine gaps that separated Wayfindr from an established support
product are closed in this release. The two that remain are live visitor
monitoring, which needs a privacy decision before it is built, and the second
half of interface language support.

### Added

- **Reporting.** Wayfindr had no measurement surface at all. It now has one, at
  **Reports**, admin and owner only: conversation and ticket volume, first
  response and resolution times as median and 90th percentile, how often
  resolutions did not hold, who is carrying the queue, and what visitors said
  when asked whether it helped.

  **Some of these numbers are older than the others, and the page says so.**
  Conversations opened, first-response times and agent replies are recoverable
  from data Wayfindr has always kept.

  **Conversation** closes, resolution times and reopens are not: they are read
  from a lifecycle log that starts being written in this release, because before
  it the previous answer was destroyed on every reopen and cannot be backfilled.
  **Ticket** closes and reopens have been audited for far longer, so an upgraded
  desk can describe months of ticket work while its conversation figures are
  still accumulating. The page states each boundary separately, and a flat line
  before one of them is an absence of records rather than an absence of work.

- **Satisfaction ratings.** Every other figure reports how *fast* the desk moved.
  A desk can improve volume, first-response and resolution time all at once while
  getting worse at helping people. Visitors can now be asked whether it helped,
  and the percentage is never reported over people who said nothing.

- **A help centre.** Articles written in the dashboard, published deliberately,
  and searchable from inside the widget — so a visitor can find the answer before
  they open a conversation.

- **Email as a conversation channel — with a caveat worth reading first.** Every
  ticket used to have to begin as a widget chat, and a customer replying to a
  Wayfindr notification was replying into nothing. Mail can now open and continue
  conversations.

  **You cannot point a mail provider straight at it yet.** Wayfindr accepts one
  signature scheme, its own, and no provider emits it — so using this today means
  running a small intermediary that verifies your provider and re-signs, and
  Wayfindr does not ship one. The mechanism is real and tested; the last mile to
  your provider is not built. It is tracked as
  [#799](https://github.com/adamgreenwell/wayfindr/issues/799) and is a 1.0.0
  blocker rather than a nice-to-have.

  If you have that intermediary, or you are posting to Wayfindr from your own
  code, here is the contract. **Three things, and missing the third fails
  silently:**

  1. Set `WAYFINDR_INBOUND_MAIL_SECRET`. Until you do, the endpoint answers `404`
     to everything — an open endpoint that writes conversations is worse than one
     an operator has to enable.
  2. Point your provider's inbound webhook at `POST /api/mail/inbound`, and have
     it send an `X-Wayfindr-Signature` header of exactly
     `sha256=<hex HMAC-SHA256 of the raw body, keyed with that secret>`. **The
     `sha256=` prefix is part of the value**, not a description of it — a bare
     hex digest is rejected. A bad or unprefixed signature answers `401`.

     The payload is read flexibly rather than in one fixed shape: sender from
     `from` / `From` / `sender`, recipient from `to` / `To` / `recipient` /
     `OriginalRecipient` (and the `Cc` equivalents), subject from `subject` /
     `Subject`, body from `body` / `TextBody` / `body-plain` / `stripped-text`,
     threading from `in_reply_to` / `In-Reply-To` and `references` /
     `References`, and **the delivery's own id from `message_id` / `MessageID` /
     `Message-Id` / `message-id`**. Mailgun's and Postmark's field *names* are
     both recognised.

     **Their signatures are not.** `X-Wayfindr-Signature` is Wayfindr's own
     scheme, and no provider emits it: Mailgun signs a timestamp and token with
     its own key, Postmark does not HMAC the body with your secret at all. So a
     provider's inbound webhook cannot be pointed straight at this endpoint —
     every delivery answers `401`. Something has to sit in front that verifies
     the provider's own signature and re-signs the body as `sha256=<hex>`. That
     is a small function or worker, and Wayfindr does not ship one yet.

     **Send the message id even though nothing rejects you for omitting it.** It
     is what makes a redelivery safe: a provider that retries after a timeout or
     a lost response is recognised and ignored. Without it, the retry is treated
     as a new email — a second conversation, or a threaded reply inserted twice.

     Only the **sender** and **recipient** fields decide whether a delivery is
     usable at all. The rest have defaults, which is a separate problem
     described in step 3.
  3. **Give each site the address mail arrives at**, under **Sites → the site →
     Email to this site**. A delivery whose recipient matches no site's address
     is answered `200 Ignored` — deliberately, so a provider does not retry
     forever — which means a correctly signed webhook can look perfectly healthy
     while creating nothing at all.

     **Three things can go wrong after a delivery is signed correctly, and none
     of them says so in the response.**

     - *Nothing appears, response says `200 Ignored`.* Either the sender address
       is unusable, or the recipient matches no site. Nothing was created.
     - *A conversation appears but is empty or misthreaded, response says
       `200 Accepted`.* The sender and recipient mapped; the **body**, **subject**
       or **threading** fields did not, so the delivery was accepted with
       defaults. A conversation reading `(no message text)`, or a reply that
       opened its own conversation instead of joining the original.
     - *Duplicates appear on a retry.* The message id was not sent — see step 2.

     A `404` or a `401` means the secret or the signature, and both say so.

  Outbound replies use your existing mail configuration.

- **Support hours, an away state, and offline capture.** The widget behaved
  identically at 3pm Tuesday and 3am Sunday. A site can now say when it is open,
  in **its own timezone**, show the words you choose when it is closed, and still
  take the question. Somebody can also close the desk early and have it mean
  something.

- **A pre-chat form.** Sites that need to know who is asking can ask before the
  conversation reaches the queue, with the fields they choose.

- **Password recovery.** There was no forgot-password route. Recovery meant an
  operator with production shell access running a command. Agents can now
  recover their own password.

  **Configure and test outbound mail before you rely on this.** Laravel's default
  mailer writes to the log rather than sending, and the reset form tells the
  agent a link is on its way either way — so an install without working mail
  gives a locked-out agent a dead end that looks like success. The operator
  console's mail settings include a send test; use it.

- **Per-site widget appearance.** A site's widget can wear its own colour, sit in
  the corner it chooses, and speak the operator's own words.

- **The widget speaks the visitor's language.** Every word in the chat box was
  English, hardcoded. A visitor did not choose Wayfindr and cannot be asked to
  read a language they do not speak — they arrived on somebody's website with a
  question.

  The widget now carries a language catalogue, and **German ships complete**. It
  picks a language before it draws anything: your own page's choice first (add
  `data-wayfindr-locale="de"` to the install snippet if your app knows what the
  visitor reads), then the visitor's own browser, then the site default under
  **Sites → the site → What language the widget speaks**, then English.

  The browser deliberately outranks the site default. The default is your guess
  at who visits; the browser is the visitor answering for themselves.

  **Nothing changes unless you want it to.** With no default configured the
  widget follows each visitor's browser and falls back to English, exactly as
  before. Your own words — the away message, the intake introduction, the
  cobrowse notice — are shown as you wrote them, in whatever language you wrote
  them.

- **The dashboard speaks German, on some surfaces.** An agent can choose their
  language under **Profile**, and four surfaces follow it: the profile page
  itself, the conversation queue, the ticket list, and the app shell around
  them — the rail, the topbar and the search.

  **The conversation detail page does not yet.** It was planned for the next
  release after 0.7.0. A page
  that has not been translated renders in English rather than showing a
  half-translated screen, and the shell renders in whatever language the page
  it is framing does. So an agent who chooses German sees German on the queue
  and English the moment they open a conversation. That is deliberate and it is
  visible; it is not a bug you need to report.

- **A visitor directory.** The desk can now list the visitors it has heard from,
  with a path into each profile and any live conversation. Live presence — who is
  on the site *right now* — is not part of this and is recorded in ADR 0016,
  because it is the first surface that makes Wayfindr's visitor data feel like
  surveillance and needs a retention decision before it is built.

- **A read-only public API.** The API surface was previously the widget talking
  to its own backend, plus inbound webhooks from GitHub, GitLab and Jira — there
  was nothing an account could call on its own behalf. There is now an
  authenticated public surface with a decided isolation model, documented in
  ADR 0018. Writes are deliberately not included yet.

### Changed

- **Conversation closes and reopens are recorded from this release forward.**
  `conversations.closed_at` was a current-state column, nulled on every reopen,
  so the previous answer was destroyed each time. There is now a lifecycle log.
  Nothing you do changes because of this, but reporting can only measure from the
  date your install began keeping it, and the Reports page names that date.

- **The test suite runs against PostgreSQL as well as SQLite.** CI ran SQLite
  only, while every documented install runs PostgreSQL — so a query valid on
  SQLite and invalid on Postgres could ship green. Both engines now run on every change. This is invisible in
  the product and is the reason several of the above features are trustworthy.

### Fixed

- The installer's closing message pointed at the readiness page's old address.
  It still redirects, so nobody was stranded — but the last thing a fresh
  install printed was a detour rather than the page that owns readiness now.

## [0.6.0] - 2026-08-21

**No operator action required.** Pull, restart, and migrations run themselves.

The interface renovation described in ADR 0014 lands in this release. **The
dashboard looks substantially different** — a permanent sidebar instead of a row
of tabs, a new typeface, denser queues, a colour per site, and a dark mode. Your
data, URLs, and the install snippet on your pages are untouched; this is the same
application wearing a different face. Screenshots of the queue, a conversation,
dark mode, and the operator console are on the
[0.6.0 release page](https://github.com/adamgreenwell/wayfindr/releases/tag/v0.6.0).

The operator side got the same treatment, plus a pass over its wording: pages
are named for what they do rather than for the mechanism behind them, and the
console is grouped into tabs instead of one long scroll. **One access change is
worth reading before you upgrade** — the readiness report is now operator-only.
It is the first item under *Changed*.

### Added

- **Every site now has a colour.** Wayfindr is built for one desk covering many
  sites, so the question an agent asks all day is *whose visitor is this?* A
  colour answers it faster than a repeated site name. Pick one per site under
  **Sites → Edit name and domain**; it appears wherever that site does, and on
  the widget its visitors see.

  Existing sites are assigned a colour automatically when you upgrade, in
  creation order, so each of your sites starts out distinct from the others.
  Nothing to configure unless you want to change them.

- **Move through the queue without going back to it.** Opening a conversation
  used to be a round trip: read it, return to the queue, find your place, open
  the next one. A conversation now carries the queue it came from — previous and
  next, your position in it, and a menu of the others — so a run of work is one
  pass instead of many. It follows the queue you actually used, including its
  filters and search, and it stays out of the way when you arrive from a
  notification or a support-code lookup, where there is no queue to speak of.

### Changed

- **The readiness report is now for operators only.** `/dashboard/readiness`
  reported on the installation itself — mail, queues, storage, attachment
  scanning, debug mode, the commands to run — and any account administrator
  could open it, while every settings page that could act on what it said
  refused them. It also let them record readiness confirmations, attesting on an
  operator's behalf that something about the install had been checked.

  It now lives only in the operator console. The old address still works and
  takes you there, so existing links are not dead ends; anyone who is not a
  platform operator is refused, the same as anywhere else under `/operator`.
  Nothing is lost — the console shows everything that page did.

  ⚠ **Operator action** if someone who is *not* a platform operator was using
  that page: give them the platform operator role, or have an operator take over
  readiness checks. On an install set up the documented way the first account
  owner is already the initial platform operator, so most installs are
  unaffected.

- **The operator console is grouped into tabs.** It had grown to sixteen
  sections on one page. They are now five, named for the question being asked —
  *Overview*, *Health*, *Go live*, *Data* and *Access* — and the tabs carrying
  something that needs attention say so with a count. Overview opens first and
  carries the summary and the single recommended next step, so the most
  important thing is still the first thing.

- **Operator pages say what they do.** Several were named after the machinery
  behind them rather than the job in front of you. *Break-glass* — a security
  term for the emergency envelope on the wall — is now **Operator access**, and
  the screen opens by telling you what it guarantees: an operator cannot see any
  account's conversations or tickets, and asks for read-only, expiring access
  that the account approves, watches and can end.

  Elsewhere *Dogfood readiness* is now **Before real support traffic**,
  *Post-install smoke path* is **Prove the install works**, *Readiness proof
  coverage* is **What you have confirmed**, and *Retention posture* is **How
  long data is kept**. Status wording is consistent across every readiness
  surface. Nothing changed about what these pages check or record — only what
  they are called, including in your account's audit log, where operator access
  events used to read as "Break Glass Resource Viewed".

- **The operator console stopped describing a feature it already has.** It still
  said customer-data access was "Not enabled" and would require scope, expiry,
  approval and audit "before it exists". That shipped a release ago with exactly
  those four properties.

- **The operator console is part of the application now.** Every operator page —
  the console, the setup checklist, mail, storage, scanning, backups and
  operator access — used to render outside the dashboard entirely, with a single text
  link at the top of each page to get back out. They now sit in the same shell as
  everything else, with their own list of sections down the side, so moving
  between them no longer means going back to the console first.

- **A conversation looks like a conversation.** The chat widget has always shown
  replies as a back-and-forth. The agent's own view of the same exchange stacked
  every message full width in one column, so the two halves of a conversation
  looked like different things and only the agent got the log. Visitor messages
  now sit on the left carrying their site's colour, replies sit on the right, and
  delivery state sits on the message it belongs to.

  A message with no text and no attachment now says so, instead of rendering as an
  empty box with a timestamp in it.

- **The widget follows the visitor's colour scheme.** A visitor whose device is
  set to dark mode now sees a dark chat panel, and it wears its site's colour on
  its top edge. It takes its colours from the same source the dashboard does, so
  the two cannot drift apart again.

- **Every queue is readable again.** Conversations, tickets, alerts and sites all
  used to stack bands of controls above the first row and give each row about
  130 pixels. Lanes now carry their own counts, filters sit on one line, and rows
  are less than half the height &mdash; the same screen shows roughly four times as
  much without dropping anything it used to tell you.

  Colour now means something everywhere. A calm row is no longer marked in amber:
  red appears where somebody is waiting, and each row carries its site's colour as
  a stripe so you can tell whose work it is at a glance.

- **The dashboard's typeface now ships with the application.** IBM Plex is
  served from your own install rather than fetched from a font CDN, so an
  install on `localhost`, on a bare IP, or behind a firewall renders the same as
  one on a public domain. Previously a font host was configured but never
  actually used, so every install already fell back to the system stack.

### Fixed

- **Long commands stay inside their card.** A setup command wide enough to
  exceed the page — the support-loop script, with a real host page URL in it —
  stretched its whole list past the edge of the card and made the page scroll
  sideways. Commands now scroll within their own box.

- **The dashboard no longer calls an install ready while something is
  unconfirmed.** The support checklist reported "Ready for visitors" whenever
  nothing had outright failed, even though the scheduler check can only ever be
  confirmed by a person and so was always outstanding. It now says *Nearly
  ready* until the last item is confirmed.

- **Smaller console corrections.** The recommended next step printed its
  explanation twice when that step came from the setup path; a summary line
  reported counts using different words than the labels directly above it; and
  a link to a specific tab scrolled it underneath the header.

### Removed

- **The unused frontend build.** Wayfindr shipped a Vite and Tailwind pipeline
  that no page ever loaded: it was built on every release and referenced by no
  template. Removing it takes an entire Node stage out of the released image.

  If you deploy manually rather than from the published image, the `npm ci` and
  `npm run build` steps in the deploy flow are gone — see
  `docs/self-hosting/runtime-requirements.md`. They were already doing nothing;
  removing them is safe on any install. Nothing else about deploying changes.

## [0.5.0] - 2026-08-18

**No operator action required.** Pull, restart, and migrations run themselves.

Nothing changes for a site you leave alone, and the install snippet on your
pages is untouched. Everything below is new capability on the site settings
screen.

### Added

- **A site can be renamed, and its domain corrected.** Both were fixed at
  creation and could never be changed afterwards, so a typo in a site's name was
  permanent. Neither field identifies the site — the widget works from the site's
  public key — so renaming cannot interrupt a live install, and the snippet
  already on your pages keeps working untouched.

- **A site can be archived when you stop supporting it.** Archiving takes the
  site out of service: the widget stops answering for it everywhere and
  immediately, including for visitors who already have it open. The site also
  leaves the working site list, the conversation and ticket queues, and the
  dashboard, so retired work stops competing for attention with live work.

  Nothing is deleted. Every conversation, ticket, visitor and audit record stays
  exactly where it was, and restoring the site puts it straight back into
  service. Archived sites stay reachable under the site list's **Archived**
  filter, and stay selectable in the audit log, because their history outlives
  their being in service.

- **A site can be permanently deleted.** This destroys the site and everything
  recorded beneath it — conversations, messages, attachments, tickets, visitors,
  cobrowse history, and the site's own audit trail. It cannot be undone; the only
  way back is a backup taken beforehand.

  It is deliberately awkward to do by accident. The site must be archived first,
  so a deletion can never cut off a visitor mid-conversation; only an account
  owner can do it, where archiving needs only an admin; and the site's name has
  to be typed exactly to confirm, against a summary of what will be destroyed. A
  record of the deletion — who did it, which site, and how much it contained — is
  kept against the account afterwards, outliving the site it describes.

The self-hosting installation and troubleshooting guides now also cover
installing at a local, private, or IP address, which 0.4.0 introduced.

## [0.4.4] - 2026-08-14

**No operator action required.** Pull, restart, and migrations run themselves.

Your install snippet changes, but the one already on your pages keeps working.
Copy the new one from the site settings screen when convenient — see below.

### Changed

- **The widget no longer loads anything from a third party.** Its realtime
  library came from a public CDN (`js.pusher.com`), which meant an install
  without outbound internet lost live updates with nothing to explain why, a
  host page with a strict content-security policy could not load it, and every
  visitor's browser contacted an external service to use support chat. The
  library now ships inside `widget.js`, so a self-hosted install serves every
  byte it runs and only your own host needs allowing through.

  The install snippet on the site settings screen is now a single `<script>`
  tag. Existing pages carrying the older two-tag snippet continue to work —
  the extra tag is simply redundant — so replace it whenever it suits you.

  The bytes are not new: pages with realtime already downloaded this same
  library, from further away, in an extra request. Installs without realtime
  configured carry nothing extra.

## [0.4.3] - 2026-08-14

**No operator action required.** Pull, restart, and migrations run themselves.

### Fixed

- **The widget's live updates now connect.** They never did: the realtime
  client requires a `cluster` setting even when the server address is given
  outright, and without one it failed while being created — on every install,
  whatever the address. Visitors fell back to polling for new messages, so
  replies arrived within a few seconds rather than instantly, and typing
  indicators never appeared at all. Nothing reported it, because the failure
  was swallowed silently until 0.4.2 began logging it.

## [0.4.2] - 2026-08-14

**No operator action required.** Pull, restart, and migrations run themselves.

### Fixed

- **A visitor's message is no longer reported as failed after it was
  delivered.** If the widget's realtime connection threw while starting up,
  the composer reported "Message could not be sent" for a message the server
  had already accepted and stored. Visitors retried, sending a duplicate that
  also succeeded and also reported failure. Only a genuinely rejected send is
  reported as one now.
- **An agent's reply reaches the widget even when realtime is unavailable.**
  The message poll that exists as the fallback for realtime was scheduled
  after the realtime connection in the same unguarded sequence, so a fault
  there removed the fallback along with it — leaving a visitor no route at
  all for a reply. Realtime setup is now isolated and the poll always runs, so
  a reply arrives within a few seconds regardless.
- **Faults inside the widget are written to the browser console.** They were
  caught deliberately, so a visitor never sees a stack trace over a chat box,
  but they were caught *silently* — leaving nothing to diagnose from. They now
  log what failed while the visitor-facing behaviour stays unchanged.

## [0.4.1] - 2026-08-14

**No operator action required.** Pull, restart, and migrations run themselves.

If you installed 0.4.0 at an **IP address** and could not reach it, this is
the fix. `./wayfindr/install.sh --upgrade` also repairs the existing
environment file for you.

### Fixed

- **An install whose address is an IP now completes a TLS handshake.** 0.4.0
  obtained a certificate for such hosts and then refused every connection —
  browsers reported `ERR_SSL_PROTOCOL_ERROR` — because a client connecting to
  an IP address sends no SNI, leaving Caddy with no name to select a
  certificate by. The certificate was issued correctly and never served,
  which is why the logs looked healthy and the installer reported success.
  A default SNI is now configured for every locally-issued certificate.
- **Upgrading repairs an environment file generated by 0.4.0.** The file is
  preserved across upgrades because it holds your secrets, so the new setting
  would otherwise be missing and the install would restart, pass its health
  check, and stay unreachable. ⚠ **Operator action** if you run the Compose
  stack by hand rather than through `install.sh`: add
  `CADDY_GLOBAL_OPTIONS_EXTRA=default_sni <your host>` to your env file, using
  the same value as `SERVER_NAME` (without brackets, for an IPv6 address).
- **The certificate-export command can be copied and pasted.** It was printed
  across two lines joined by a trailing backslash, which only continues a line
  when a newline follows immediately — pasted as one line it escaped a space
  instead and failed with `unknown docker command`. It is the first command a
  local-certificate operator runs. Corrected in the installer output and in
  both self-hosting guides.

## [0.4.0] - 2026-08-14

**No operator action required.** Pull, restart, and migrations run themselves.

Existing installs are untouched. The environment file is preserved whenever
the installer re-runs, so an install that is already serving keeps the URL,
the published ports, and the certificate arrangement it was set up with.
Everything below applies to installs created from here on.

### Added

- **Local and internal hostnames are supported install targets.** Hosts that
  no public certificate authority can issue for now receive a certificate
  from Caddy's own CA instead of attempting an ACME challenge that could only
  fail: `localhost`, IP addresses, the reserved suffixes (`.localhost`,
  `.local`, `.internal`, `.home.arpa`, `.test`, `.example`, `.invalid`,
  `.onion`, `.alt`), and any single-label name. Because no challenge is
  involved these are **not** restricted to port 443 the way a publicly-issued
  certificate is, so `https://localhost:2345` is a valid install URL.

  Browsers warn until that CA root is trusted. The installer prints the
  command that exports it when it applies, and
  [docs/self-hosting/install.md](docs/self-hosting/install.md) covers adding
  it to a trust store. The root lives in a Docker volume, so it survives
  upgrades and only needs trusting once per client machine.

- **`--app-url` accepts a bare host** and infers the scheme: loopback hosts
  become `http://`, everything else `https://`. The URL it settled on is
  printed rather than assumed silently, so `--app-url localhost` works and
  says what it did.

### Fixed

- **The URL given to `--app-url` is now the URL the stack serves**, including
  its port. Plain-HTTP installs previously published on a hardcoded
  `127.0.0.1:18080` whatever the URL said, so `--app-url http://localhost`
  reported a successful install and printed a `/setup` link on a port nothing
  was listening on. The URL's port now drives the published port, and its
  host decides the interface: loopback publishes on loopback only, any other
  host on all interfaces, as its URL implies.
- **`--app-url localhost` is accepted.** It was previously rejected outright
  for having no scheme.
- **`--behind-proxy` no longer claims the port it tells you your proxy owns.**
  With a custom public port matching one of the stack's internal loopback
  ports, the stack published that port itself, so a proxy binding all
  interfaces could not take it. ⚠ If you run behind your own proxy, point it
  at the value of **`WAYFINDR_LOCAL_BIND`** in your environment file rather
  than assuming `127.0.0.1:8000` — it is usually that, but it moves when your
  own public port would collide with it, and the installer now prints the
  address to use. Existing installs keep whatever value they already have.
- **The installer reports the URL recorded in the environment file** rather
  than the one passed on the command line. Re-running an existing install
  with a different `--app-url` previously printed the new URL while the stack
  carried on serving the original one.
- **Malformed URLs are refused instead of producing a broken install.**
  Addresses that no client will open (`1.2.3.256`, `[1::2::3]`,
  `http://localhost:80:90`), hosts containing characters a hostname may not
  contain, names with labels beyond the DNS length limits, embedded
  credentials, and query strings or fragments were all previously accepted:
  the stack started, the health check passed, and the operator was handed a
  setup URL that could not be opened.

## [0.3.2] - 2026-08-11

**No operator action required.** Pull, restart, and migrations run themselves.

### Fixed

- Empty self-hosting storage volumes are now initialized by a one-shot root
  helper before the non-root app services start. This preserves Docker `nocopy`
  protection against first-boot copy races while keeping Laravel's writable
  storage tree owned by the `wayfindr` user.

## [0.3.1] - 2026-08-11

**No operator action required.** Pull, restart, and migrations run themselves.

### Changed

- PHP 8.4 is now the declared minimum everywhere, matching the dependency lock
  and the official self-hosting image. This corrects the previous documented
  floor; it does not introduce a new runtime requirement beyond what the
  published dependency set already enforced.
- The self-hosting Compose stack now mounts the shared application storage
  volume with Docker `nocopy`, avoiding a first-boot race when app services are
  created in parallel and letting the entrypoint create Laravel's storage tree.

### Security

- Refreshed the locked PHP dependency set to clear current Composer advisories
  in Guzzle, Laravel, League CommonMark, and Symfony. Source-based self-hosters
  should install from the reviewed lock file after updating; official images
  receive the refreshed dependencies through the normal release artifact.
- Composer now resolves dependency updates against PHP 8.4.1 so automation sees
  the patched PHP 8.4 floor required by the refreshed Symfony packages.

## [0.3.0] - 2026-08-11

**No operator action required.** Pull, restart, and migrations run themselves.

### Added

- Releases can now carry **advisory notices** — things worth telling you about
  that are not worth stopping your upgrade over. They appear on the operator
  console, in `wayfindr:upgrade-guard`, and in the installer's upgrade output,
  and they block nothing. Where a notice can be checked automatically it
  disappears on its own once the thing is done.
- The first one: **run a queue worker on the `backups` connection**. Without it,
  "Run a backup now" queues a job nothing will process and the run sits at
  *Running* indefinitely. Scheduled backups are unaffected. Compose stacks run
  this worker themselves; host-managed installs (Forge and similar) need one.

  **Get the command from `/operator/settings/backups`** rather than copying it
  from here. That page fills in *your* configured queue name and timeout, and
  `BACKUP_QUEUE` can move the backups queue off its default — a copied
  `--queue=backups` would then start a worker draining a queue nothing dispatches
  to, leaving backups queued forever after you did exactly as you were told. With
  stock settings it is:

  ```bash
  php artisan queue:work backups --queue=backups --sleep=5 --tries=1 --timeout=3600
  ```

  This is the same requirement 0.1.0 described in prose. It is now checked
  against a real worker heartbeat, and the check has **three** answers rather
  than two:

  - **A worker has been seen** — nothing is reported. If you already run one you
    will not hear about this at all.
  - **No worker has been seen** — the advice appears, which is the case it exists
    for.
  - **This install cannot tell** — the advice appears *and says so*. A worker
    records its heartbeat in the cache, so an `array` or `null` cache driver
    cannot carry that sighting from the worker process to the web process. Rather
    than guess, it reports that it could not check; you may well already have a
    worker running.

  That third answer is deliberate. Reporting "no worker" because of a cache
  driver would blame you for a configuration that is none of this check's
  business, and treating "cannot tell" as a pass would hide a genuinely missing
  worker.

  The installer is the exception, and deliberately so: it prints this advice
  while upgrading whether or not you need it, because it runs *before* the
  release is installed and cannot evaluate the check. Treat what it prints as
  "this release advises", not as a finding about your install — that is how it is
  worded. The running install is what tells you whether it actually applies.

  To silence it without running a worker, add
  `<release>/backups-queue-consumer` to `WAYFINDR_ACKNOWLEDGED_ACTIONS`; that is
  honoured everywhere, including the installer.

  Worth being explicit about why this is advisory rather than enforced: the only
  way to enforce it would have been to refuse traffic, and taking a whole support
  platform down because a *backup* worker was missing is not a proportionate
  answer. A release that can only shout or stay silent will eventually shout at
  the wrong time.

### Fixed

- **The upgrade-floor refusal no longer tells you how to defeat it.** When an
  install has no recorded release, that refusal offers `WAYFINDR_UPGRADE_FROM` so
  you can state where you are — and it used to suggest setting it to the floor
  version itself. Since that value is trusted as your stated origin, following
  the suggestion cleared the very check being explained: an install genuinely too
  old to upgrade directly would migrate on a path whose migrations no longer
  ship. It now asks for the release you upgraded *from*, and says plainly that
  stating a version below the floor is still refused.
- **A current install is no longer told it is too old.** `minimum_upgrade_from`
  produces two different refusals — *you are demonstrably below the floor* and
  *nothing records where you are, so it cannot be checked* — and the refusal you
  meet during a migration printed the first for both. An install that was
  perfectly up to date but had lost its release-state file was told it was "older
  than this release allows" and sent off to reinstall an ancient version, with no
  mention of the override that would have cleared it in a line. The two are now
  distinguished wherever they are reported.
- The Compose stack's backup worker now follows `BACKUP_QUEUE`. It ran with a
  hard-coded `--queue=backups` while the application dispatched to whatever
  `BACKUP_QUEUE` named, so an operator who changed it had a worker draining a
  queue nothing was sent to — every GUI-triggered backup stuck at *Running*,
  with no error anywhere. Only installs that set `BACKUP_QUEUE` were affected.

## [0.2.0] - 2026-08-10

**No operator action required.** Pull, restart, and migrations run themselves.

This is the first release you can upgrade *to* across a release boundary with a
published manifest on both sides, so it is also the first real exercise of the
upgrade guard added in 0.1.0. It deliberately declares nothing: the point is to
prove the mechanism on a release where being wrong costs nothing.

### Added

- The backups page now reports whether a queue worker has actually been seen on
  the `backups` queue, instead of leaving you to find out when a run sits at
  *Running* forever. It names the missing worker and prints the exact command for
  your install's configured queue and timeout. Where the platform genuinely
  cannot tell — a cache driver that cannot carry a sighting between processes —
  it says so rather than blaming the configuration.

### Fixed

- The upgrade guard and the installer preflight can no longer disagree about what
  an upgrade owes you. The two are separate implementations in different
  languages (the preflight has to answer *before* the image is pulled, so it
  cannot ask the artifact), and they had drifted repeatedly — the preflight
  reporting "clear", the pull going ahead, and the new release then refusing to
  start. They now share one classification, and a test fails if the two ever
  answer differently.
- Upgrade refusal messages no longer contradict themselves. The report command
  and the migration refusal render one shared set of instructions, so an action
  you can still clear by acknowledging it is never also described as one that
  needs a rollback.

## [0.1.0] - 2026-08-05

The first stable release. `v0.1.0-alpha.1` through `v0.1.0-alpha.3` were
prereleases of this same version; everything below landed after `alpha.3`.

**⚠ Requires operator action.** Running backups from the operator GUI needs a
**second queue worker** on the dedicated `backups` connection. Without it the
"Run a backup now" button queues jobs nothing will ever process, and the run sits
at *Running* indefinitely. Scheduled backups are unaffected.

```bash
# Compose stacks get the backup-queue service from the refreshed compose.yml.
# On Forge or any host-managed setup, add a second worker:
php artisan queue:work backups --queue=backups --sleep=5 --tries=1 --timeout=3600
```

One thing to expect if you check both: this release's *machine-readable* manifest
declares no required actions, so the upgrade guard below will not stop you and
the installer will not warn you. That is deliberate rather than a contradiction.
The guard can only enforce what it can evaluate, and a "does the backups queue
have a consumer" check does not exist yet. Declaring it as an operator
attestation instead would make every operator acknowledge it by hand — a weaker
signal than this paragraph, since an attestation proves only that someone typed
something. The requirement is real; this release states it rather than enforces
it. It is also why the first enforcing release deliberately requires nothing of
its own: a release that refused traffic the moment it landed would punish
installs that were already doing the right thing.

### Added

- Operator settings under `/operator`: mail, attachment storage, malware
  scanning, and backups are configured in the browser, stored in the database,
  and override env without a restart (ADR 0011).
- A guided onboarding checklist as the landing page after `/setup`, replacing the
  read-only readiness screen for first-run configuration.
- Backup and restore: `wayfindr:backup` and a guarded `wayfindr:restore`, with an
  optional offsite mirror to an S3-compatible bucket and age-based retention
  (ADR 0009, ADR 0010).
- **⚠ Operator action** — Operator backups GUI: configure destination, retention,
  and per-install prefix; run a backup on demand; review run history; and perform
  a confirmed in-GUI restore. Running backups from the GUI needs the second queue
  worker described above; without it those runs never start. The in-GUI restore
  additionally requires a Redis-backed queue, cache, and maintenance state — where
  that is not met, the page explains why and points to the CLI (ADR 0011).
- Releases can now declare what they require of an operator, and the install
  enforces the declaration (ADR 0013). A release publishes a manifest naming each
  required action, when it has to happen relative to the upgrade, and whether the
  platform can verify it or the operator has to attest to it.
- **An install with unmet requirements refuses to migrate.** `migrate` stops
  before touching the schema, names the release, the action, and the exact
  command, and exits non-zero — so the previous image is still runnable and the
  recovery is to complete the action or restart the old tag. Requirements that
  can only be carried out once the new code is live gate **serving** instead: the
  app starts, keeps answering `/up` so health checks and load balancers behave,
  and refuses other traffic until they are met. Blocking migration on those would
  withhold the very state they need and could never be satisfied.
- Enforcement lives in the artifact, not the installer. An operator upgrading
  from an older release runs *their* installer, which has no preflight and cannot
  be given one — so a guarantee that lived there would not bind the upgrades that
  need it most.
- `install.sh` additionally refuses **before pulling** when it can read the target
  release's manifest. Some actions have to be performed while the old release is
  still live, and that is the only moment they can still be honoured; afterwards
  the artifact can report the problem but not give the moment back.
- A release can declare the oldest version it will upgrade from, and refuse a
  jump that skips a release whose required action cannot be performed after the
  fact.
- Attested actions are acknowledged one at a time, naming the release and the
  action — `WAYFINDR_ACKNOWLEDGED_ACTIONS=0.2.0/backups-worker` — so an
  acknowledgement can never become a blanket opt-out. It lives in the environment
  because the guard runs before migration, when the schema is still the old
  release's.
- Versions now compare in order rather than only for equality, so guidance that
  depends on which install is newer — restore's schema-skew warning most of all —
  can say which way the mismatch runs instead of hedging both directions
  (ADR 0012).
- Every install now carries a release identity — official images bake theirs at
  build time, source builds derive one from the `VERSION` file, and `WAYFINDR_VERSION`
  and `WAYFINDR_COMMIT` override both. Backup archives record the version and the
  commit, and a restore warns when the archive's *version* does not match the
  running install. Where a build stamps its commit into that version — official
  images and derived Forge deploys both do — two different builds are told apart.
  Two archives sharing a plain version string are not, because the separately
  recorded commit is not yet compared (ADR 0012).
- Forge deploys derive that identity from the checkout on every deploy, rather
  than reading a value typed into the Environment panel that keeps claiming a
  release after the site has moved off it. A tagged checkout reports its version,
  anything else reports a development identity, and a working tree carrying local
  edits reports one that is explicitly unverifiable rather than a commit that does
  not describe what is deployed.

### Fixed

- A restore no longer treats two unverifiable versions as a match. Installs
  without a release identity reported `unknown` on both sides, which compared
  equal and silently skipped the schema-mismatch guard; an unverifiable pair now
  keeps the site in maintenance for the operator to check.
- The Forge identity snippet no longer aborts untagged deploys, replaces the
  `.env` symlink with a detached copy, or reports every clean zero-downtime
  release as a modified tree. It also now *adds* the identity keys when `.env`
  lacks them, rather than substituting into lines that are not there and silently
  leaving the identity on its fallback; and it stays ASCII, because the snippet is
  pasted into a browser editor and a mangled character inside a quoted string
  ends the string early and fails the deploy somewhere else entirely. This only
  affects operators tracking `main` who copied the snippet before this release —
  no published release contained it. If a deploy warns that `.env` is a regular
  file, follow *Repairing a detached environment file* in the Forge guide.

---

Releases before this changelog — `v0.1.0-alpha.1` through `v0.1.0-alpha.3`
(2026-07-21 to 2026-07-22) — are not reconstructed here. They are early alpha
builds, and their history lives in the git tags and commit log. This changelog
starts fresh rather than backfilling entries after the fact; the gap is
deliberate, not an absence of changes. Everything merged *after* `alpha.3` is
recorded under **0.1.0** above, so an operator upgrading from it still gets the
full picture.
