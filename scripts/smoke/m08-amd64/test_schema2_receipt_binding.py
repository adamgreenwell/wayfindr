"""Exercise the schema-2 builder's actual M08 observer hash block."""

import ast
import hashlib
from pathlib import Path
import unittest


BUILDER = Path(__file__).resolve().parents[1] / 'm01-amd64' / 'build-schema2-patch.py'


class M08ReceiptBindingTests(unittest.TestCase):
    def test_cleanup_receipt_bytes_change_the_scenario_observer_hash(self):
        tree = ast.parse(BUILDER.read_text())
        statement_lists = [tree.body]
        for node in ast.walk(tree):
            if isinstance(node, ast.If):
                statement_lists.extend((node.body, node.orelse))
        statements = next(items for items in statement_lists
                          if any(isinstance(node, ast.Assign)
                                 and any(isinstance(target, ast.Name)
                                         and target.id == 'scenario_receipts'
                                         for target in node.targets)
                                 for node in items))
        first = next(index for index, node in enumerate(statements)
                     if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == 'scenario_receipts'
                             for target in node.targets))
        last = next(index for index, node in enumerate(statements[first:], first)
                    if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Subscript)
                            and isinstance(target.value, ast.Name)
                            and target.value.id == 'scenario'
                            and isinstance(target.slice, ast.Constant)
                            and target.slice.value == 'observer_receipt_sha256'
                            for target in node.targets))
        block = compile(ast.Module(body=statements[first:last + 1], type_ignores=[]),
                        str(BUILDER), 'exec')
        changed = {'m08-timeout-oneoff-cleanup.json': b'{"removed":true}'}

        def scenario_hash():
            scenario = {}
            def sha_many(*names):
                return hashlib.sha256(b''.join(changed.get(name, b'fixed-receipt')
                                               for name in names)).hexdigest()
            exec(block, {'span': 'long', 'skipped': None,
                         'scenario': scenario, 'sha_many': sha_many})
            return scenario['observer_receipt_sha256']

        before = scenario_hash()
        changed['m08-timeout-oneoff-cleanup.json'] = b'{"removed":false}'
        self.assertNotEqual(scenario_hash(), before)


if __name__ == '__main__':
    unittest.main()
