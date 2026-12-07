"""The manual AMD64 M15 workflow can rerun only a missing image store."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m15-amd64-compatible-helper-qualification.yml'


class WorkflowSelectorTests(unittest.TestCase):
    def test_default_both_and_individual_store_dispatches(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
                         r'      store:\n        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[both, classic, containerd\]\n'
                         r'        default: both$')
        expression = re.search(
            r"(?m)^        store: \$\{\{ fromJSON\(inputs\.store == 'classic' && "
            r"'(\[[^']+\])' \|\| inputs\.store == 'containerd' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(expression)
        classic, containerd, default = (json.loads(value) for value in expression.groups())
        self.assertEqual(classic, ['classic'])
        self.assertEqual(containerd, ['containerd'])
        self.assertEqual(default, ['classic', 'containerd'])

        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn('WAYFINDR_M01_AMD64_STORE: ${{ matrix.store }}', workflow)
        self.assertIn('run: bash scripts/smoke/m01-amd64/run-two-vms.sh', workflow)
        self.assertIn('name: m15-amd64-${{ matrix.store }}-', workflow)
        self.assertIn('if: ${{ always() }}', workflow)


if __name__ == '__main__':
    unittest.main()
