# AMD64 host PHP owner guest drill

These scripts run as root only inside separate fresh Ubuntu 24.04 AMD64 KVM
guests. They build public `v1.7.1` source at its verified commit, use PHP-FPM
8.4, PostgreSQL, Redis and Caddy, and never install Docker. The ordinary backup
uses separate attachment and backup S3 services. The private source handoff
carries keys, the backup archive, S3 data, the erasure ledger and Caddy custody.

The top-level runner copies this directory to `/root/m04-amd64/host-php` and
copies the five `m01-*.php` fixture scripts to `/root/m01-amd64`. It invokes
`run-source.sh` on the source guest and transfers
`/var/tmp/wayfindr-m04-handoff.tar.gz` and its `.sha256` file to the same paths
on the restore guest. It invokes `run-restore.sh`, cold boots that guest, then
invokes `verify-after-boot.sh`. Only after each script succeeds may it copy
`/var/tmp/wayfindr-m04-public/source.json` and `restore.json` into the bounded
receipt set. Logs, cookies, credentials, raw fixture state, and the handoff stay
private.

Each guest stages only public PHP fixture scripts in the root-owned,
world-readable `/usr/local/share/wayfindr-m04-fixture`. The restore guest reads
the same files after its cold boot; `/tmp` can be cleared without losing the
verifier. Keys, archives, and raw fixture state remain in private paths.

`source.json` has the same `source`, `owner_proof`, `plan`, `backup`, and `stages`
shape as the Docker owner projection. `restore.json` has the same `owner_proof`,
`restore`, `stage`, and boot ID shape. Host PHP has `public_host_source`, exact
`1.7.1`, `runtime_profile=host`, and `private_wss_verified=null`; the builder
uses the independently verified published source/target chains from the Docker
owners for the surrounding M04 case.

The published read-only CLI may report `blocked` with exit 78 or
`update_available` with exit 0 for this host. The source receipt preserves
whichever exact pair occurred. Both require managed execution to be disabled,
the host ownership blockers and manual guidance to match, and an authenticated
operator request to refuse managed execution with 503.

The scripts do not produce an accepted matrix cell by themselves. They need
the top-level KVM run, independent public chain evidence, schema-2 validation,
and the remaining three owner pairs. No source or restore VM run was performed
while authoring these scripts.
