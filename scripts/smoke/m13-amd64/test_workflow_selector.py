"""The manual M13 workflow dispatches only the selected store and fault matrix."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m13-amd64-recovery-qualification.yml'


class WorkflowSelectorTests(unittest.TestCase):
    def test_selected_store_and_fault_keep_default_matrix_and_main_guard(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
                         r'      store:\n        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[both, classic, containerd\]\n'
                         r'        default: both\n'
                         r'      fault:\n        description: [^\n]+\n'
                         r'        type: choice\n        options: \[all, stale\]\n'
                         r'        default: all$')
        self.assertIn("github.repository == 'adamgreenwell/wayfindr'", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)

        stores = re.search(
            r"(?m)^        store: \$\{\{ fromJSON\(inputs\.store == 'classic' && "
            r"'(\[[^']+\])' \|\| inputs\.store == 'containerd' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(stores)
        classic, containerd, both = (json.loads(value) for value in stores.groups())
        self.assertEqual(classic, ['classic'])
        self.assertEqual(containerd, ['containerd'])
        self.assertEqual(both, ['classic', 'containerd'])

        expression = re.search(
            r"(?m)^        fault: \$\{\{ fromJSON\(inputs\.fault == 'stale' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(expression)
        stale = json.loads(expression.group(1))
        all_faults = json.loads(expression.group(2))
        self.assertEqual(stale, ['stale'])
        self.assertEqual(all_faults, ['stale', 'origin', 'realtime'])
        self.assertEqual(len(both) * len(all_faults), 6)
        self.assertEqual(len(both) * len(stale), 2)
        self.assertEqual(len(classic) * len(stale), 1)


if __name__ == '__main__':
    unittest.main()
