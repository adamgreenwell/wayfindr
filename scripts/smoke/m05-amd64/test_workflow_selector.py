"""M05's manual dispatch preserves both stores and allows one fresh lane."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m05-amd64-failure-qualification.yml'


class WorkflowSelectorTests(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
