# Backup and Restore

Wayfindr holds customer support conversations, tickets, and audit history — the
kind of data whose loss is unrecoverable. Two artisan commands take and restore
a backup, and a restore drill proves the round trip on a disposable VM against
a published artifact, because a backup whose restore has never been run is a
hope, not a backup (ADR
[0009](../decisions/0009-backup-and-restore.md)). That drill is dispatched
deliberately before a release rather than run on every pull request — it builds
a fresh Ubuntu host, so putting it in the ordinary CI path would add tens of
minutes to every change.

```bash
# Take a backup.
docker compose -f docker/self-hosting/compose.yml --env-file docker/self-hosting/.env \
  exec web php artisan wayfindr:backup

# Restore one (into an empty install; add --force to overwrite a populated one).
docker compose -f docker/self-hosting/compose.yml --env-file docker/self-hosting/.env \
  exec web php artisan wayfindr:restore /path/to/wayfindr-backup-YYYYMMDD-HHMMSS-xxxxxx.tar.gz
```

On a one-line installer stack the files live in `./wayfindr`, so run the same
commands with `-f wayfindr/compose.yml --env-file wayfindr/.env`. On Laravel
Forge or any non-container host, `artisan` lives under `apps/server` — `cd
apps/server && php artisan wayfindr:backup`.

## What a backup captures

`wayfindr:backup` writes one timestamped `.tar.gz` containing:

- **A PostgreSQL dump** (`pg_dump`) — the source of truth. Every account,
  conversation, message, ticket, audit event, user, break-glass grant, and
  attachment *metadata row*.
- **Local attachment binaries** — the files on the private `attachments`
  disk(s), for installs using local storage.
- **A manifest** recording the Wayfindr version, the storage disk in effect,
  which local disks were captured, which disks rows depend on that the archive
  does *not* carry, and a fingerprint of the `APP_KEY` the backup was taken
  with.

