#!/usr/bin/env bash
# Upgrade the enrolled 0.11.0 helper through the reviewed v1.7.2 distribution.
set -euo pipefail
umask 077
source /root/m01-amd64/release-config.sh
[[ ( $release_span == m15 && $source_tag == v1.6.0 && $target_tag == v1.7.0 ) ||
   ( $release_span == skipped && $source_tag == v1.7.0 ||
      ( $release_span == identity || $release_span == restart || $release_span == long || $release_span == reboot || $release_span == migration || $release_span == m14 || $release_span == stale || $release_span == origin || $release_span == realtime ) && $source_tag == v1.7.1 ) && $target_tag == v1.7.2 ]]
proof=/var/tmp/wayfindr-m01-proof
distribution=/root/wayfindr-target-distribution
expected_bundle=78656c907003d1fd119faf1402b0265c324f09b6f156513a36301ae50ff41c2c
# M15's application target is v1.7.0, while the separately published helper
# distribution is v1.7.2. Keep those release identities distinct.
helper_release_commit=$target_commit
if [[ $release_span == m15 ]]; then helper_release_commit=91d020ec85091bf3269a70feea65f0bd0b625897; fi
[[ ! -e $distribution && -s $proof/enrollment-private.json ]]
install -d -m 0700 "$distribution"
cd "$distribution"
while read -r digest entry; do
  install -d -m 0700 "$(dirname "$entry")"
  curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location --max-time 20 \
    "https://raw.githubusercontent.com/adamgreenwell/wayfindr/$helper_release_commit/$entry" -o "$entry"
  printf '%s  %s\n' "$digest" "$entry" | sha256sum -c - >/dev/null
done <<'DIGESTS'
a5482b90df3e3ecd9a7c46e66522c7c338568fd90b3d54145863abd8dcbd9465  scripts/self-host/install.sh
0fbb264ebd52094b8cfb20866cd7382733b4e0c9775aaa7e52de7b14c7111f01  docker/self-hosting/compose.yml
be3de4a06ceda47480bc49d6e991433b6513f711c462394328df29426c121949  docker/self-hosting/compose.updater.yml
f478f16ab8d42796f10b94abd5531d9dae63b01e9e8a26fa59345c426ca96f25  docker/self-hosting/wayfindr-updater.service
47aab750e3e8b3c22223877b10c50f7ba340f9acafcc0a1f54f0812843cc9dc5  docker/self-hosting/wayfindr-updater.conf
903c0e8ce244cd1e82587bf68d094b4bec978eb7d8d67b0384c2f7c191a6b88a  scripts/self-host/upgrade-updater.py
7838f55360a096dd92e7ff3cfdf66bca821ab57621cf325750a1c3a840c15a5e  scripts/self-host/updater.py
d8c4587b6df0767e79e9b8377e5f92c33039624c704436ff6dc21bad8b441bb9  scripts/self-host/update_protection.py
3f2f1aaa481e6e8ec6c7d4d1670fa41b037590ed1f3bebe9fb1690f7d62dcf3c  scripts/self-host/update_apply.py
8c58600bd97b13221c808d32c86e46280a3aefe409309c8b5c6d6f077b518812  scripts/self-host/update_artifacts.py
50a7f3a68845a63d5716d5338e1a104f065171f034e71b3e7d1d3af1deb92944  scripts/self-host/protection_archive.py
69dccd523c7e8556c7010a3aaccaaae7ab2ca4c1abda7c85d6b2f0cb38c3d3ce  scripts/smoke/managed-update-vm.py
0c254741e3b2f793cfe5978a15dc745fa6045c192f08bf9f85ed920042f7b8c3  scripts/self-host/update_vm_preflight.py
7ca00fcd863172b96a098b11bea6ee896f26d66d3e7f4c8a3a7ff10f729a052a  scripts/self-host/update_vm_evidence.py
DIGESTS

cli="$distribution/scripts/self-host/upgrade-updater.py"
/usr/bin/python3 "$cli" inspect >"$proof/helper-upgrade-inspect-private.json"
jq -e --arg bundle "$expected_bundle" \
  '.schema==1 and .helper_version=="0.11.1" and .protocol==1 and .bundle_sha256==$bundle' \
  "$proof/helper-upgrade-inspect-private.json" >/dev/null
if [[ $release_span == m15 ]]; then
  # The old helper has a completed pre-Start Plan in history. It is not an
  # active apply, and journal.py has already bound its exact readback.
  jq -e '.active_operation==null and .helper_version=="0.11.0" and
         .operation.phase=="blocked" and .operation.checkpoint=="plan_reported" and
         .operation.error=="execution_not_available" and .operation.mutation_started==false' \
    < <(/usr/local/bin/wayfindr-updater status --json) >/dev/null
else
  jq -e '.active_operation==null and .operation==null and .helper_version=="0.11.0"' \
    < <(/usr/local/bin/wayfindr-updater status --json) >/dev/null
fi
/usr/bin/python3 "$cli" upgrade --expected-bundle-sha256="$expected_bundle" \
  >"$proof/helper-upgrade-private.json"
jq -e --arg bundle "$expected_bundle" \
  '.schema==1 and .from_helper_version=="0.11.0" and .helper_version=="0.11.1" and .protocol==1 and .bundle_sha256==$bundle and .preserved==true and .application_changed==false and (.transaction_id|type)=="string"' \
  "$proof/helper-upgrade-private.json" >/dev/null
jq -er .transaction_id "$proof/helper-upgrade-private.json" >"$proof/helper-upgrade-transaction"
jq '{schema,transaction_id,from_helper_version,helper_version,protocol,bundle_sha256,generation,preserved,application_changed}' \
  "$proof/helper-upgrade-private.json" >"$proof/helper-upgrade.json"
systemctl is-active --quiet wayfindr-updater.service
if [[ $release_span == m15 ]]; then
  jq -e '.active_operation==null and .helper_version=="0.11.1" and
         .operation.phase=="blocked" and .operation.checkpoint=="plan_reported" and
         .operation.error=="execution_not_available" and .operation.mutation_started==false' \
    < <(/usr/local/bin/wayfindr-updater status --json) >/dev/null
  python3 - "$proof/helper-upgrade.json" "$proof/m15-upgrade-complete.json" <<'PY'
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

upgrade=json.loads(Path(sys.argv[1]).read_text())
assert upgrade['helper_version']=='0.11.1' and upgrade['preserved'] is True
record={'transaction_id':upgrade['transaction_id'], 'helper_version':'0.11.1',
        'observed_at':datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
fd=os.open(sys.argv[2],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as output:
    output.write(json.dumps(record,sort_keys=True,indent=2)+'\n')
PY
else
  jq -e '.active_operation==null and .operation==null and .helper_version=="0.11.1"' \
    < <(/usr/local/bin/wayfindr-updater status --json) >/dev/null
fi
echo 'Published helper 0.11.0 to 0.11.1 upgrade completed while idle.'
