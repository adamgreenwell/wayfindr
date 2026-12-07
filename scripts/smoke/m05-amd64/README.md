# AMD64 M05 metadata and pull failures

The main-only workflow exercises the published metadata-refusal and uncached
pull-refusal paths, followed by an ordinary restore on a separate fresh VM.
The default `store: both` dispatch keeps the classic and containerd jobs.
Choosing `store: classic` or `store: containerd` runs only that store on its
own fresh source and restore guests. The artifact name remains store-specific.

The first [AMD64 run](https://github.com/adamgreenwell/wayfindr/actions/runs/47753296186)
produced no public case artifact. A later bounded terminal/capture diagnostic
was merged in [PR #1397](https://github.com/adamgreenwell/wayfindr/pull/1397).
A single-store rerun is diagnostic until its public case, distinct-VM restore,
independent review, evidence PR, and separate merged-main CI all pass. Neither
selection nor a passing job alone adds a matrix cell.

The [containerd rerun](https://github.com/adamgreenwell/wayfindr/actions/runs/47822352484)
on main `213acb1c76fd00d00be5102979aea75ac09f613c` passed metadata refusal,
admitted the uncached pull Start, and observed `failed_safe` with the target
still absent from Docker while the proxy was enabled. It verified source
roles and data after clearing the fault, then stopped on an operation identity
assertion before publishing any case. It adds no matrix cells.

Enabling and clearing the proxy explicitly restart Docker. The published
helper depends on Docker and can come back with a new generation. Its journal
keeps the terminal operation's original executor generation. Capture binds the
pull executor to the live helper while the proxy is present and the target is
still uncached. After clearance it requires the same operation,
target, terminal state, error, revision, and mutation flag and records the
live generation separately. The builder verifies the two refusals with their
own executor generations and requires the clean operation's executor to match
its live helper and the observed generation after proxy clearance. Each
refusal retains the same executor throughout that operation.

The next containerd run on `aca052fe0988efd311d1f07a80f3d503a27fbe0c` passed pull capture and all
source refusal checks. Its clean Plan stopped at
`M01_PLAN_HTTP reauthenticate/429/other` before submission. It produced no
restore evidence or public artifact and adds no matrix cells.
[Workflow run](https://github.com/adamgreenwell/wayfindr/actions/runs/47855047771)

Published v1.7.1 shares a 60-second counter for the authenticated operator's
reauthentication, Plan, and Start requests. The metadata and pull operations
consume six requests against that counter before the clean Plan reaches the
reauthentication route's five-request limit. After the last source refusal
checks, both stores wait 61 seconds before the clean Plan. The normal fresh
password and CSRF proofs, the single clean Plan, and the single clean Start
still run in their usual order.

The next [containerd run](https://github.com/adamgreenwell/wayfindr/actions/runs/47871203601)
on `f2ca17b8` passed the metadata refusal, restoration of the web container's
hosts file, and source checks. The pull Plan then settled at
`blocked/prepare_started/prepare_failed` before the daemon pull fault was
installed. The fixed status does not identify the preparation cause. The job
uploaded no receipts.

On this exact unstarted containerd pull Plan failure, the harness checks the
failed operation, helper 0.11.0 generation, original source roles and image
index, restored live web hosts bytes, and absence of the pull proxy. It runs
one read-only published CLI Plan for v1.7.1 and checks the same state again.
The fixed `M05_PULL_PLAN_PROBE` code describes that later observation. The
original Plan still fails. The diagnostic sends no operator Plan or Start
and leaves the target image cache untouched.

The [classic run](https://github.com/adamgreenwell/wayfindr/actions/runs/47875053845)
on `f2ca17b8` passed metadata capture, the pull Plan, Docker proxy enable,
source role checks, direct uncached pull denial, and the one pull Start. It then
stopped at the released helper's fixed
`recovery_required/apply_started/writer_unverified` state. No case artifact was
uploaded. That code covers several source preflight checks; the public run
cannot locate the failed predicate or establish that Docker restart timing was
the cause.

After the proxy restart, the existing collector verifies the five original app
containers, image IDs, and main processes. The released helper also requires
healthy Postgres and Redis, the complete running writer set, and a web `/up`
response before protection. For classic M05, a bounded read-only gate now
checks those exact installed-helper readers after direct pull denial and before
the one existing Start. It binds the original app IDs and source image, keeps
the proxy installed and target uncached, and waits at most six 20-second
observations with two seconds between routine transient failures. A timed-out
observation stops the run because its nested Docker command may still be
settling. A failed gate reports only a fixed `M05_SOURCE_READINESS` reason.
It creates no evidence receipt and does not replace or relax any published
Start or protection check.

The [containerd run](https://github.com/adamgreenwell/wayfindr/actions/runs/47887912156/job/146869925452)
on `5af2daa2e867e90609083ca95a5fdc7df7628d20` passed both refusal captures,
the uncached-after-Start check, proxy clearance, source support and WSS, and
the 61-second authentication quiet window. The clean operator Plan then
settled at `blocked/prepare_started/prepare_failed`. It reached neither clean
Start nor restore and uploaded no artifact. The helper's fixed code does not
identify the preparation cause or establish that GitHub rate limiting occurred.

Before its one clean Plan, the containerd lane checks anonymous GitHub core
budget from the exact published source web container against the v1.7.1
release API URL. This follows both faults, the retained pull and source
proofs, and the existing authentication quiet window. The gate requires the
v1.7.0 source and v1.7.1 target, helper 0.11.0, the unchanged retained pull
operation and post-clear generation with no active operation, all five source
containers, the web hosts restoration, the absent Docker fault proxy, and the
removed scoped harness token. It rechecks custody during the gate.

The metadata fault clearance compares the saved and restored hosts files
byte for byte. After the two Docker restarts, the clean gate requires all live
hosts bytes to match except the IPv4 field in the default container hostname
record Docker manages. Even with identical hosts bytes, that address must
match the running source web container on the default Compose network. The
gate rechecks the live address, network ID, and file digest and rejects any
`api.github.com` mapping.
[Pinned Docker hosts-file generation](https://github.com/moby/moby/blob/docker-v29.1.3/daemon/libnetwork/sandbox_dns_unix.go#L107-L161)

The probe uses M07's strict anonymous core header validation with a reserve
of 44, at most two requests, and at most one verified reset wait of 65 minutes.
Fixed `M05_CLEAN_METADATA_BUDGET` results leave the guest. On custody failure,
`M05_CLEAN_METADATA_CONTEXT` reports the checked stage and the observation
phase (`initial`, `before_probe`, or `after_probe`). The published planner
fetches and verifies its own metadata and the harness submits the existing
single authenticated clean Plan and Start. The gate adds no qualification
receipt or matrix cell.

The [containerd run on `2818b2cb`](https://github.com/adamgreenwell/wayfindr/actions/runs/47934095734/job/147029994213)
passed both refusal captures, proxy clearance, source support and WSS, and
the quiet window. The clean metadata gate stopped with the generic
`context_unverified` result before the clean Plan could run. The run produced
zero public artifacts and contributes zero cases.

The [diagnostic run on `20a53b2c`](https://github.com/adamgreenwell/wayfindr/actions/runs/47939824711/job/147050121536)
passed the same earlier stages, then reported `initial web_hosts`. The clean
Plan and ordinary restore were still pending when the run ended. The diagnostic
identifies the live hosts check and preserves the private file contents.
