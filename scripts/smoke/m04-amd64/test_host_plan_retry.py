"""Exercise the real host-PHP Plan gate with bounded external command stubs."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).with_name('host-php') / 'run-source.sh'
FUNCTIONS = 'step() {' + SOURCE.read_text().split('step() {', 1)[1].split(
    '\nordinary_backup() {', 1
)[0]
COMMIT = 'a' * 40
GUIDANCE = ('Use your host deployment command to update source, dependencies, '
            'assets, migrations, caches, and services.')


class HostPlanRetryTests(unittest.TestCase):
    def run_case(self, mode, probe_result='pass'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = root / 'app'
            app.mkdir()
            proof = root / 'proof'
            (proof / 'logs').mkdir(parents=True)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            blocked = root / 'blocked.json'
            blocked.write_text(json.dumps({
                'schema': 1, 'status': 'blocked',
                'source': {'runtime_version': '1.7.1', 'runtime_commit': COMMIT,
                           'runtime_profile': 'host'},
                'target': {'tag': 'v1.7.2'},
                'installation': {
                    'ownership': 'host-php', 'runtime_profile': 'host',
                    'enrolled': False, 'managed_update_eligible': False,
                    'managed_blockers': ['ownership_not_installer_managed',
                                         'runtime_profile_not_image'],
                },
                'managed': {'execution_available': False},
                'manual': {'guidance': GUIDANCE, 'helper_required': False,
                           'new_backup_setup_required': False},
            }) + '\n')
            runuser = bin_dir / 'runuser'
            runuser.write_text(
                '#!/bin/bash\nset -euo pipefail\n'
                'printf "plan %s\\n" "$*" >> "$CALL_LOG"\n'
                'count=0\n'
                'if [[ -s $COUNT_FILE ]]; then count=$(cat "$COUNT_FILE"); fi\n'
                'count=$((count+1))\n'
                'printf "%s\\n" "$count" > "$COUNT_FILE"\n'
                'case "$PLAN_MODE:$count" in\n'
                '  healthy:1|rate_then_blocked:2) cat "$BLOCKED"; exit 78 ;;\n'
                '  bad_contract:1) printf \'{"schema":1,"status":"blocked"}\\n\'; exit 78 ;;\n'
                '  rate_then_blocked:1|rate_twice:1|rate_twice:2|probe_failure:1)\n'
                '    printf \'{"schema":1,"status":"failed","reason":"metadata_rate_limited"}\\n\'; exit 1 ;;\n'
                '  wrong_reason:1)\n'
                '    printf \'{"schema":1,"status":"failed","reason":"metadata_unavailable"}\\n\'; exit 1 ;;\n'
                '  wrong_schema:1)\n'
                '    printf \'{"schema":0,"status":"failed","reason":"metadata_rate_limited"}\\n\'; exit 1 ;;\n'
                '  bad_json:1) printf "private-body\\n"; exit 78 ;;\n'
                '  private_reason:1)\n'
                '    printf \'{"schema":1,"status":"failed","reason":"private-reason"}\\n\'; exit 1 ;;\n'
                'esac\nexit 99\n'
            )
            runuser.chmod(0o755)
            python = bin_dir / 'python3'
            python.write_text(
                '#!/bin/bash\nset -euo pipefail\n'
                'if [[ $1 == /root/m04-amd64/host-plan-diagnostics.py ]]; then\n'
                '  shift; exec "$REAL_PYTHON" "$HOST_DIAGNOSTICS" "$@"\n'
                'fi\n'
                'printf "probe %s\\n" "$*" >> "$CALL_LOG"\n'
                '[[ $* == "/root/m04-amd64/metadata-reset.py --host-php" ]] || exit 97\n'
                'printf "%s\\n" "M04_METADATA_WAIT reset_unverified private-probe-detail" >&2\n'
                'if [[ $PROBE_RESULT == pass ]]; then\n'
                '  printf "%s\\n" "M04_METADATA_WAIT budget_available" "M04_METADATA_WAIT retry_permitted" >&2\n'
                'else\n'
                '  printf "%s\\n" "M04_METADATA_WAIT reset_unverified" >&2\n'
                '  exit 1\n'
                'fi\n'
            )
            python.chmod(0o755)
            declarations = (
                f'HOST_APP={shlex.quote(str(app))}\n'
                f'HOST_PROOF={shlex.quote(str(proof))}\n'
                f'HOST_COMMIT={COMMIT}\n'
            )
            script = (
                'set -euo pipefail\n' + declarations + FUNCTIONS
                + '\nstep plan_cli cli_plan\n'
                + 'step bounded_receipt touch "$HOST_PROOF/public-receipt.json"\n'
            )
            env = dict(os.environ, PATH=f'{bin_dir}:{os.environ["PATH"]}',
                       CALL_LOG=str(root / 'calls'), COUNT_FILE=str(root / 'count'),
                       BLOCKED=str(blocked), PLAN_MODE=mode, PROBE_RESULT=probe_result,
                       HOST_DIAGNOSTICS=str(SOURCE.parents[1] / 'host-plan-diagnostics.py'),
                       REAL_PYTHON=sys.executable)
            result = subprocess.run(['bash', '-c', script], capture_output=True,
                                    text=True, env=env, check=False)
            calls = (root / 'calls').read_text().splitlines()
            receipt = proof / 'public-receipt.json'
            source_plan = proof / 'source-plan.json'
            return result, calls, receipt.exists(), source_plan.exists()

    def test_healthy_plan_makes_no_probe_and_reaches_receipt(self):
        result, calls, receipt, source_plan = self.run_case('healthy')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0].startswith('plan -u www-data -- php8.4 artisan '
                                            'wayfindr:update-plan --ref=v1.7.2 --json'))
        self.assertTrue(receipt)
        self.assertTrue(source_plan)

    def test_explicit_rate_limit_probes_once_then_requires_fresh_blocked_plan(self):
        result, calls, receipt, source_plan = self.run_case('rate_then_blocked')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(calls), 3)
        self.assertTrue(calls[0].startswith('plan '))
        self.assertEqual(calls[1], 'probe /root/m04-amd64/metadata-reset.py --host-php')
        self.assertEqual(calls[2], calls[0])
        self.assertNotIn('M04_HOST_PLAN_QUOTA', result.stderr)
        self.assertNotIn('M04_METADATA_WAIT', result.stderr)
        self.assertTrue(receipt)
        self.assertTrue(source_plan)

    def test_second_limit_or_failed_probe_cannot_reach_receipt(self):
        for mode in ('rate_twice', 'probe_failure'):
            with self.subTest(mode=mode):
                result, calls, receipt, source_plan = self.run_case(
                    mode, 'fail' if mode == 'probe_failure' else 'pass')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(sum(call.startswith('probe ') for call in calls), 1)
                self.assertEqual(sum(call.startswith('plan ') for call in calls),
                                 1 if mode == 'probe_failure' else 2)
                self.assertIn('M04_HOST_PLAN_QUOTA metadata_rate_limited', result.stderr)
                self.assertIn('M04_METADATA_WAIT reset_unverified' if mode == 'probe_failure'
                              else 'M04_METADATA_WAIT retry_permitted', result.stderr)
                self.assertNotIn('private-probe-detail', result.stderr)
                self.assertFalse(receipt)
                self.assertFalse(source_plan)

    def test_other_failure_or_invalid_contract_cannot_reach_receipt(self):
        for mode, expected in {
                'wrong_reason': 'stage=command_exit exit=1 status=failed reason=metadata_unavailable',
                'wrong_schema': 'stage=command_exit exit=1 status=unknown reason=none',
                'bad_contract': 'stage=blocked_contract exit=78 status=blocked reason=none',
                'bad_json': 'stage=receipt_shape exit=78 status=unknown reason=none',
                'private_reason': 'stage=command_exit exit=1 status=failed reason=other',
        }.items():
            with self.subTest(mode=mode):
                result, calls, receipt, source_plan = self.run_case(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(len(calls), 1)
                self.assertTrue(calls[0].startswith('plan '))
                self.assertNotIn('M04_HOST_PLAN_QUOTA', result.stderr)
                self.assertIn('M04_HOST_PLAN_DIAG ' + expected, result.stderr)
                self.assertNotIn('private-body', result.stderr)
                self.assertNotIn('private-reason', result.stderr)
                self.assertFalse(receipt)
                self.assertFalse(source_plan)


if __name__ == '__main__':
    unittest.main()
