"""Fresh M14 restore reboot times replace both ARM64 template values."""

import ast
import copy
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / 'scripts/smoke/m01-amd64/build-schema2-patch.py'


def restore_binding_block():
    tree = ast.parse(BUILDER.read_text())
    first = next(index for index, node in enumerate(tree.body)
                 if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Subscript)
                         and isinstance(target.value, ast.Name)
                         and target.value.id == 'env_restore'
                         and isinstance(target.slice, ast.Constant)
                         and target.slice.value == 'boot_id_before'
                         for target in node.targets))
    last = next(index for index, node in enumerate(tree.body[first:], first)
                if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name)
                        and target.id == 'restore_environment_receipts'
                        for target in node.targets))
    return compile(ast.Module(body=tree.body[first:last], type_ignores=[]),
                   str(BUILDER), 'exec')


class RestoreRebootBindingTest(unittest.TestCase):
    def test_m14_fresh_restore_times_replace_classic_and_containerd_templates(self):
        block = restore_binding_block()
        requested = '2026-12-06T18:10:00Z'
        observed = '2026-12-06T18:11:00Z'
        for store, day in (('classic', '04'), ('containerd', '05')):
            with self.subTest(store=store):
                template = ROOT / 'docs/self-hosting/evidence/managed-update' / (
                    f'2026-12-{day}-m14-authorization-protocol-arm64-{store}-schema2.json')
                environment = copy.deepcopy(json.loads(template.read_text())['environments'][1])
                old_times = (environment['reboot_requested_at'],
                             environment['reboot_observed_at'])
                restored = {'machine_id': 'fresh-restore', 'boot_id': 'fresh-before'}
                restored_boot = {'machine_id': 'fresh-restore', 'boot_id': 'fresh-after',
                                 'reboot_requested_at': requested,
                                 'reboot_observed_at': observed}
                exec(block, {'env_restore': environment, 'restored': restored,
                             'restored_boot': restored_boot, 'span': 'm14',
                             'started': '2026-12-06T18:00:00Z',
                             'finished': '2026-12-06T18:20:00Z'})
                self.assertEqual((environment['reboot_requested_at'],
                                  environment['reboot_observed_at']), (requested, observed))
                self.assertNotEqual(old_times, (requested, observed))
                self.assertEqual(environment['boot_id_before'], 'fresh-before')
                self.assertEqual(environment['boot_id_after'], 'fresh-after')


if __name__ == '__main__':
    unittest.main()
