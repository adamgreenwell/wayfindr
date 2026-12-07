#!/usr/bin/env python3
"""Exercise the M04 projection against the real schema-2 validator.

The temporary receipts are generated test data; only the KVM workflow may
produce publishable AMD64 owner evidence.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SPEC=importlib.util.spec_from_file_location('m04_builder',HERE/'build-schema2.py')
BUILDER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)
ARM=json.loads((ROOT/'docs/self-hosting/evidence/managed-update/'
                '2026-12-05-m04-ownership-arm64-containerd-schema2.json').read_text())
ARM_OWNERS={item['owner']:item for item in ARM['scenarios'][0]['owners']}
SOURCES=('v1.7.1','v1.7.2')
COMMITS=(BUILDER.SOURCE_COMMIT,BUILDER.TARGET_COMMIT)

def public(store):
    return [{'tag':tag,'commit':commit,'architecture':'amd64','image_store':store,
        'index_digest':index,'platform_manifest_digest':platform[0],
        'config_digest':platform[1],'published_chain_verified':True}
        for tag,commit,index,platform in zip(SOURCES,COMMITS,BUILDER.INDEXES,
                                             BUILDER.PLATFORMS)]

def populate(root):
    for store in BUILDER.STORES:
        for owner in BUILDER.OWNERS:
            if owner=='host-php' and store=='containerd':
                continue
            accepted=ARM_OWNERS[owner]
            folder=root/('m04-host-php' if owner=='host-php' else f'm04-{owner}-{store}')
            folder.mkdir(parents=True)
            machine=[uuid.uuid4().hex,uuid.uuid4().hex]
            boot=[str(uuid.uuid4()) for _ in range(3)]
            run_id=uuid.uuid4().hex[:16]
            invariants=accepted['synthetic']['invariants']
            def stage(label):
                return {'machine_id':machine[1] if label=='restored' else machine[0],
                    'boot_id':boot[1] if label=='restored' else boot[0],
                    'run_id':run_id,'erasure_state':'erased' if label in
                        ('post_erasure','restored') else 'not_yet_erased',
                    'invariants':{name:{'run_hmac':value[label],
                        'count':value['count'],'verified':True}
                        for name,value in invariants.items()}}
            owner_proof=accepted['owner_proof']
            deferred={'fresh_restore_checkout_rebuilt_with_baked_commit',
                      'portainer_stack_read_back_after_cold_boot',
                      'docker_absent_after_cold_boot',
                      'php_fpm_postgres_redis_caddy_after_cold_boot'}
            source={'owner':owner,'machine_id':machine[0],'boot_id':boot[0],
                'source':accepted['source'],'plan':accepted['plan'],
                'backup':accepted['backup'],
                'stages':{label:stage(label) for label in
                          ('before','after','post_erasure')},
                'owner_proof':{k:v for k,v in owner_proof.items() if k not in deferred}}
            if owner!='host-php':
                source['source_public'],source['target_public']=public(store)
            restore={'owner':owner,'machine_id':machine[1],
                'boot_id_before':boot[1],'boot_id_after':boot[2],
                'restore':accepted['restore'],'stage':stage('restored'),
                'owner_proof':{k:v for k,v in owner_proof.items() if k in deferred}}
            runtime=None if owner=='host-php' else {'engine':'29.1.3',
                'empty':True,'store':'classic overlay2' if store=='classic' else 'containerd'}
            vm={'owner':owner,'store':None if owner=='host-php' else store,
                'source_machine_id':machine[0],'source_boot_id':boot[0],
                'restore_machine_id':machine[1],
                'restore_boot_id_before':boot[1],
                'restore_boot_id_after':boot[2],
                'private_handoff_sha256':accepted['restore']['handoff_sha256'],
                'source_docker':runtime,'restore_docker':runtime,
                'pair_started_at':'2026-12-06T14:00:00Z',
                'reboot_requested_at':'2026-12-06T14:01:00Z',
                'reboot_observed_at':'2026-12-06T14:02:00Z',
                'pair_finished_at':'2026-12-06T14:03:00Z'}
            for name,value in (('source',source),('restore',restore),('vm',vm)):
                (folder/f'{name}.json').write_text(json.dumps(value))

class BuilderTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='m04-builder-test-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        populate(self.root)

    def run_builder(self):
        return subprocess.run([sys.executable,str(HERE/'build-schema2.py'),
            '--root',str(self.root),'--output-dir',str(self.root/'cases')],
            capture_output=True,text=True)

    def test_both_local_cases_match_validator_contract(self):
        result=self.run_builder()
        self.assertEqual(result.returncode,0,result.stderr)
        for store in BUILDER.STORES:
            case=self.root/'cases'/f'm04-amd64-{store}-schema2.json'
            self.assertTrue(case.is_file())
            validation=subprocess.run([sys.executable,
                str(ROOT/'scripts/self-host/update_vm_evidence.py'),str(case)],
                capture_output=True,text=True)
            self.assertEqual(validation.returncode,2)
            self.assertEqual(set(json.loads(validation.stdout)['issues']),
                {'image_store_matrix_unverified','qualification_limited',
                 'reboot_unverified','scenario_missing'})

    def test_host_available_plan_reaches_both_reports_with_observed_tuple(self):
        path=self.root/'m04-host-php/source.json'
        source=json.loads(path.read_text())
        source['plan'].update(status='update_available',planner_exit=0)
        path.write_text(json.dumps(source))
        result=self.run_builder()
        self.assertEqual(result.returncode,0,result.stderr)
        for store in BUILDER.STORES:
            report=json.loads((self.root/'cases'/f'm04-amd64-{store}-schema2.json').read_text())
            host=next(owner for owner in report['scenarios'][0]['owners']
                      if owner['owner']=='host-php')
            self.assertEqual((host['plan']['status'],host['plan']['planner_exit']),
                             ('update_available',0))
            self.assertFalse(host['plan']['managed_execution_available'])
            self.assertEqual(host['plan']['authenticated_http_status'],503)

    def test_host_plan_crosses_noninteger_exit_and_execution_enable_are_rejected(self):
        path=self.root/'m04-host-php/source.json'
        original=json.loads(path.read_text())
        for status,exit_code,enabled in (
                ('blocked',0,False),('update_available',78,False),
                ('update_available',False,False),('update_available',0.0,False),
                ([],78,False),
                ('update_available',0,True)):
            with self.subTest(status=status,exit_code=exit_code,enabled=enabled):
                source=json.loads(json.dumps(original))
                source['plan'].update(status=status,planner_exit=exit_code,
                                      managed_execution_available=enabled)
                path.write_text(json.dumps(source))
                result=self.run_builder()
                self.assertEqual(result.returncode,1)
                if isinstance(status,list):
                    self.assertIn('refusal_or_restore_mismatch',result.stderr)
        source=json.loads(json.dumps(original))
        source['plan'].update(status='update_available',planner_exit=0,
                              managed_eligible=True)
        path.write_text(json.dumps(source))
        self.assertEqual(self.run_builder().returncode,1)

    def test_reused_vm_is_rejected(self):
        path=self.root/'m04-source-build-classic/vm.json'
        value=json.loads(path.read_text())
        value['restore_machine_id']=value['source_machine_id']
        path.write_text(json.dumps(value))
        self.assertEqual(self.run_builder().returncode,1)

    def test_stable_claim_for_source_build_is_rejected(self):
        path=self.root/'m04-source-build-classic/restore.json'
        value=json.loads(path.read_text())
        value['restore']['release_identity_verified']=True
        path.write_text(json.dumps(value))
        self.assertEqual(self.run_builder().returncode,1)

if __name__=='__main__':
    unittest.main()
