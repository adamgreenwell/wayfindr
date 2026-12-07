"""Bind an M05 pull refusal across the two intentional Docker restarts."""

import uuid


def terminal_receipt(operation, helper_version, executor_generation):
    return {
        'schema': 1,
        'scope': 'docker_daemon_https_proxy_127_0_0_1_9',
        'helper_version': helper_version,
        'executor_generation': executor_generation,
        'operation': {key: operation[key] for key in (
            'operation_id', 'requested_tag', 'plan_id', 'phase', 'checkpoint',
            'error', 'mutation_started', 'revision', 'source', 'target',
        )},
        'proxy_enabled_at_observation': True,
        'target_uncached_after_start': True,
    }


def verify_retained_pull(status, receipt):
    operation = status['operation']
    executor = operation['executor_generation']
    current = status['generation']
    assert status['active_operation'] is None
    assert all(str(uuid.UUID(value)) == value for value in (executor, current))
    retained = {**operation, 'requested_tag': operation['release_tag']}
    assert receipt == terminal_receipt(retained, status['helper_version'], executor)
    return executor


def verify_lane_generations(metadata, pull, clean):
    metadata_generation = metadata['generation']
    pull_generation = pull['generation']
    clean_generation = clean['generation']
    generations = (metadata_generation, pull_generation, clean_generation)
    assert all(str(uuid.UUID(value)) == value for value in generations)
    assert pull['generation_after_proxy_clear'] == clean_generation
    assert clean['operation']['executor_generation'] == clean_generation
