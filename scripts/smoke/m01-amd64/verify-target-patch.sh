#!/bin/bash
set -euo pipefail
umask 077

proof=/var/tmp/wayfindr-m01-proof
op=$(cat /var/tmp/wayfindr-m01-proof/operator/operation-id.txt)
index=sha256:7c9a2ded545981b0ec99377cb4ee24799212482c4f22045ccde4b539663643d1
platform=sha256:601920d48a7eec7d16deca16ccaa8c994afcc686f6eef9c334801ba33e574213
config=sha256:92acf6f4f4cc91c204c53d0f3a9201a8b7ee8d07af6578f0e0e1d68cabfd7590
ref=ghcr.io/adamgreenwell/wayfindr:1.7.1@${index}
app_url="https://$(cat "$proof/guest-ip"):8443"
cd /opt/wayfindr

store=$(cat /root/m01-amd64/store)
docker info --format '{{json .}}' | python3 -c 'import json,sys; info=json.load(sys.stdin); status=dict(info["DriverStatus"] or ()); store=sys.argv[1]; assert (info["Driver"]=="overlay2" and "driver-type" not in status) if store=="classic" else status.get("driver-type")=="io.containerd.snapshotter.v1"' "$store"
jq -e --arg ref "$ref" '.services | [.web,.queue,."backup-queue",.scheduler,.reverb] | all(.[]; .image==$ref)' compose.updater.yml >/dev/null
docker image inspect "$ref" | jq -e --arg index "$index" --arg config "$config" --arg store "$store" --arg revision c47a3d6f342d4ba98c11b1e7353942320b45f0ec '.[0] | select(.Id==(if $store=="classic" then $config else $index end) and .Architecture=="amd64" and .Os=="linux" and .Config.Labels["org.opencontainers.image.revision"]==$revision and (.RepoDigests | index("ghcr.io/adamgreenwell/wayfindr@"+$index)))' >/dev/null
/usr/local/bin/wayfindr-updater status --operation "$op" --json >"$proof/target-helper-status-private.json"
jq -e --arg op "$op" --arg index "$index" --arg platform "$platform" --arg config "$config" '.active_operation==null and .operation.operation_id==$op and .operation.phase=="succeeded" and .operation.checkpoint=="serving_verified" and .operation.protection.phase=="retained" and .operation.protection.custody_verified and .operation.protection.external_attachment_disks==1 and .operation.protection.local_attachment_disks==1 and .operation.apply.index_digest==$index and .operation.apply.platform_manifest_digest==$platform and .operation.apply.config_digest==$config and .operation.apply.migration_started and .operation.apply.migration_verified and .operation.apply.services_verified and .operation.apply.origin_verified and .operation.apply.configuration_committed and .operation.apply.phase=="verified"' "$proof/target-helper-status-private.json" >/dev/null
archive_sha=$(jq -er '.operation.protection.archive_sha256' "$proof/target-helper-status-private.json")
archive="/var/lib/wayfindr-updater/protection/$op/archive.tar.gz"
printf '%s  %s\n' "$archive_sha" "$archive" | sha256sum -c - >/dev/null
[[ $(stat -c %s "$archive") == $(jq -er '.operation.protection.archive_bytes' "$proof/target-helper-status-private.json") ]]
curl --noproxy '*' --fail --silent --show-error --max-time 15 --output /dev/null "$app_url/up"
/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/nonexistent PYTHONDONTWRITEBYTECODE=1 \
    /usr/bin/python3 - "$app_url" "$(jq -er .local_image_id "$proof/target-image.json")" <<'PY'
import json,sys
sys.path.insert(0, '/usr/local/lib/wayfindr-updater')
import update_apply,updater
app_url,local_image_id=sys.argv[1:]
cfg=updater.Configuration.load()
engine=update_apply.Engine(cfg,updater,updater.STATE_DIR)
ids=engine.base.service_ids()
assert len(ids)==5 and len(set(ids.values()))==5
for container in ids.values():
    record=engine.base.inspect(container)
    assert record['image']==local_image_id and record['state']['Running'] is True
engine.base.writers(set(ids.values()) | engine.base.dependencies())
identity=engine.base.image_source(local_image_id)
assert identity=={'version':'1.7.1','commit':'c47a3d6f342d4ba98c11b1e7353942320b45f0ec'}
assert engine.origin(ids['web'])==app_url
keys=engine.base.effective_keys(ids['web'])
update_apply.origin_proof(app_url,keys,None,identity,False,updater)
print(json.dumps({'canonical_target_roles':len(ids),'distinct_service_ids':True,'fresh_signed_origin_proof':True,'normal_guest_trust':True,'source':identity,'helper_version':updater.VERSION,'helper_protocol':updater.PROTOCOL},sort_keys=True))
PY
echo "Pinned AMD64/$store target, retained archive, migrations, five live roles and signed origin verified."
