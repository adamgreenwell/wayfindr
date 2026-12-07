"""The M06 manual workflow keeps the full matrix and supports one fresh canary."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/m06-amd64-failure-qualification.yml'


def matrix_options(workflow: str, field: str) -> tuple[list[str], list[str], list[str]]:
    """Read the fixed choice branches and fallback from a matrix expression."""
    match = re.search(
        rf"(?m)^        {field}: \$\{{\{{ fromJSON\(inputs\.{field} == '[^']+' && "
        rf"'(\[[^']+\])' \|\| inputs\.{field} == '[^']+' && '(\[[^']+\])' "
        rf"\|\| '(\[[^']+\])'\) \}}\}}$",
        workflow,
    )
    if match is None:
        raise AssertionError(f'{field} matrix selection missing')
    return tuple(json.loads(value) for value in match.groups())


class WorkflowSelectorTests(unittest.TestCase):
    def test_selected_single_job_and_default_four_jobs_keep_main_only_guard(self):
        workflow = WORKFLOW.read_text()
        self.assertRegex(workflow, r'(?m)^on:\n  workflow_dispatch:\n    inputs:\n')
        self.assertRegex(workflow, r'(?m)^      store:\n'
                         r'        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[both, classic, containerd\]\n'
                         r'        default: both$')
        self.assertRegex(workflow, r'(?m)^      fault:\n'
                         r'        description: [^\n]+\n'
                         r'        type: choice\n'
                         r'        options: \[all, disk, backup\]\n'
                         r'        default: all$')
        self.assertIn("github.repository == 'adamgreenwell/wayfindr'", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)

        classic, containerd, both_stores = matrix_options(workflow, 'store')
        disk, backup, all_faults = matrix_options(workflow, 'fault')
        self.assertEqual(classic, ['classic'])
        self.assertEqual(containerd, ['containerd'])
        self.assertEqual(both_stores, ['classic', 'containerd'])
        self.assertEqual(disk, ['disk'])
        self.assertEqual(backup, ['backup'])
        self.assertEqual(all_faults, ['disk', 'backup'])
        self.assertEqual(len(classic) * len(disk), 1)
        self.assertEqual(len(both_stores) * len(all_faults), 4)
        self.assertIn('m06-amd64-${{ matrix.store }}-${{ matrix.fault }}-', workflow)


if __name__ == '__main__':
    unittest.main()
