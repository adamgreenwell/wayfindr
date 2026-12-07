"""The manual M07 workflow can replay only the missing conflict stores."""

import json
from pathlib import Path
import re
import unittest


WORKFLOW = (Path(__file__).resolve().parents[3] / '.github' / 'workflows' /
            'm07-amd64-requests-qualification.yml')


class WorkflowSelectorTests(unittest.TestCase):
    def test_default_and_conflict_dispatches_keep_the_evidence_boundary(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
                         r'      kind:\n        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[all, conflict\]\n'
                         r'        default: all$')
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn('store: [classic, containerd]', workflow)
        self.assertIn('WAYFINDR_M01_AMD64_SPAN: ${{ matrix.kind }}', workflow)
        self.assertIn('m07-amd64-${{ matrix.store }}-${{ matrix.kind }}', workflow)

        expression = re.search(
            r"(?m)^        kind: \$\{\{ fromJSON\(inputs\.kind == 'conflict' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(expression)
        selected = json.loads(expression.group(1))
        default = json.loads(expression.group(2))
        self.assertEqual(selected, ['conflict'])
        self.assertEqual(default, ['duplicate', 'conflict'])
        self.assertEqual(2 * len(selected), 2)
        self.assertEqual(2 * len(default), 4)


if __name__ == '__main__':
    unittest.main()
