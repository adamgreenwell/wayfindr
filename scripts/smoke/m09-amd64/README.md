# AMD64 M09 disposable VM harness

The main-only `m09-amd64-browser-network-qualification.yml` workflow runs one
`browser_network_loss` case per Docker image store. Each case starts a fresh
Ubuntu 24.04 AMD64 KVM source VM with the published `v1.7.0` app and helper.
After an authenticated operator Plan and review, the client durably saves one
Start request identity, writes the request over its TLS connection, and resets
that connection before reading a response. It never retries Start. The helper
must find that exact Start in an active phase before the connection closes,
then show journal progress after the close. A new browser session logs in
and reopens the saved operation using console, status, events, and history
reads. The helper journal must contain one Start, one verified backup, and one
migration intent, with the same operation and executor generation throughout.

The normal M01 source checks then require a completed published target, five
new pinned image roles, configured HTTPS and support, and nine run-keyed
invariants. The source's exact protective archive and private keys are handed
to a second fresh VM. Ordinary restore replays the post-archive erasure and
verifies source-matched invariants, TLS, private WSS, and support; a cold boot
must change the boot ID and preserve serving, all nine checks, private WSS,
and the support loop. Private
handoff contents, credentials, cookies, raw browser responses, and VM disks
stay inside the disposable workflow. Only bounded JSON receipts are uploaded.

The schema-2 case is built from those observations and checked by the local
validator. `report.json` marks it **proposed**: neither AMD64 matrix cell is
accepted until the main-only VM run is independently reviewed and the evidence
PR passes main CI. Browser-session broadcast authorization and the other
matrix cases remain outside this harness.