It deliberately does **not** capture the erasure ledger in
`storage/app/erasure-ledger/`: a restore reads it to erase again anyone the
archive brings back, so an archive must not be able to roll it back. See
[Erasures survive a restore](#erasures-survive-a-restore).

### The archive needs the `APP_KEY` it does not contain

Several columns are encrypted at rest with `APP_KEY` — single sign-on client
secrets, outbound webhook URLs and secrets, external-issue provider
credentials, account AI connection snapshots, reply-delivery recipients, and
ticket comment bodies. The key is deliberately **not** in the archive, because
an archive carrying the key that
decrypts its own secrets is not a protected archive.

The consequence is the one to plan for. **Restore your `APP_KEY` — and any
`APP_PREVIOUS_KEYS` — alongside the archive.** An install that has rotated its
key holds ciphertext written under the older ones, and Laravel falls back
through `APP_PREVIOUS_KEYS` to read it, so carrying only the current key still
leaves the older rows unreadable. The manifest records a fingerprint per
decryption key for exactly this reason, and a restore warns unless this install
holds every key the archive needs. Restoring onto a freshly installed stack — which is the ordinary
disaster-recovery path — mints a new key, and a restore under a different key
succeeds: the database loads and the install starts, but encrypted values are
unreadable. Reads can throw or report an unavailable credential. Those values
are not recoverable; they have to be re-entered.

A restore compares the manifest's fingerprint against the running key and warns
before doing anything destructive. An archive taken before this field existed
reports "could not be verified" rather than a match — which is not the same as
agreement, and should be treated as a reason to check.

#### Putting a missing key back — restart before you retry

When the warning says a key is missing, the fix is to restore it to `APP_KEY` or
`APP_PREVIOUS_KEYS` and run the restore again. **On the Compose stack, editing
the env file is not enough for the in-GUI restore.** That restore runs on
`backup-queue`, a long-lived `queue:work` process — the same one this page tells
you to leave running, because it is what runs the restore — and it read the key
set once, when it started. Press confirm after editing the env and it compares
the archive against the old keys, completes the destructive restore anyway, and
*then* reports the mismatch.

So after changing either key:

```bash
docker compose up -d --force-recreate web backup-queue
```

Then reload the restore page and confirm the warning is gone **before** you
submit. Recreate both, not just the worker: the preflight on that page runs in
`web`, so a stale `web` alongside a fresh `backup-queue` misleads you in the
other direction just as easily.

`wayfindr:restore` on the command line has no such problem — each invocation is a
new process that reads the env fresh.

#### If the keys are genuinely gone

The clean fix is to put the original `APP_KEY` back and restore again. If it
cannot be recovered, the order below matters, because the obvious one does not
terminate: re-entering the lost values needs the settings and two-factor
screens, those are authenticated HTTP routes, maintenance mode blocks them — and
lifting maintenance first leaves agents unable to sign in at all, because
reading their encrypted two-factor secret throws.

**Clearing is not one operation.** Columns using Laravel's `encrypted` cast
do not all clear the same way: some are `NOT NULL`. Setting those to `''` does not help either — the cast
still tries to decrypt an empty string and still throws `DecryptException`. For
those, the row itself goes.

1. **While the site is still in maintenance**, reset the ciphertext directly in
   the database. Nothing decrypts it there, which is why this step comes first.

   Nullable — clear the column and keep the row:

   ```sql
   UPDATE users SET two_factor_secret = NULL,
                    two_factor_recovery_codes = NULL,
                    two_factor_confirmed_at = NULL;
   UPDATE conversation_draft_refinements SET input = NULL,
                                             scope = NULL,
                                             preview = NULL,
                                             status = 'failed',
                                             failure_code = 'key_lost';
   UPDATE external_issue_provider_connections SET credentials = NULL;
   UPDATE sites SET identity_secret = NULL,
                    identity_secret_last_four = NULL,
                    identity_verification = 'off';
   UPDATE account_ai_connections SET proposed_configuration = NULL,
                                    active_configuration = NULL,
                                    proposed_revision = NULL,
                                    active_revision = NULL,
                                    tested_revision = NULL,
                                    tested_fingerprint = NULL,
                                    tested_policy_revision = NULL,
                                    tested_at = NULL,
                                    test_generation = NULL,
                                    test_started_at = NULL,
                                    test_status = 'untested',
                                    enabled = FALSE,
                                    uses_installation_default = FALSE;
   ```

   Plus any operator settings row holding a secret. The two-factor companions
   go with the encrypted secret because they describe an enrolment that no
   longer exists, not because they throw. The identity and AI connection flags,
   revisions and test receipts likewise reset alongside their ciphertext.

   Private refinement input, scope and preview are disposable. Clearing them
   with a failed status prevents a pending job from reading lost-key ciphertext.
   Keep metadata send claims until their bounded uncertainty window ends; they
   still protect visitor erasure after a worker interruption.

   Keep the `account_ai_connections` rows disabled with
   `uses_installation_default = FALSE`. Deleting them would restore eligibility
   for the installation connection, silently changing the processor an account
   had chosen. Clearing the old proposal, active revision and test receipts also
   prevents them from authorizing a later save. Do not flip `enabled` back on or
   set installation-default eligibility directly: choose a connection source,
   replace or explicitly clear its credential, test that exact new revision,
   save it and separately enable support processing through the supported
   account workflow. If that workflow is unavailable, leave account AI disabled;
   ordinary support still works. See the [account connection foundation](../product/ai-support-assist-account-connections.md).

   `sites.identity_verification` goes back to `'off'` in the same statement,
   and that part is not tidying. Visitor identity verification fails CLOSED: a
   site left asking for verification with no secret to verify against refuses
   every identifier a host sends, silently, and every visitor on it shows up
   anonymous to agents. Clearing the secret without clearing the mode trades a
   loud failure for a quiet one. Issue each site a new secret from its settings
   page and turn verification back on once the host has redeployed with it.

   `NOT NULL` — delete the rows, because the column cannot hold `NULL` and an
   empty string still throws on read:

   ```sql
   DELETE FROM oidc_connections;
   DELETE FROM outbound_webhook_endpoints;
   DELETE FROM conversation_reply_deliveries;
   DELETE FROM ticket_external_comment_deliveries;
   ```

   What those four cascades take with them, so none of it is a surprise:
   deleting `oidc_connections` also removes `oidc_identities`, so agents re-link
   on their next single sign-on; deleting `outbound_webhook_endpoints` also
   removes its subscriptions **and** its deliveries, which is where
   `outbound_webhook_deliveries.response_body` lived, so that column needs no
   separate step. The two delivery tables are receipts — the conversation
   messages and ticket notes they describe are untouched.

2. `php artisan up`.
3. Sign in, re-enrol two-factor, re-enter the integration credentials, and
   re-create the single sign-on connection and the webhook endpoints that step 1
   deleted. Account AI connections stay disabled until their new source and
   credential have completed the connection workflow above.

An account that requires two-factor will ask each agent to enrol again on their
next sign-in, which is the intended outcome — not a second failure.

Ephemeral or credential-bearing table **data** is deliberately excluded — the
schema is kept, but sessions, password-reset tokens, cache, and queue rows are
not dumped (reviving a session or reset token is a security hole). Redis, Caddy
certificates, and framework caches are not backed up; they regenerate.

### The remote-storage split — read this if you use R2/S3

If `WAYFINDR_ATTACHMENT_STORAGE_DISK` points at an object store (Cloudflare R2
or S3), those attachment binaries are **already durable in the bucket and are
NOT copied into the backup.** The dump restores the metadata rows; the binaries
are served from the bucket exactly as before. This keeps backups small and
avoids duplicating what the object store already keeps — but it means:

> **A backup of a remote-storage install is only as complete as the bucket it
> still points at.** Keep the bucket (and its own lifecycle/versioning)
> reachable. Do not delete a bucket and expect a Wayfindr backup to hold its
> attachments.

Because every attachment row records its own `storage_disk` (ADR
[0007](../decisions/0007-conversation-message-attachments.md)), one install can hold
both local (in-archive) and remote (bucket-resident) attachments — for example
after switching new uploads from local to R2. The backup captures the local
ones and the manifest **names the remote disks** the rows still depend on. The
backup command prints those disks; heed them.

## Where backups land, and getting them off the box

By default the archive is written to `storage/app/backups` inside the
`wayfindr-storage` volume (override with `WAYFINDR_BACKUP_PATH` or the `--path`
flag). That is durable across container restarts, **but it is not offsite** on
its own — a backup that never leaves the machine shares the failure mode of no
backup at all.

### Offsite mirror to a bucket

Set `WAYFINDR_BACKUP_DISK` to a configured filesystem disk and `wayfindr:backup`
uploads the finished archive to it after the local write. The local copy is
always kept; the bucket is a mirror. The stack ships a ready `backups` disk for
any S3-compatible store (AWS S3, Cloudflare R2, MinIO, B2, Spaces) with its own
credentials — just fill these in:

```dotenv
WAYFINDR_BACKUP_DISK=backups
WAYFINDR_BACKUP_S3_BUCKET=my-wayfindr-backups
WAYFINDR_BACKUP_S3_KEY=...
WAYFINDR_BACKUP_S3_SECRET=...
WAYFINDR_BACKUP_S3_REGION=auto            # R2/MinIO: as required by your store
WAYFINDR_BACKUP_S3_ENDPOINT=https://<accountid>.r2.cloudflarestorage.com
WAYFINDR_BACKUP_S3_USE_PATH_STYLE=true    # most non-AWS stores need this
WAYFINDR_BACKUP_S3_ACL=private            # R2 requires this; the default suits AWS
```

The disk defaults its object ACL to `bucket-owner-full-control`, which AWS
buckets accept. Cloudflare R2 rejects any ACL but `private`, so set
`WAYFINDR_BACKUP_S3_ACL=private` for R2 (as above) — otherwise every upload
fails. MinIO and other S3-compatibles vary; `private` is the safe fallback.

(Or point `WAYFINDR_BACKUP_DISK` at any other disk you define — anything except
an `attachments*` disk.)

> **Reload config after setting these.** Wayfindr caches config, so env added
> after the last `config:cache` (or after a deploy) is invisible until you
> reload it. If the first backup reports `Offsite upload … FAILED: the upload
> did not complete` right after configuring the disk, run `php artisan
> config:clear` (or redeploy) and retry — the command was reading a stale,
> empty disk config.

The upload is verified (the object exists and its size matches the local
archive). If a disk is configured but the upload fails, **the command fails**
(non-zero exit) and says so — you are never told "backup complete" when the
offsite copy did not land — while leaving the local archive intact so you can
retry.

> The backup disk **must not be an attachment disk** (a disk named
> `attachments*`). The orphaned-attachment sweep reconciles those disks and
> would delete your backups as stray files; `wayfindr:backup` refuses such a
> disk.

**Sharing one destination across installs is safe.** Each install stores its
archives under a per-install prefix — both in the bucket and on the local path
(`{backup path}/{prefix}/`) — derived from `APP_KEY`, or set a readable one with
`WAYFINDR_BACKUP_PREFIX`. Retention only ever prunes within that install's own
prefix, so one install's short retention window never erases another's archives,
whether they share a bucket or a host backup directory.

Prefer to keep the archive on the host instead of (or as well as) a bucket? Map
a host path into the `web` service and point `WAYFINDR_BACKUP_PATH` at it, or
`docker compose ... cp web:/app/apps/server/storage/app/backups/. ./local/`.

### Retention

Set `WAYFINDR_BACKUP_RETENTION_DAYS=N` and, after each successful backup,
archives older than N days are pruned on **both** the local path and the remote
disk. It only ever removes files matching the exact
`wayfindr-backup-…​.tar.gz` name (dated by the timestamp in the name), never the
archive just written, and only after a fully successful run — a failed backup
never prunes history. Unset/`0` keeps everything (you prune).

Cadence is yours — schedule `wayfindr:backup` from the host:

```cron
15 3 * * *  cd /opt/wayfindr && docker compose --env-file wayfindr/.env -f wayfindr/compose.yml exec -T web php artisan wayfindr:backup >> /var/log/wayfindr-backup.log 2>&1
```

For a guaranteed-consistent snapshot, back up with writes quiesced (see the
maintenance posture below); a live backup is safe, and restore verifies
attachment integrity either way, but a row whose binary was deleted in the same
instant is only ever a concern on a live backup.

## Protective backups for managed updates

An enrolled managed update takes a fresh protective backup while the helper
holds application writes. Check the original operation with
`sudo wayfindr-updater status --json` while it is active, or supply its UUID to
the [host status command](managed-updater.md#inspect-and-recover-the-same-operation)
to inspect a retained operation. Local custody records that the helper verified
the archive bytes, manifest, source identity, SQL dump and included local
attachments. The archive is held under the root-only operation directory on
the same host. Keep an independent backup and recovery plan for loss of that host.

If an offsite backup disk is configured, protective archives use a separate
`protective/<operation-uuid>` prefix. The upload check verifies that the object
exists and matches the local byte count. A successful restore is a separate
test against the exact archive on a disposable compatible installation.
Keep the original `APP_KEY` and any required `APP_PREVIOUS_KEYS` secured
separately, preserve the latest erasure ledger, and retain access to external
attachment stores. The managed archive does not contain those external
attachment binaries or the original decryption keys.

If a managed update is interrupted, follow the
[same-operation recovery runbook](managed-updater.md#inspect-and-recover-the-same-operation).
Ordinary restore refuses while a managed hold is active, including with
`--force`. Once migration may have run, returning to the old image cannot
reverse schema changes. A [separate restore drill](managed-update-qualification.md#separate-restore-drill)
is how to demonstrate data recovery without touching the original installation.

## Restoring

Restore replaces the database wholesale and puts local attachment binaries back
on the disks their rows expect. An accidental restore is itself a data-loss
event, so it is guarded:

- It **refuses to run against a populated database** unless you pass `--force`.
  The default assumes you are restoring into an empty or freshly provisioned
  install.
- It **warns on a version skew** between the archive and the running image.
- It is the **authoritative attachment-integrity check**: once the dump is
  loaded, it verifies each locally-homed attachment row's binary was in the
  archive and reports any that are missing (dangling), and it names rows whose
  binaries live in an external object store (which it cannot verify from the
  box — keep those buckets reachable).
- It **erases again every contact erased since the archive was taken**, from
  the ledger on the storage volume. See
  [Erasures survive a restore](#erasures-survive-a-restore).

### Restoring from the operator GUI

Operator → Configure backups → **Restore from backup** offers a confirmed in-GUI
restore of a **local** archive (an offsite-only archive is restored with the CLI
above). It lists local archives, shows a read-only preflight (version skew)
before you commit, and gates the action behind typing the instance name
(`APP_NAME`), an acknowledgement, and attesting you have stopped the background
workers (below). The restore then runs on the queue.

Three things to know:

- **Quiesce the site first — the app cannot fully do it.** Before you confirm, run
  `docker compose stop queue scheduler` (leave the `backup-queue` worker running —
  it runs the restore), and make sure no long-running uploads or requests are in
  flight (restore during a quiet window). The restore enters maintenance mode
  automatically — which stops *new* HTTP requests, pauses idle workers, and waits a
  short drain window for short in-flight requests to finish — but maintenance mode
  cannot cut off a request or background job already mid-write, and a queued job
  inside the app cannot stop sibling worker processes. So the confirm step makes
  you attest the site is quiesced, the part the app can't do for you. Restart the
  workers afterward with `docker compose start queue scheduler`.
- **It quiesces the site, then logs everyone out.** The restore puts the app into
  maintenance mode for its duration (visitors and agents get a 503) and, after
  maintenance engages, waits a short drain window (`WAYFINDR_RESTORE_DRAIN_SECONDS`,
  default 5) for in-flight requests to finish before touching the database. Because
  it reloads the whole database and the sessions table is not carried in the
  archive, your browser session also ends. Wait a minute, log back in (with the
  credentials **as they were in the backup**), and read the restore outcome on the
  backup settings page.
- **On a version mismatch, an unverifiable version, or any failure, it stays down
  for you.** The site is brought back up automatically only after a fully clean
  restore. Otherwise it leaves the site in maintenance so an inconsistent or
  incompatible install is never exposed — finish on the server, then
  `php artisan up`, and restart the workers you stopped
  (`docker compose start queue scheduler`). The recorded status spells out which
  case you are in:

  - **Version skew** (both versions known, and they differ) — reconcile schema and
    code: if the backup is **older**, `php artisan migrate --force`; if it is
    **newer**, deploy a matching or newer release.
  - **This install has no release identity** — confirm it runs code compatible
    with the version the archive names, and that the schema is current. Set
    `WAYFINDR_VERSION` (or run the official image, which bakes it in) so future
    restores can verify automatically.
  - **The archive has no release identity** — setting `WAYFINDR_VERSION` now does
    **not** help: the identity is written into the archive's manifest at backup
    time, so an already-taken archive cannot be identified after the fact. If it
    came from a **newer** release, this install has no migrations that would bring
    the schema forward — migrating would do nothing and leave an incompatible
    schema live. Establish which release it came from before lifting maintenance.
    The manifest still carries the commit and the timestamp, which is usually
    enough:

    ```bash
    read -r -p 'Local backup archive path: ' archive
    tar -xzOf "$archive" ./manifest.json
    ```

    Read `wayfindr_commit` (identifies the exact code, even when the version is
    unset) and `created_at` (correlate against your deploy history), then deploy
    code compatible with it.
  - **A failed or part-way restore** — verify the database and attachments, then
    bring the site up or re-run the restore.
- **It needs Redis-backed queue, cache, and maintenance state.** The queued job,
  its status, and the maintenance-mode marker all have to survive the database
  being rebuilt and be visible across processes, so the in-GUI restore is only
  offered when the backup queue, the cache, and the maintenance state are all
  non-database, shared stores. The shipped stack uses Redis for the queue and
  cache; for maintenance it uses the `file` driver, which is cross-process only
  because every app service shares one storage volume — asserted with
  `WAYFINDR_RESTORE_FILE_MAINTENANCE_SHARED=true` (already set in the compose env
  example; **do not** set it where the web and worker do not share storage). A
  `cache`-driver maintenance store on Redis is accepted automatically. A
  database-backed maintenance store would vanish when the schema is replaced and
  let traffic back in mid-restore. When any of these is unsafe, the page points
  you back at `php artisan wayfindr:restore`.

### Maintenance-posture procedure

Restore while the app is quiesced so nothing writes into a database that is
being replaced. The `web` container keeps its public ports, so stopping the
workers is not enough — put the app in maintenance mode too, which 503s every
HTTP request while leaving the `artisan` CLI fully working:

```bash
cd wayfindr    # where compose.yml and .env live

# 1. Maintenance mode (503 to the world) + stop the background writers. The web
#    container stays up so you can still exec artisan.
docker compose --env-file .env exec web php artisan down
docker compose --env-file .env stop queue scheduler

# 2. Restore. Into a fresh install, omit --force; over existing data, it is
#    required and confirms you intend to overwrite.
docker compose --env-file .env exec web \
  php artisan wayfindr:restore /backups/wayfindr-backup-20260722-181500-a1b2c3.tar.gz --force

# 3. If the archive predates a schema change, the command will have warned;
#    bring the schema forward. This also erases again any contacts the restore
#    had to leave until the schema caught up.
docker compose --env-file .env exec web php artisan migrate --force

# 4. Restart the workers and lift maintenance mode.
docker compose --env-file .env start queue scheduler
docker compose --env-file .env exec web php artisan up
```

Behind your own reverse proxy, you can instead stop routing to Wayfindr at the
proxy for the restore window; the point is that no HTTP request reaches a
database mid-swap.

Read the restore summary: **Attachments verified present** is how many local
binaries checked out, **dangling** are rows whose binary is gone, and any
**external object store** line lists rows served from a bucket you must keep
reachable. On a remote-storage install, seeing zero verified and a list of
external disks is correct — the bucket is doing its half.

Restore expects the app's database role to own its schema (the bundled Postgres
service does). The **database load** is applied in a single transaction
(`pg_restore --single-transaction`), so a failure during that phase rolls back
and leaves the database untouched.

That guarantee stops at the database. Attachment binaries are put back *after*
the transaction commits, and that step purges each local attachment disk
wholesale before repopulating it — so a failure in the attachment phase leaves a
committed database beside half-restored disks. Both the command and the operator
console say so when it happens; verify the database **and** the attachment disks
before serving traffic.

### Erasures survive a restore

Erasing a contact on request
([ADR 0026](../decisions/0026-erasing-and-exporting-a-visitor.md)) writes a
small file per erasure to `storage/app/erasure-ledger/` on the storage volume:
internal IDs, the site's public key, a time and the receipt reference, never a
name or any content. Inside the containers that is
`/app/apps/server/storage/app/erasure-ledger`, in the `wayfindr-storage`
volume. Backups do not capture it, so restoring an archive taken before an
erasure cannot roll the record of it back.

**What a restore does with it.** Both the command and the operator console:
1. **Before** replacing the database, stop serving (see below), so no new
   erasure can start mid-restore, then settle any erasure that was
   interrupted. One the old database cannot answer for stays pending until
   the load has succeeded, since a failed load leaves that database live.
   After the load it is kept as done, and its receipt is listed. So is one
   that lands while the restore is getting ready: the load replaces the
   database it committed to. The hourly run leaves a restore alone while it
   is under way.
2. **After** loading the dump, move the visitor ID sequence past every ID the
   ledger names, so no new contact can be given an erased person's ID.
3. **Then** erase again everyone the archive brought back, including
   contacts that were merged into them, and remove their files.

The summary says how many:

```
  Erasures re-applied: 2 contact(s), from 1 of the 14 erasure(s) in the ledger.
```

An archive whose schema **differs from the running code** waits, since erasing
works on the tables this code knows. That is an older archive, which needs its
migrations, or one from a newer release, whose tables this code cannot reach.
The restore then says:

```
  Erasures are re-applied once the restored schema matches this code: after php artisan migrate --force for an older archive, or on the archive's own release for a newer one. Keep the app in maintenance mode until then.
```

For an older archive, step 3 of the procedure above does it. For a newer one,
deploying that release does, because its deploy runs `migrate`. Either way
`migrate` prints an `Erasures re-applied after the restore` line when it has.
The console restore keeps the site in maintenance mode until then.

If erasing again **fails**, the people erased since the archive was taken may
be back. The restore says so, and the command exits non-zero. The next
`migrate` or hourly scheduled run tries again. Fix the cause the message names,
then run `php artisan wayfindr:finish-erasures` yourself and read its output.

**An erasure recorded without its site's key** holds re-application open too.
Those exist only from before this release, for a site purged since. Nothing
can show that the contacts it names are this installation's rather than
another's under the same IDs, so they are not erased on an ID match alone.
The restore names each such receipt. Check the contacts it names, then either:
- if they are this installation's, run
  `php artisan wayfindr:finish-erasures --vouch=<receipt>`, which records the
  restored site's key and erases them;
- if the archive came from another installation, remove
  `<receipt>.json` from the ledger directory.

**Until erasures are re-applied, Wayfindr does not serve them.** From the start
of a restore until its erasures are done, every request except the `/up`
health check gets a 503 saying a restore's erasures are outstanding. That holds
whether or not maintenance mode is on, and whatever a deploy does with it. The
health check still answers, so the container is not restarted on a loop. It
lifts by itself once `migrate`, the scheduled run or your own
`wayfindr:finish-erasures` has re-applied everything.

**Keep the ledger alongside your backups.** A restore onto a **new** storage
volume, such as disaster recovery onto new hardware, has no ledger to read.
It warns:

```
  This storage volume holds no erasure records, so any contact erased after this archive was taken cannot be erased again here. Keep /app/apps/server/storage/app/erasure-ledger alongside your backups.
```

So copy `storage/app/erasure-ledger/` wherever your archives go, and put it
back in place on the new volume **before** restoring. An older copy is still
useful: it covers every erasure up to when it was taken. Set
`WAYFINDR_ERASURE_LEDGER_PATH` to keep the ledger somewhere else on persistent
storage, outside attachment storage: backups copy the attachment disks, a
restore purges them, and the hourly orphan sweep deletes any file there that no
attachment names. So Wayfindr refuses to erase or to restore with the ledger
inside one, and the sweep stops before deleting orphaned files and says why.

If a ledger file is damaged, a restore reports it by name, exits non-zero, and
keeps re-application outstanding. Put the file back from a copy, then run
`php artisan wayfindr:finish-erasures`. The scheduled run also rewrites a
damaged file from its ledger row while the database still has one.

Only `wayfindr:restore` and the operator console re-apply erasures. A dump
loaded by hand re-applies nothing, even with the ledger in place. Keep receipt
references outside Wayfindr, and after such a restore erase those people again.

## Deferred

These are named, valuable, and still out of scope:

- **Archive encryption at rest** — encrypt archives with your own tooling (age,
  gpg) today.
- **Split retention** (different windows for local vs remote) and **count-based
  retention** (keep the newest N).
- **Scheduled backups out of the box** and **point-in-time / WAL recovery.**

See ADR [0009](../decisions/0009-backup-and-restore.md) (backup and restore) and
ADR [0010](../decisions/0010-remote-backup-destinations.md) (offsite mirror and
retention) for the full rationale.
