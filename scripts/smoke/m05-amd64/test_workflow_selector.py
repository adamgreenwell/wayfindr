"""M05 uses the same request sequence in either supported image store."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m05-amd64-failure-qualification.yml'


class M05HarnessTests(unittest.TestCase):
    def test_default_and_single_store_keep_main_guard_and_artifact_identity(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(
            workflow,
            r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
            r'      store:\n        description: [^\n]+\n'
            r'        type: choice\n'
            r'        options: \[both, classic, containerd\]\n'
            r'        default: both$',
        )
        self.assertIn("github.repository == 'adamgreenwell/wayfindr'", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)

        match = re.search(
            r"(?m)^        store: \$\{\{ fromJSON\(inputs\.store == 'classic' && "
            r"'(\[[^']+\])' \|\| inputs\.store == 'containerd' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$",
            workflow,
        )
        self.assertIsNotNone(match)
        classic, containerd, both = (json.loads(value) for value in match.groups())
        self.assertEqual(classic, ['classic'])
        self.assertEqual(containerd, ['containerd'])
        self.assertEqual(both, ['classic', 'containerd'])
        self.assertEqual(len(classic), 1)
        self.assertEqual(len(both), 2)
        self.assertIn('WAYFINDR_M01_AMD64_SPAN: failures', workflow)
        self.assertIn('m05-amd64-${{ matrix.store }}-failures-${{ github.run_id }}-', workflow)

    def test_hosted_report_keeps_m05_cases_pending(self):
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-two-vms.sh').read_text()
        writer = re.search(
            r'(?ms)^python3 - "\$workdir/public/report\.json" [^\n]+ '
            r"<<'PY'\n(.*?)\nPY$",
            runner,
        )
        self.assertIsNotNone(writer)
        cases = (
            ('failures', 'classic', 'classic overlay2', 2),
            ('failures', 'containerd', 'containerd', 2),
            ('m14', 'classic', 'classic overlay2', 2),
            ('disk', 'containerd', 'containerd', 1),
            ('patch', 'classic', 'classic overlay2', None),
        )
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / 'report.json'
            case = Path(directory) / 'case.json'
            case.write_text('{}')
            for span, store, label, proposed in cases:
                with self.subTest(span=span, store=store):
                    docker = json.dumps({'engine': '29.1.3', 'store': label, 'empty': True})
                    result = subprocess.run(
                        [sys.executable, '-c', writer.group(1), str(report), str(case),
                         'source', 'restore', 'handoff-sha', docker, docker, label, store, span],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    value = json.loads(report.read_text())
                    if proposed is None:
                        self.assertEqual(value['managed_update_cases_added'], 1)
                        self.assertNotIn('proposed_matrix_cases', value)
                        self.assertNotIn('evidence_review_pending', value)
                        self.assertTrue(result.stdout.endswith('bounded cases qualified.\n'))
                    else:
                        self.assertEqual(value['managed_update_cases_added'], 0)
                        self.assertEqual(value['proposed_matrix_cases'], proposed)
                        self.assertIs(value['evidence_review_pending'], True)
                        self.assertTrue(result.stdout.endswith('evidence review pending.\n'))

    def test_source_refusals_finish_before_one_quiet_window_and_clean_plan(self):
        faults = Path(__file__).with_name('run-faults.sh').read_text()
        steps = re.findall(r'^run_step ([a-z0-9_]+) (.+)$', faults, re.MULTILINE)
        self.assertEqual([name for name, command in steps if 'm01-patch-operator.py' in command],
                         ['m05_metadata_plan', 'm05_pull_plan', 'm05_pull_start'])
        self.assertEqual([name for name, _ in steps[-3:]],
                         ['m05_source_support', 'm05_source_wss', 'm05_clean_auth_window'])
        self.assertEqual([(name, command) for name, command in steps if command.startswith('sleep ')],
                         [('m05_clean_auth_window', 'sleep 61')])
        runner = (ROOT / 'scripts/smoke/m01-amd64/run-source.sh').read_text()
        self.assertLess(runner.index('source /root/m05-amd64/run-faults.sh'),
                        runner.index('run_step operator_plan '))


if __name__ == '__main__':
    unittest.main()
