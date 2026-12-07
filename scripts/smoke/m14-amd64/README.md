# AMD64 M14 authorization and protocol qualification

The main-only workflow proposes `authorization` and `protocol_boundary` cells
on each AMD64 Docker image store. Each job creates a fresh published v1.7.1
source VM and a separate, unenrolled restore VM, upgrades the enrolled helper
through the published v1.7.2 distribution to 0.11.1, and reviews the
published v1.7.2 target.

Before the only allowed Start, the source exercises actual operator HTTP
sessions: unauthenticated and expired proof, wrong password, CSRF, revoked
operator role, required MFA, stale plan, request identity conflict, and
forbidden Plan/Start fields. The helper's real Unix socket refuses unsupported
protocol and installation identity, expired/malformed/replayed nonces, wrong
credential/MAC/peer UID, client-UID root action, and forbidden command/path/image
fields. The full pre-Start operation, five source roles, nine synthetic
invariants, HTTPS, private WSS, support flow, and user-session channel
authorization remain unchanged through the refusals. The browser auth check
uses an actual conversation created under a second synthetic account before
the baseline snapshot; the operator's session must authorize its own channel
and refuse that existing cross-account channel before and after the update.

One authenticated Start then updates to published v1.7.2. A separate VM
restores the exact retained source archive without force, checks remote bytes
and erasure replay, and verifies source service, support, WSS, and a changed
boot ID after a cold reboot. The uploaded receipts contain fixed refusal codes,
body hashes, and bounded state only. The live HTTP refusals must have bounded
response envelopes and pass a private-detail scan before redaction is claimed.
Credentials, cookies, raw HTTP bodies,
HMAC frames, and the archive remain inside the disposable run.

The shared M03 Caddy restore path is repaired. The first AMD64 two-store
[run](https://github.com/adamgreenwell/wayfindr/actions/runs/47723856608)
stopped at `m14_http_pre_plan` in both stores without public artifacts or
countable cells. On a failed pre-Plan refusal, the guest now exports only a
fixed case/check label and expected versus actual HTTP status category; raw
responses and tracebacks stay on the disposable VM. A rerun must identify the
failure before any refusal contract is changed. Neither proposed cell is
accepted from local tests or a job exit alone; review the schema-2 report and
separate main CI before changing the matrix count.

After the console body bound was raised, the next two-store
[run](https://github.com/adamgreenwell/wayfindr/actions/runs/47769725126)
passed the pre-Plan checks but stopped at `m14_http_refusals` in both stores.
Its `unknown` job label does not identify the failed post-Plan assertion:
that step previously exported no fixed M14 marker. The post-Plan step now
exports the same bounded failure label, including its fixed case and HTTP
status category when available. Both cells remain uncounted until a new run
provides the full public receipts and restore evidence.

The next classic-only [run](https://github.com/adamgreenwell/wayfindr/actions/runs/47783795118)
passed the pre-Plan refusals and Plan, then the first post-Plan reauthentication
received HTTP 429 before any case or restore artifact. The M14 harness now
lets the shared one-minute operator throttle window expire before that proof
and again after its initial Start/Plan refusals. It still sends each refusal
once, makes only one authenticated Start, and retains the separate natural
reauthentication expiry check. The failed run adds no matrix cell.

A fresh classic-only [run](https://github.com/adamgreenwell/wayfindr/actions/runs/47792640997)
on `f1a4412930c04efd2793e6b80dbfd3c0d6979c0c` passed pre-Plan HTTP and
observer adoption, then the operator Plan settled at
`blocked/prepare_started/prepare_failed` before the post-Plan pacing. The
private Plan failure contained no public reason or artifact. On that exact
unstarted terminal failure, the classic guest now checks operation and source
custody around one read-only published CLI Plan and emits an allowlisted
`M14_PLAN_PROBE` result. The full CLI response remains guest-local. This does
not resubmit the operator Plan or Start, and the failed run adds no matrix cell.

The next [containerd run](https://github.com/adamgreenwell/wayfindr/actions/runs/47823513411)
on `213acb1c76fd00d00be5102979aea75ac09f613c` passed Plan and received the
expected 403 for the revoked operator role. Its bounded marker identified a
body audit failure, and the job produced no public artifact or cell. The
published role middleware aborts without a message. The production JSON
handler in the pinned Laravel 13.44.1 renders that 403 with one empty `message`
field. The harness accepts this exact shape for the wrong-role 403 while
still requiring JSON, the body bound, redaction, and `Cache-Control: no-store`.
The same exact envelope is accepted only after the separate foreign-channel
request returns 403, because the published broadcaster raises its access-denied
exception without a message. The failed run did not reach the channel probe.

The next containerd-only [run](https://github.com/adamgreenwell/wayfindr/actions/runs/47851618066)
on `b964b8e647ac3ef52208aeeae642da48a3f69cda` passed the pre-Plan HTTP
checks and observer adoption, then Plan returned
`blocked/prepare_started/prepare_failed`. The workflow stopped before the
post-Plan HTTP checks, Start, and restore, with no public artifact or matrix
cell. Both stores now use the same guarded classifier on an exact unstarted
terminal preparation failure. It verifies the published source image's local
ID (classic config digest or containerd index digest), operation custody, and
unchanged serving roles around one read-only published CLI Plan. The bounded
code describes that separate observation. The harness then returns the
original operator Plan failure.
