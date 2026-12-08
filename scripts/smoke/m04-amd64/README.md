# AMD64 M04 unsupported ownership probe

Dispatch `.github/workflows/m04-amd64-ownership-qualification.yml` from
`main` after the harness PR has merged. The workflow runs six Docker owner
pairs (manual Compose, clean source build, Portainer; each on classic and
containerd) and one Docker-free host PHP pair. Each pair uses a fresh Ubuntu
24.04 AMD64 KVM source VM and a separate fresh restore VM. The host PHP pair
is shared between the two store-specific reports. A failed or missing pair
prevents both reports from being assembled.

The default `lane: all` runs all seven pairs and assembles both reports after
their jobs succeed. Use `lane: host-php` for the host PHP pair with the same
source, independent restore, and cold-boot checks. This mode skips the Docker
matrix and case assembly. It uploads any bounded host receipts under a separate
diagnostic artifact name and adds no matrix cell.

The runner transfers the ordinary backup handoff through its private temp
directory and uploads only `public/*.json`. Guest logs, passwords, cookies,
the backup archive, application keys, Portainer credentials, and remote S3
objects stay in the disposable run. The builder requires every owner receipt,
distinct VM identities, changed restore boot IDs, the exact published
v1.7.1/v1.7.2 AMD64 OCI chain, read-only Plans and authenticated operator
refusals, ordinary backup and restore, and four-stage run-keyed fixture
invariants. It then invokes the
schema-2 validator. Its only expected issues are the still-open full-matrix
limitations, so these outputs are **local M04 cases**, not a release-wide
qualification.

The clean source build carries `1.7.1-dev` plus a separately checked baked
public commit. Its ordinary restore warns that a development version cannot
establish release identity; the receipt keeps
`release_identity_verified=false`. No target image is applied by an
unsupported owner.

The published CLI planner queries public GitHub metadata without credentials.
If its first read-only Plan reports `metadata_rate_limited`, the harness probes
the fixed release API URL from inside the unchanged web container for Docker
owners, or as `www-data` on the host-PHP guest. A verified
budget with at least three requests remaining permits an immediate fresh Plan.
An exhausted or nearly exhausted core budget waits for a reset within 65
minutes; a 429 uses a bounded numeric `Retry-After`. An unknown budget or
second limit response still fails. Both real owner
refusals, before/after host custody, and the absence of updater paths remain
mandatory; the probe cannot substitute for a CLI refusal.

After a successful workflow, review each job log and bounded receipt against
the actual run, independently confirm restore and cold-boot behavior, then
commit the verified evidence and update the matrix in a separate change. No
matrix cell is accepted by this harness PR.

The [earlier seven-owner run](https://github.com/adamgreenwell/wayfindr/actions/runs/47744180763)
passed the host-PHP ordinary restore and preboot checks, then failed its
`restored_data` observation after a cold boot. Its public artifact retained
only the source receipt, so the cause is unknown and neither M04 cell counts.
The harness projects one fixed `M04_HOST_OBSERVE_REASON` from the already-run
postboot read-only observation. A valid failed fixture reply may identify only
an allowlisted check; other failures identify only their fixed observation
phase. Raw fixture output and the full log remain inside the disposable guest.
The diagnostic does not retry the observation or change the original failure.

In [run 47824713946](https://github.com/adamgreenwell/wayfindr/actions/runs/47824713946)
on main `213acb1c76fd00d00be5102979aea75ac09f613c`, external Docker/containerd,
deployment platform/classic, and source build/containerd stopped at the
read-only CLI refusal with `metadata_rate_limited` and `reset_unverified`.
Host PHP failed at `plan_cli` before restore or cold boot. Its public output
does not identify the Plan refusal cause. None of those lanes published a
complete owner pair.

The reset probe accepts the status line that curl builds for HTTP/2, including
a trailing separator with an empty reason phrase. The previous parser rejected
that form even with otherwise valid rate headers. The failed jobs did not
export response headers, so the public record cannot identify the exact reason
each probe failed. That change added fixed host Plan quota and reset codes.
The existing Plan retry and wait limits still apply.

The host PHP job in the [following run](https://github.com/adamgreenwell/wayfindr/actions/runs/47841553358)
on main `376d2c5ffbb4e8098d7147b4684194aac8128423` stopped at `plan_cli`
before source evidence or restore. It emitted neither the recognized quota
outcome nor a budget probe marker. The earlier run reached restore with the
same host PHP Plan assertion, and the new failure does not show which CLI or
receipt check failed. At that commit, the host Plan gate required exit 78 and
the full blocked owner receipt. On failure, diagnostics report fixed exit,
status and reason categories. They read the existing private CLI result
without making any additional requests or retries.

The [host-only diagnostic run](https://github.com/adamgreenwell/wayfindr/actions/runs/47851810000/job/146742188279)
on exact main `b964b8e647ac3ef52208aeeae642da48a3f69cda` reported
`M04_HOST_PLAN_DIAG stage=command_exit exit=0 status=update_available reason=none`.
It stopped before the authenticated operator refusal, ordinary backup, restore
and cold boot, and uploaded no bounded pair. Published v1.7.1 reports Plan
status separately from managed execution eligibility. The host gate now
accepts only the observed `blocked`/78 and `update_available`/0 pairs, while
requiring the exact source and target, host ownership, disabled managed
execution, owner blockers, and manual guidance. The source receipt, private
handoff and case carry the actual CLI status and exit; the authenticated
503 `installation_ineligible` refusal and every restore check still have to
pass. Other owner Plan contracts are unchanged. This correction produces no
accepted case or matrix count by itself.
