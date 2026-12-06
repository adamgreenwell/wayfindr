"""M13 reports the new restore VM's reboot, not the ARM64 template reboot."""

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


class M13RestoreRebootBindingTest(unittest.TestCase):
    def test_all_faults_bind_both_stores_to_the_fresh_restore(self):
        block = restore_binding_block()
        requested = '2026-12-06T18:10:00Z'
        observed = '2026-12-06T18:11:00Z'
        for span, name in (('stale', 'stale-services'),
                           ('origin', 'broken-origin'),
                           ('realtime', 'broken-realtime')):
            for store in ('classic', 'containerd'):
                with self.subTest(span=span, store=store):
                    day = '04' if span == 'realtime' and store == 'classic' else '05'
                    template = ROOT / 'docs/self-hosting/evidence/managed-update' / (
                        f'2026-12-{day}-m13-{name}-arm64-{store}-schema2.json')
                    environment = copy.deepcopy(json.loads(template.read_text())['environments'][1])
                    old_times = (environment['reboot_requested_at'],
                                 environment['reboot_observed_at'])
                    restored = {'machine_id': 'fresh-restore', 'boot_id': 'fresh-before'}
                    restored_boot = {'machine_id': 'fresh-restore', 'boot_id': 'fresh-after',
                                     'reboot_requested_at': requested,
                                     'reboot_observed_at': observed}
                    exec(block, {'env_restore': environment, 'restored': restored,
                                 'restored_boot': restored_boot, 'span': span,
                                 'started': '2026-12-06T18:00:00Z',
                                 'finished': '2026-12-06T18:20:00Z'})
                    self.assertEqual((environment['reboot_requested_at'],
                                      environment['reboot_observed_at']), (requested, observed))
                    self.assertNotEqual(old_times, (requested, observed))
                    self.assertEqual(environment['boot_id_before'], 'fresh-before')
                    self.assertEqual(environment['boot_id_after'], 'fresh-after')


if __name__ == '__main__':
    unittest.main()
