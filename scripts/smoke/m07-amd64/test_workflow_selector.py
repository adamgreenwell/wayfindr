"""The manual M07 workflow selects only the requested store and request cases."""

import json
from pathlib import Path
import re
import unittest


WORKFLOW = (Path(__file__).resolve().parents[3] / '.github' / 'workflows' /
            'm07-amd64-requests-qualification.yml')


class WorkflowSelectorTests(unittest.TestCase):
    def test_store_and_kind_dispatches_keep_the_evidence_boundary(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n'
                         r'      store:\n        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[both, classic, containerd\]\n'
                         r'        default: both\n'
                         r'      kind:\n        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[all, conflict\]\n'
                         r'        default: all$')
        self.assertIn("github.repository == 'adamgreenwell/wayfindr'", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn('WAYFINDR_M01_AMD64_SPAN: ${{ matrix.kind }}', workflow)
        self.assertIn('m07-amd64-${{ matrix.store }}-${{ matrix.kind }}', workflow)

        stores = re.search(
            r"(?m)^        store: \$\{\{ fromJSON\(inputs\.store == 'classic' && "
            r"'(\[[^']+\])' \|\| inputs\.store == 'containerd' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(stores)
        classic, containerd, both = (json.loads(value) for value in stores.groups())
        self.assertEqual(classic, ['classic'])
        self.assertEqual(containerd, ['containerd'])
        self.assertEqual(both, ['classic', 'containerd'])

        kinds = re.search(
            r"(?m)^        kind: \$\{\{ fromJSON\(inputs\.kind == 'conflict' && "
            r"'(\[[^']+\])' \|\| '(\[[^']+\])'\) \}\}$", workflow)
        self.assertIsNotNone(kinds)
        conflict = json.loads(kinds.group(1))
        all_kinds = json.loads(kinds.group(2))
        self.assertEqual(conflict, ['conflict'])
        self.assertEqual(all_kinds, ['duplicate', 'conflict'])
        self.assertEqual(len(both) * len(all_kinds), 4)
        self.assertEqual(len(both) * len(conflict), 2)
        self.assertEqual(len(classic) * len(conflict), 1)


if __name__ == '__main__':
    unittest.main()
