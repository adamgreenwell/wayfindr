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

The workflow is **undispatched** until the shared M03 Caddy restore path is
repaired. Neither proposed cell is accepted from local tests or a job exit
alone; review the schema-2 report and separate main CI before changing the
matrix count.
