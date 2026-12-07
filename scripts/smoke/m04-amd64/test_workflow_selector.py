"""Keep the host-only diagnostic outside the M04 case assembler."""

from pathlib import Path
import re
import unittest


WORKFLOW = (Path(__file__).resolve().parents[3] /
            '.github/workflows/m04-amd64-ownership-qualification.yml')
MAIN_DISPATCH = ("github.repository == 'adamgreenwell/wayfindr' && "
                 "github.ref == 'refs/heads/main' && "
                 "github.event_name == 'workflow_dispatch'")


class OwnershipWorkflowSelectorTests(unittest.TestCase):
    def test_default_qualifies_all_owners_and_host_only_skips_case_assembly(self):
        contents = WORKFLOW.read_text()
        settings, jobs = contents.split('\njobs:\n', 1)
        self.assertIn('type: choice\n        options: [all, host-php]\n        default: all', settings)
        job_parts = re.split(r'^  ([a-z-]+):\n', jobs, flags=re.MULTILINE)
        by_job = dict(zip(job_parts[1::2], job_parts[2::2]))
        self.assertEqual(set(by_job), {'docker-owner', 'host-php', 'assemble-local-cases'})

        for name in ('docker-owner', 'assemble-local-cases'):
            self.assertIn("    if: ${{ " + MAIN_DISPATCH + " && inputs.lane == 'all' }}\n",
                          by_job[name])
        self.assertIn('owner: [external-docker, source-build, deployment-platform]', by_job['docker-owner'])
        self.assertIn('store: [classic, containerd]', by_job['docker-owner'])
        self.assertIn('needs: [docker-owner, host-php]', by_job['assemble-local-cases'])

        host = by_job['host-php']
        self.assertIn("    if: ${{ " + MAIN_DISPATCH +
                      " && (inputs.lane == 'all' || inputs.lane == 'host-php') }}\n", host)
        self.assertIn('WAYFINDR_M04_OWNER: host-php', host)
        self.assertIn('run: bash scripts/smoke/m04-amd64/run-two-vms.sh', host)
        self.assertIn("inputs.lane == 'host-php' && format('diag-m04-host-php-{0}-{1}', "
                      "github.run_id, github.run_attempt) || 'm04-host-php'", host)
        self.assertIn('pattern: m04-*', by_job['assemble-local-cases'])


if __name__ == '__main__':
    unittest.main()
