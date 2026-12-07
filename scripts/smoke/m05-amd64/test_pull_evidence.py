"""M05 needs one executor per refusal, even when its helper later restarts."""

from copy import deepcopy
import unittest

from pull_evidence import verify_lane_generations, verify_retained_pull


METADATA_GENERATION = '8a705a66-0a10-4b81-889f-caae1af5d190'
PULL_GENERATION = '558ffb20-935d-42dd-b80f-93a3f3d81847'
CLEAN_GENERATION = '885a3cf0-3c07-4d19-8323-5ad1ac660369'


def status_and_receipt():
    bound_operation = {
        'operation_id': 'b81fc3c7-c731-4349-8a63-14ff2b3e1192',
        'requested_tag': 'v1.7.1',
        'plan_id': '1' * 64,
        'phase': 'failed_safe',
        'checkpoint': 'previous_serving_verified',
        'error': 'artifact_verification_failed',
        'mutation_started': False,
        'revision': 15,
        'source': {'version': '1.7.0', 'commit': '2' * 40},
        'target': {'tag': 'v1.7.1', 'version': '1.7.1',
                   'commit': '3' * 40, 'image_digest': 'sha256:' + '4' * 64},
    }
    operation = deepcopy(bound_operation)
    operation['release_tag'] = operation.pop('requested_tag')
    operation['executor_generation'] = PULL_GENERATION
    return ({
        'helper_version': '0.11.0',
        'generation': CLEAN_GENERATION,
        'active_operation': None,
        'operation': operation,
    }, {
        'schema': 1,
        'scope': 'docker_daemon_https_proxy_127_0_0_1_9',
        'helper_version': '0.11.0',
        'executor_generation': PULL_GENERATION,
        'operation': bound_operation,
        'proxy_enabled_at_observation': True,
        'target_uncached_after_start': True,
    })


class PullEvidenceTests(unittest.TestCase):
    def test_terminal_pull_keeps_its_executor_after_proxy_clear(self):
        status, receipt = status_and_receipt()
        self.assertEqual(verify_retained_pull(status, receipt), PULL_GENERATION)
        status['generation'] = PULL_GENERATION
        self.assertEqual(verify_retained_pull(status, receipt), PULL_GENERATION)

    def test_pull_rejects_a_changed_durable_operation(self):
        for key, value in (
            ('operation_id', CLEAN_GENERATION),
            ('release_tag', 'v1.7.2'),
            ('plan_id', '0' * 64),
            ('phase', 'succeeded'),
            ('checkpoint', 'target_verified'),
            ('error', 'download_failed'),
            ('mutation_started', True),
            ('revision', 16),
            ('target', {'tag': 'v1.7.2'}),
            ('executor_generation', CLEAN_GENERATION),
        ):
            with self.subTest(key=key):
                status, receipt = status_and_receipt()
                status['operation'][key] = value
                with self.assertRaises(AssertionError):
                    verify_retained_pull(status, receipt)

    def test_pull_rejects_an_active_or_unproven_fault_observation(self):
        status, receipt = status_and_receipt()
        status['active_operation'] = status['operation']['operation_id']
        with self.assertRaises(AssertionError):
            verify_retained_pull(status, receipt)
        for key in ('proxy_enabled_at_observation', 'target_uncached_after_start'):
            with self.subTest(key=key):
                status, receipt = status_and_receipt()
                receipt[key] = False
                with self.assertRaises(AssertionError):
                    verify_retained_pull(status, receipt)

    def test_clean_executor_must_match_live_and_post_clear_generations(self):
        metadata = {'generation': METADATA_GENERATION}
        pull = {'generation': PULL_GENERATION, 'generation_after_proxy_clear': CLEAN_GENERATION}
        clean = {'generation': CLEAN_GENERATION, 'operation': {
            'executor_generation': CLEAN_GENERATION}}
        verify_lane_generations(metadata, pull, clean)
        clean['operation']['executor_generation'] = PULL_GENERATION
        with self.assertRaises(AssertionError):
            verify_lane_generations(metadata, pull, clean)
        clean['generation'] = PULL_GENERATION
        with self.assertRaises(AssertionError):
            verify_lane_generations(metadata, pull, clean)
        pull['generation_after_proxy_clear'] = PULL_GENERATION
        verify_lane_generations(metadata, pull, clean)


if __name__ == '__main__':
    unittest.main()
