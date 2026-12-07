"""Check that public M14 refusal receipts require a bounded body audit."""

import unittest

from response_audit import audit_body


class ResponseAuditTest(unittest.TestCase):
    def test_expected_json_refusals(self):
        self.assertEqual(audit_body(b'{"schema":1,"reason":"stale_plan"}',
                                    'application/json')['reason'], 'stale_plan')
        self.assertIn('errors', audit_body(
            b'{"message":"The given data was invalid.","errors":'
            b'{"request":["The update request contains unsupported fields."]}}',
            'application/json'))

    def test_framework_trace_and_private_path_are_rejected(self):
        for body in (
            b'{"message":"Error","exception":"RuntimeException","file":"/app/server.php"}',
            b'{"message":"Failure at /var/lib/wayfindr-updater/state.json"}',
            b'{"message":"Stack trace follows"}',
            b'{"message":"SQLSTATE[23505] duplicate key"}',
        ):
            with self.subTest(body=body), self.assertRaises(AssertionError):
                audit_body(body, 'application/json')

    def test_empty_message_exception_requires_the_exact_json_envelope(self):
        body = b'{\n    "message": ""\n}'
        self.assertEqual(audit_body(body, 'application/json', allow_empty_message=True),
                         {'message': ''})
        with self.assertRaises(AssertionError):
            audit_body(body, 'application/json')
        with self.assertRaises(AssertionError):
            audit_body(body, 'text/html', allow_empty_message=True)
        for rejected in (b'', b'{}', b'{"message":"","schema":1}',
                         b'{"message":"","trace":[]}', b'{"message":"","message":""}'):
            with self.subTest(body=rejected), self.assertRaises((AssertionError, ValueError)):
                audit_body(rejected, 'application/json', allow_empty_message=True)

    def test_unexpected_structure_and_oversized_body_are_rejected(self):
        for body in (b'{"message":"Forbidden.","debug":{"key":"value"}}',
                     b'{"message":"Forbidden.","message":"Duplicate."}',
                     b'X' * 4097):
            with self.subTest(body=body[:60]), self.assertRaises((AssertionError, ValueError)):
                audit_body(body, 'application/json')

    def test_redirect_body_is_bounded_and_scanned(self):
        self.assertIsNone(audit_body(b'<html>Redirecting to /dashboard/profile</html>',
                                     'text/html', redirect=True))
        with self.assertRaises(AssertionError):
            audit_body(b'<html>Traceback: secret</html>', 'text/html', redirect=True)


if __name__ == '__main__':
    unittest.main()
