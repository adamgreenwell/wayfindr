# M04 Portainer owner helper

Run as root on each fresh AMD64 source and restore guest after
`/opt/wayfindr/compose.yml` and `.env` are prepared with the pinned published
`1.7.1` image and `/root/m04-amd64/owner` says `deployment-platform`:

1. `setup.sh` starts Portainer CE 2.39.0, creates a local Docker Standalone
   endpoint and the Wayfindr stack through the authenticated Portainer API, then
   reads back the active stack and exact stored Compose file. It writes
   `/var/tmp/wayfindr-m04-public/portainer-create.json` only after both reads.
2. If the lab changes `.env` or recreates services outside Portainer while
   configuring S3, run `reconcile.sh` after the last such change and before
   collecting source or restored application evidence. It redeploys through
   Portainer's stack update API and reads back the updated stack. It writes
   `portainer-reconcile.json` only on success.
3. After a cold boot, run `verify-after-boot.sh`. It requires a changed guest
   boot ID, reauthenticates, and reads back the same active Portainer stack and
   exact file. It writes `portainer-boot.json` only on success.

Portainer credentials and the API environment values stay in the guest's
root-only `/var/tmp/wayfindr-m01-proof/portainer-private.json` and process
memory. The public receipts contain only bounded IDs, digests, references and
booleans. The helper pins the Wayfindr image reference and verifies all six
application services resolve to it. It does not by itself establish runtime
health, backup/restore, refusal, or M04 matrix acceptance; the caller must
verify those separately in the guest.

The stack creation and readback calls follow the [Portainer CE 2.39.0 API
reference](https://api-docs.portainer.io/?edition=ce&version=2.39.0).
