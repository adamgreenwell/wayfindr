import unittest
from unittest.mock import patch

import reboot


class FenceSeamTest(unittest.TestCase):
    def test_waits_for_child_and_fence_to_settle(self):
        active = {'state': 'S', 'session': 314, 'exit_code': 0}
        exited = {'state': 'Z', 'session': 314, 'exit_code': 0}
        with (patch.object(reboot, 'helper_children', return_value={314}),
              patch.object(reboot, 'proc_stat', side_effect=[active, exited]),
              patch.object(reboot, 'active_session_members', return_value=False) as members,
              patch.object(reboot, 'fence', side_effect=[{'status': 'unsettled'},
                                                         {'status': 'exited_ok'}]) as fence,
              patch.object(reboot.time, 'sleep')):
            reboot.wait_for_fence_seam(10, 'operation', {})
        self.assertEqual(fence.call_count, 2)
        self.assertEqual(members.call_count, 1)

    def test_refuses_failed_child_before_reboot(self):
        failed = {'state': 'Z', 'session': 314, 'exit_code': 256}
        with (patch.object(reboot, 'helper_children', return_value={314}),
              patch.object(reboot, 'proc_stat', return_value=failed),
              patch.object(reboot, 'fence') as fence):
            with self.assertRaisesRegex(RuntimeError, 'helper_child_failed_before_reboot'):
                reboot.wait_for_fence_seam(10, 'operation', {})
        fence.assert_not_called()

    def test_waits_for_descendant_and_named_fence(self):
        exited = {'state': 'Z', 'session': 314, 'exit_code': 0}
        with (patch.object(reboot, 'helper_children', return_value={314}),
              patch.object(reboot, 'proc_stat', return_value=exited),
              patch.object(reboot, 'active_session_members', side_effect=[True, False]),
              patch.object(reboot, 'fence', side_effect=[{'status': 'unsettled'},
                                                         {'status': 'exited_ok'}]) as fence,
              patch.object(reboot.time, 'sleep')):
            reboot.wait_for_fence_seam(10, 'operation', {})
        self.assertEqual(fence.call_count, 2)

    def test_refuses_unsettled_fence_at_deadline(self):
        with (patch.object(reboot, 'helper_children', return_value=set()),
              patch.object(reboot, 'active_session_members', return_value=False),
              patch.object(reboot, 'fence', return_value={'status': 'unsettled'}),
              patch.object(reboot.time, 'monotonic', side_effect=[0, 1, 121]),
              patch.object(reboot.time, 'sleep')):
            with self.assertRaisesRegex(RuntimeError, 'fence_seam_unsettled'):
                reboot.wait_for_fence_seam(10, 'operation', {})


if __name__ == '__main__':
    unittest.main()
