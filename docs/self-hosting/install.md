# Self-Hosting Install

Wayfindr self-hosts as a Docker Compose stack: FrankenPHP web server (with
automatic HTTPS), queue worker, scheduler, Reverb websockets, Postgres, and
Redis. Three paths get you there: the one-line installer, Docker Compose by
hand, or Laravel Forge.

Self-hosters control their own visitor data, logs, backups, retention
windows, privacy notices, and deletion/export workflows. Review
[data-responsibility.md](../privacy/data-responsibility.md) before using
Wayfindr with real visitors.

## What you need

- A Linux machine (or VM) with
  [Docker Engine](https://docs.docker.com/engine/install/) and the
  [Compose plugin](https://docs.docker.com/compose/install/linux/) installed.
  Images are published for amd64 and arm64. Before downloading Wayfindr,
  `docker info` must reach the daemon and `docker compose version` must report
  the plugin; having only the `docker` command is not enough.
- **1 GB of RAM** to try it; **2 GB** recommended for real traffic, and add
  ~1.5 GB more if you enable ClamAV attachment scanning.
- A few GB of disk for images, the database, and attachments.
- For automatic HTTPS: a **DNS record** for your support hostname pointing
  at the machine, with ports **80 and 443** free.
- For a local or internal install, none of that — `localhost`, an IP, or a
  `.local`/`.internal` name works, on whatever port you pick.

## Path 1: the one-line installer

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
  | bash -s -- --app-url https://support.example.com
```

Replace `support.example.com` with the hostname your operators will visit. The
installer refuses the example rather than installing something that cannot
serve: a reserved name gets no certificate, so a pasted-as-is run would report
success over a stack that answers nothing.

If `docker info` reports a permissions error, check that `sudo docker info`
and `sudo docker compose version` work. Run the installer with the same
privileges.

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
  | sudo bash -s -- --app-url https://support.example.com
```

This creates a root-owned `./wayfindr` directory. Use `sudo` for later installer
and Docker Compose commands for that installation.

The installer checks Docker, downloads the stack files into `./wayfindr`,
mints application/database/Reverb secrets, starts the services, runs
migrations, waits for health, and prints the `/setup` URL. The first run
downloads the application image, so expect a couple of minutes. FrankenPHP
obtains and renews the TLS certificate automatically. Re-running converges;
secrets are preserved.

The default Docker Compose project name, `wayfindr-self-hosting`, is shared
across install directories. Use a separate Docker host or VM for each managed
installation. To run a second standalone installation on the same Docker host,
prepare it with `--no-start` and set a unique `COMPOSE_PROJECT_NAME` in its
`.env`. Give it unused values for `WAYFINDR_PUBLIC_HTTP_BIND`,
`WAYFINDR_PUBLIC_HTTPS_BIND`, and `WAYFINDR_LOCAL_BIND`, and keep the public
binds consistent with its `APP_URL`. Start it by rerunning the bootstrap command
above with the same `--dir`. Omit `--no-start` on this run. The installer checks
project ownership before starting services.

Without `--ref`, the installer asks GitHub for the latest stable release and
pins both the stack files and official image to it. An unavailable, rate-limited,
or unreadable GitHub API response makes the installer stop instead of guessing;
it is not evidence that no release exists. Choose the latest stable release
tag shown on the
[releases page](https://github.com/adamgreenwell/wayfindr/releases) and pass it
explicitly to bypass discovery:

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
  | bash -s -- --app-url https://support.example.com --ref vX.Y.Z
```

Replace `vX.Y.Z` with the chosen release tag. A release-style `v*` ref pins the
matching image as well as the downloaded stack files; branches and commit SHAs
use the `latest` image and are not a release-artifact install.

The examples deliberately fetch the current **bootstrap installer** from
`main`. `--ref` selects the stack files and image that bootstrap installs; it
does not change the bootstrap file that is already running. This keeps ordinary
installs on current installer fixes while selecting the stack files and image
by the requested release tag. When the release's own tagged installer must be
part of the test, use the same tag in both places and record it in the evidence:

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/vX.Y.Z/scripts/self-host/install.sh \
  | bash -s -- --app-url https://support.example.com --ref vX.Y.Z
```

For an upgrade, `--ref` pins the target but is not an offline bypass: the
preflight still reads the published release history so it can catch required
steps between the running and target versions. If that lookup is unavailable,
retry when GitHub is reachable rather than skipping the safety check.

Applications that include the [read-only update planner](update-plan.md) can
review the latest stable release with `php artisan wayfindr:update-plan` before
starting an upgrade. It reports required work and deployment ownership without
changing files, images, or data.

### Choose how to upgrade

For an **unenrolled installer-managed stack**, use the terminal installer. It
selects the newest stable release, prepares its stack files and image, restarts,
and runs new migrations automatically:

```bash
./wayfindr/install.sh --upgrade
```

The installer leaves new installations unenrolled. On a compatible official
Linux VM, a host administrator can opt in later by following the
[managed updater runbook](managed-updater.md#enroll-an-official-installation).
After enrollment, use **Operator → Updates** and the runbook's host status and
recovery commands. The terminal installer refuses an enrolled installation to
preserve the helper's ownership of the stack.

For Compose you manage yourself, use your own deployment workflow. For Forge,
host PHP, or another deployment or hosting platform, use that platform's
update procedure. These paths do not require helper enrollment.

For an older installation, launch the current bootstrap directly to get the
protected preparation path:

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
  | bash -s -- --upgrade --dir ./wayfindr
```

Replace `./wayfindr` with your install directory. Add `--ref vX.Y.Z` to choose a
specific release. An old saved installer can change files before handing control
to its replacement; the new installer cannot undo that earlier preparation.
An exact official image version must match the selected release ref. A branch
or commit ref with `latest`, or an explicitly selected floating image, gets
reduced guarantees: the installer verifies the image it actually prepared,
without claiming it is the published release named by the ref. Custom image and
explicit local source paths retain their own selection.

The protected path prepares files in a private directory, keeps the selected
target fixed, and runs the release preflight before activating the new stack.
Failed downloads, preparation checks, or published-image pulls leave active
configuration and running containers in place. Your secrets, data volumes, and
certificates are preserved. An old release's installer is kept as a reference;
it does not replace the hardened update controller.

`--upgrade --no-start` prepares and validates the upgrade without activating it.
The command prints where it left the private prepared files. Run the upgrade
again without `--no-start` when ready; that run performs its checks again.

Only one terminal upgrade may run per installation. If a process crashes and
leaves `.upgrade.lock` behind, confirm that the updater has stopped before
removing the lock directory and retrying. A blocked second attempt never removes
another updater's lock.

Before activation, the installer saves recovery copies of the active
configuration and installer and records the previous image. These files contain
secrets and must stay private. They are configuration recovery material, not a
database or attachment backup. Once the restart begins, migrations may already
have run: the installer reports a failure with the recovery location and does
not automatically downgrade the application or restore the database.

An exact published release succeeds only when web, queue, backup-queue, scheduler, and
Reverb run the exact prepared image; the image's baked version, source commit,
and manifest match the published release; and web health and serving checks pass.
The running application's reported version and commit must also agree. A healthy
old container or stale worker cannot satisfy those checks. Custom images retain
their own image selection; the installer verifies their prepared image and
reported identity without claiming official release provenance. The explicit local
source-test path can use an already available local image, but a failed
published-image pull never falls back silently to an old image.

Running behind your own TLS-terminating reverse proxy? Keep the real
`https://` URL and add `--behind-proxy`:

```bash
curl -fsSL https://raw.githubusercontent.com/adamgreenwell/wayfindr/main/scripts/self-host/install.sh \
  | bash -s -- --app-url https://support.example.com --behind-proxy
```

Every port then binds to loopback and your proxy points at the value of
**`WAYFINDR_LOCAL_BIND`** in the generated env file — usually
`127.0.0.1:8000`, but it moves if your own public port would collide with
it, and the installer prints the address to use. Websockets are routed
internally, so that single upstream is enough. URLs, secure cookies, and
browser websockets stay https, and the stack honors your proxy's
`X-Forwarded-*` headers.

### Installing on localhost or an internal network

The URL you give is the URL that serves — including its port. A bare host
works too, and the installer prints the URL it settled on:

```bash
./install.sh --app-url localhost                  # http://localhost
./install.sh --app-url https://localhost:2345     # TLS on 2345
./install.sh --app-url https://wayfindr.local     # TLS on your LAN
```

Loopback hosts (`localhost`, `127.0.0.1`, `::1`) infer `http://` and publish
**only on loopback** — nothing is exposed to your network. Every other host
infers `https://` and publishes on all interfaces, as its URL implies.

No public certificate authority can issue for `localhost`, an IP address, or
a `.local`/`.internal`/`.test` name, so Caddy signs those with its own CA
during install rather than attempting an ACME challenge that could only fail.
That also means they are not restricted to port 443 the way a public
certificate is — any port you name works.

Browsers will warn until that CA root is trusted. The installer prints the
export command when it applies:

```bash
cd ./wayfindr && docker compose -f compose.yml --env-file .env cp web:/data/caddy/pki/authorities/local/root.crt ./wayfindr-local-ca.crt
```

Add `wayfindr-local-ca.crt` to the trust store of each machine that browses
there — on macOS via Keychain Access (System → drag in → Always Trust), on
Debian/Ubuntu by copying it to `/usr/local/share/ca-certificates/` and
running `update-ca-certificates`. The root lives in a Docker volume, so it
survives upgrades and only needs trusting once per client machine.

If you opt into managed updates, verify the configured HTTPS origin from the
Linux host and the application image as well as the browser. Those use separate
trust stores. See [configured-origin trust](managed-updater.md#check-the-configured-https-origin-before-start).

DNS for a `.local` name is still yours to arrange (mDNS or a hosts entry) —
the certificate does not make the name resolve.

## Path 2: Docker Compose by hand

Clone or download the repo, then follow
[docker/self-hosting/README.md](../../docker/self-hosting/README.md):

```bash
scripts/self-host/generate-env.sh --app-url https://support.example.com
$EDITOR docker/self-hosting/.env
docker compose -f docker/self-hosting/compose.yml --env-file docker/self-hosting/.env up -d
```

The stack pulls `ghcr.io/adamgreenwell/wayfindr` by default. To build the
same image from source, add the build overlay:

```bash
docker compose -f docker/self-hosting/compose.yml \
  -f docker/self-hosting/compose.build.yml \
  --env-file docker/self-hosting/.env up -d --build
```

Optional attachment malware scanning is one profile away
(`--profile clamav`); see the stack README.

## Path 3: Laravel Forge

Wayfindr is Laravel-first, and Forge maps cleanly to its runtime pieces.
Use [laravel-forge.md](laravel-forge.md) for the deployment checklist,
deploy script templates, environment values, queue worker, scheduler, and
smoke test. Use [runtime-requirements.md](runtime-requirements.md) when
translating Wayfindr to any other Laravel-capable host — it documents the
generic runtime contract.

## After the stack is up

Visit `/setup` on your `APP_URL` to create the first account owner and
install site from the browser. The setup screen is available until the
database has an account-scoped user, and it reuses interrupted first-run
records so nobody cleans up SQL by hand.

The first owner is also marked as the initial platform operator for
`/operator` instance diagnostics. Platform operator access remains separate
from account roles and does not grant support-data visibility by itself.

Then work through the readiness screens:

- **Mail is the first gate.** The generated env leaves `MAIL_MAILER=log` so
  the stack boots before mail exists — but alert emails and password resets
  go nowhere until you configure a real provider. Use
  [email-delivery.md](email-delivery.md) (SPF/DKIM/DMARC included) and run
  the mail smoke test. Mail arriving the other way — replies becoming
  conversations — is a separate switch that is off until you set it:
  [inbound-mail.md](inbound-mail.md).
- `/operator` flags what the app can inspect
  directly (queues, realtime, scheduler, storage, scanning) and mark
  backups as a manual responsibility. Wayfindr ships `wayfindr:backup` and
  a guarded `wayfindr:restore` for the round trip —
  [backup-restore.md](backup-restore.md) — but scheduling them and copying
  archives offsite is yours to own.
- **Agent copilot is optional.** Leave it unset to keep every workflow manual,
  or configure a hosted, local, or self-hosted provider in the operator console
  and run its synthetic connection test. Review the context and processor
  boundary in [agent-copilot-providers.md](agent-copilot-providers.md) before
  enabling it for real support data.
- **Web push is optional too**, and off until you supply VAPID credentials in
  the operator console. Agents still get every alert in the dashboard without
  it. [web-push.md](web-push.md) covers generating the key pair, why rotating it
  later disconnects every agent, and what a push service can see.
- **Set the dashboard's language and timezone** if English on UTC is not what
  your desk wants. Both live under *Operator console → Language and region*,
  both are defaults an agent can override on their own profile, and neither
  needs a restart — [language-and-region.md](language-and-region.md). Timezone
  is worth setting before anyone reads a report: it decides where a day
  boundary falls, so activity in the offset band lands on the wrong day until
  it matches the desk.
- Before routing real visitor traffic, review
  [MVP Dogfood Readiness](../product/mvp-dogfood-readiness.md).

`/operator` reports which release is running — the official image bakes its
version and commit in, so an install from the one-liner or the published
image answers "what code is this?" with no configuration.

A **source build** derives `<VERSION>-dev` from the repository's `VERSION` file.
That names the lineage but not the build, and two source builds many commits
apart both report it — so anything that compares versions treats a bare `-dev` as
unverifiable, and a **restore cannot confirm an archive matches the install**
(it keeps the site in maintenance for you to check). Pass the commit to pin the
build and make the identity comparable:

```bash
# The commit is passed ONLY from a clean checkout. `git rev-parse HEAD` reports
# the last commit even when the tree has uncommitted edits, but Docker builds the
# edited files — so a dirty build would claim to be a commit it is not, and two
# differently-edited trees would claim to be the same one. A dirty build
# therefore gets no commit and identifies by lineage only (`0.1.0-dev`), which
# version checks correctly treat as unverifiable.
# `git diff` only inspects TRACKED files, so the untracked check matters too: a
# brand-new migration or class is invisible to it but goes straight into the
# build context. `--exclude-standard` honours .gitignore, so vendor/ and friends
# do not count as dirt.
if git diff --quiet && git diff --cached --quiet \
   && [ -z "$(git ls-files --others --exclude-standard)" ]; then
  export WAYFINDR_BUILD_COMMIT="$(git rev-parse HEAD)"
else
  unset WAYFINDR_BUILD_COMMIT
  echo 'Uncommitted or untracked changes — building without a pinned commit identity.'
fi

docker compose \
  -f docker/self-hosting/compose.yml \
  -f docker/self-hosting/compose.build.yml \
  --env-file docker/self-hosting/.env up -d --build
```

`WAYFINDR_BUILD_VERSION` overrides the derived version outright — use it when
building a specific release from source. Setting `WAYFINDR_VERSION` /
`WAYFINDR_COMMIT` in your env file overrides the baked values (including blanking
them), so leave those alone unless you are deploying a custom build. Quote the
version when you file an issue.

## Widget does not appear

First open the site's built-in tester from its settings page. A working tester
proves that Wayfindr can serve and run the widget internally; it does **not**
prove that the copied snippet boots on the external page.

On the target page, copy the generated snippet again without editing it, place
it before the closing `</body>` tag, reload with the browser cache disabled,
and inspect the Console and Network panels. A normal first load makes both of
these requests:

1. `GET <your-Wayfindr-url>/widget.js`
2. `GET <your-Wayfindr-url>/api/widget/appearance?site_public_key=...`

Use the first missing or failing boundary rather than guessing:

- No `widget.js` request means the snippet is not on the rendered page. A
  blocked request usually names mixed-content or `script-src` policy in the
  browser console; an HTTPS page cannot load an HTTP widget.
- A loaded script followed by no appearance request means auto-initialisation
  did not run. Record the release from `/operator`, whether
  `window.Wayfindr` exists in the console, and any console error before changing
  the page. Public `v0.7.0` has a known generated-snippet auto-init defect fixed
  on `main` by [#929](https://github.com/adamgreenwell/wayfindr/pull/929). Its
  built-in tester can work while the copied snippet remains inert; that is not
  external-install proof. Use a later stable release only after its release
  notes include the fix.
- A `422` appearance response means the site public key is missing or invalid;
  a `404` means the key no longer identifies a serving site. Copy the current
  snippet from the intended site's settings instead of repairing a key by hand.
- A browser policy that blocks the appearance request normally names
  `connect-src` or mixed content in the console. Allow the Wayfindr origin for
  browser connections, then reload.
- A successful appearance response with no launcher needs the release, page
  URL, response status, and redacted console output in a bug report. Do not
  paste cookies, visitor data, environment values, or other secrets into a
  public issue. The site public key is browser-visible public configuration
  and can be included when it helps identify the failing request.

Calling `window.Wayfindr.init(...)` manually can separate an auto-init failure
from a broken widget during a disposable diagnostic. Programmatic integration
is supported, but adding the call merely to bypass a generated-snippet failure
changes the path being tested and must not be reported as a successful
copy-paste install. The shorter operator-facing version of this flow lives in
the Wiki's
[Troubleshooting page](https://github.com/adamgreenwell/wayfindr/wiki/Troubleshooting#widget-does-not-appear).

## Where your data lives

Everything durable sits in named Docker volumes under the
`wayfindr-self-hosting` compose project. The two your backups must cover
are `wayfindr-self-hosting_wayfindr-postgres` (the database) and
`wayfindr-self-hosting_wayfindr-storage` (uploaded attachments and logs) —
`docker volume ls` shows them; certificates live in the caddy-data volume
and regenerate if lost. Stopping the stack
(`docker compose ... down`) keeps all data. **Adding `-v` deletes every
volume — database included.** There is no undo.

For a portable, restorable snapshot of the database and local attachments
(rather than a raw volume copy), use `wayfindr:backup` /
`wayfindr:restore` — see [backup-restore.md](backup-restore.md), which also
covers the R2/S3 attachment split and getting archives offsite.
