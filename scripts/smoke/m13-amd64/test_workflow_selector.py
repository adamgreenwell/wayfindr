"""The manual M13 workflow dispatches only the selected fault matrix."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m13-amd64-recovery-qualification.yml'


class WorkflowSelectorTests(unittest.TestCase):
    def test_default_and_stale_only_dispatches_keep_main_guard(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
                         r'      fault:\n        description: [^\n]+\n'
                         r'        type: choice\n        options: \[all, stale\]\n'
                         r'        default: all$')
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn('store: [classic, containerd]', workflow)

        expression = re.search(
            r"(?m)^        fault: \$\{\{ fromJSON\(inputs\.fault == 'stale' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(expression)
        selected = json.loads(expression.group(1))
        default = json.loads(expression.group(2))
        self.assertEqual(selected, ['stale'])
        self.assertEqual(default, ['stale', 'origin', 'realtime'])
        self.assertEqual(2 * len(selected), 2)
        self.assertEqual(2 * len(default), 6)


if __name__ == '__main__':
    unittest.main()
