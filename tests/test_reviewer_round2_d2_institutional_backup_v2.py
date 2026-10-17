"""Synthetic-only D2 operational admission and inherited lifecycle qualification."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import test_reviewer_round2_d_execution_readiness_v1 as fixtures
from mise import reviewer_round2_d_execution_readiness_v1 as legacy
from mise import reviewer_round2_d_worker_annotation_first_v1 as frozen_worker
from mise import reviewer_round2_d1_institutional_backup_readiness_v2 as d1_guard
from mise import reviewer_round2_d2_institutional_backup_readiness_v2 as g
from mise import reviewer_round2_d2_worker_institutional_backup_v2 as adapter

CANDIDATE = Path(__file__).resolve().parents[1]
BASE = Path(legacy.__file__).resolve().parents[2]
CHECKS = ('exact_scope_admission', 'before_model_load_revalidation', 'selected_registry_admission',
    'historical_seal_bridge', 'no_retry_resume_overwrite', 'parent_pipe_and_reap', 'timeout_cleanup',
    'durable_logs_and_results', 'full_matrix_completion_verification',
    'unchanged_scientific_preprocessing_executor', 'all_30_initial_final_checkpoint_proofs',
    'approved_backup_amendment_binding', 'honest_mixed_evidence', 'D1_D3_alternative_denied',
    'legacy_namespace_mutual_no_retry')

class NamespaceProxy:
    def __getattr__(self, name):
        try: return adapter._NAMESPACE[name]
        except KeyError: raise AttributeError(name)
    def __setattr__(self, name, value): adapter._NAMESPACE[name] = value
    def __delattr__(self, name): del adapter._NAMESPACE[name]
w = NamespaceProxy()


def qualification(document):
    return {'schema': 'mise.D2.worker-qualification.institutional-backup.v2', 'status': 'PASS',
        'operation': g.D2, 'worker_sha256': document['worker']['sha256'],
        'worker_module_sha256': document['source_sha256'][g.OWN_WORKER],
        'matrix_sha256': document['matrix_sha256'], 'guard_source_sha256': document['source_sha256'][g.OWN_SOURCE],
        'test_source_sha256': document['source_sha256'][g.OWN_TEST], 'checks': {key: True for key in CHECKS},
        'real_model_or_episode_test_performed': False,
        'qualification_basis': 'REVIEWED_SOURCE_AND_SYNTHETIC_LIFECYCLE_TESTS'}


class SyntheticAdmission(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='mise-d2-policy-synthetic-');self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.root.chmod(0o700)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.prep=fixtures.preparation(g.D2);self.all_prep=fixtures.preparation(g.D1)
        self.stack.enter_context(patch.dict(g.MATRIX_SHA,{g.D2:self.prep['ordered_matrix']['sha256'],g.D1:self.all_prep['ordered_matrix']['sha256']}))
        self.stack.enter_context(patch.object(g,'SCOPE_SHA',g.digest(self.prep['proposed_scope'])))
        payload={'operation':g.D2,'amendment_scope':'D2_OPERATIONAL_BACKUP_EVIDENCE_ONLY',
            'scientific_scope_preserved':{'scope_sha256':g.SCOPE_SHA,'matrix_sha256':g.MATRIX_SHA[g.D2]}}
        self.stack.enter_context(patch.object(g,'AMENDMENT_PAYLOAD_SHA',g.digest(payload)))
        self.amendment={'schema':'mise.D2.backup-amendment-review-package.v1','amendment_payload_sha256':g.AMENDMENT_PAYLOAD_SHA,
            'amendment_payload':payload,'author_approval':None,'implementation_performed':False,'scientific_execution_authorized':False}
        self.stack.enter_context(patch.object(g,'AMENDMENT',self.save('synthetic/amendment.json',self.amendment)))
        text='SYNTHETIC TEST FIXTURE ONLY - NO REAL AUTHOR APPROVAL'
        self.operational={'schema':'mise.D2.institutional-backup-author-approval.v1',
            'status':'BACKUP_ONLY_AMENDMENT_AND_SCOPED_IMPLEMENTATION_APPROVED','explicit_author_approval':True,
            'amendment_payload_sha256':g.AMENDMENT_PAYLOAD_SHA,'scope':'D2_OPERATIONAL_BACKUP_EVIDENCE_ONLY',
            'implementation_condition':'Independently reviewed contents must match the approved backup-only scope.',
            'source_text_utf8_exact':text,'source_text_sha256':hashlib.sha256(text.encode()).hexdigest(),
            'recorded_at_utc':datetime.now(timezone.utc).isoformat(),
            'coverage_freshness_access_and_restoration':'NOT_INDEPENDENTLY_VERIFIED','institutional_arrangement':'AUTHOR_CONFIRMED',
            'original_protocol_models_annotations_and_scientific_sources_must_remain_unchanged':True,
            **{key:False for key in ('D2_scientific_execution_authorized','D2_D3_effect_analysis_authorized',
            'administrator_contact_authorized','backup_transfer_authorized','new_allocation_authorized',
            'new_scientific_window_authorized','private_publication_authorized','restoration_verification_claimed')}}
        self.stack.enter_context(patch.object(g,'OPERATIONAL_APPROVAL',self.save('synthetic/operational.json',self.operational)))
        self.confirmation={'schema':'mise.D1.institutional-backup-author-confirmation.v1',
            'backup_existence_author_confirmed':True,'off_host_location_author_confirmed':True,
            'independent_destination_or_snapshot_verification_performed':False,
            'independent_restoration_verification_performed':False,'backup_snapshot_identity':None,
            'backup_cutoff_and_exact_coverage':None,'content_hash_or_restore_receipt':None,'D1_inference_authorized':False}
        self.stack.enter_context(patch.object(g,'AUTHOR_CONFIRMATION',self.save('synthetic/confirmation.json',self.confirmation)))
        self.policy=g.backup_policy_template();self.policy_descriptor=self.save('synthetic/policy.json',self.policy)
        for name,constant in [('review_protocol','REVIEW_SHA'),('historical_stage1_authority','COLLECTION_SHA'),
                              ('historical_final_test_authority','FINAL_COLLECTION_SHA')]:
            d=self.save('synthetic/'+name+'.json',{'SYNTHETIC':name})
            self.prep['bindings'][name]=d;self.all_prep['bindings'][name]=d
            self.stack.enter_context(patch.object(legacy,constant,d['sha256']))
            self.stack.enter_context(patch.object(g,constant,d['sha256']))
        registry=fixtures.registry(self.prep)
        d=self.save('synthetic/registry.json',registry)
        for prep in (self.prep,self.all_prep):prep['bindings']['complete_model_registry']=d
        self.stack.enter_context(patch.object(legacy,'REGISTRY_SHA',d['sha256']))
        manifest={'schema':'mise.D.boundary.records.v1','purpose':'SCIENTIFIC','partition':'final_test',
            'protocol_sha256':g.COLLECTION_SHA,'sealed_outcomes_read':False,'model_inference_calls':0,
            'source_file_bindings':{'synthetic':True},'records':[{**row,'generation_status':'GENERATED','split':'final_test'}
                for row in self.all_prep['ordered_matrix']['record_order']]}
        d=self.save('synthetic/manifest.json',manifest)
        for prep in (self.prep,self.all_prep):prep['bindings']['final_test_manifest']=d
        audit={'schema':'mise.D.data-seal.audit.v1','purpose':'SCIENTIFIC','stage':'final_test',
            'status':'PASS_FIXED_ASSIGNMENT_INTEGRITY','protocol_sha256':g.COLLECTION_SHA,
            'all_assigned_slots_accounted':True,'sealed_outcomes_read':False,'cross_split_identity_collisions':0,'manifest':d}
        d=self.save('synthetic/audit.json',audit)
        for prep in (self.prep,self.all_prep):prep['bindings']['final_test_seal_audit']=d
        self.save('synthetic/frozen.py',b'synthetic')
        for model in self.all_prep['models']:
            self.save(model['checkpoint']['path'],f"SYNTHETIC NONMODEL {model['family']} {model['fit_seed']}".encode())
        self.stack.enter_context(patch.dict(g.PREPARATIONS,{g.D2:self.save('synthetic/d2-preparation.yaml',self.prep),
            g.D1:self.save('synthetic/d1-preparation.yaml',self.all_prep)}))
        self.doc=fixtures.authority(g.D2,self.prep)
        self.doc.update(schema='mise.D2.execution-authority.institutional-backup.v2',backup_policy=self.policy_descriptor,
            preparation=deepcopy(g.PREPARATIONS[g.D2]),output_root=g.OUTPUTS[g.D2])
        sources={'synthetic/frozen.py':self.prep['frozen_source_bindings'][0]['sha256']}
        for name in set(g.REUSED_SOURCE_PINS)|set(g.LIFECYCLE_SOURCE_PINS)|{g.OWN_SOURCE,g.OWN_WORKER,g.OWN_TEST,g.WORKERS[g.D2],w.EVALUATOR,w.MODELS_SOURCE}:
            source=CANDIDATE/name
            if not source.exists():source=BASE/name
            sources[name]=self.save(name,source.read_bytes())['sha256']
        self.doc['source_sha256']=sources
        self.doc['worker']={'path':g.WORKERS[g.D2],'sha256':sources[g.WORKERS[g.D2]],'bytes':(self.root/g.WORKERS[g.D2]).stat().st_size}
        self.doc['worker_qualification']=self.save('synthetic/qualification.json',qualification(self.doc))
        self.readiness=fixtures.readiness(self.doc,datetime.now(timezone.utc))
        for key in ('backup','backup_scope','restoration'):self.readiness.pop(key)
        self.readiness.update(schema=g.READINESS_SCHEMA,status=g.READINESS_STATUS,backup_policy=self.policy_descriptor)
        self.doc['readiness']=self.save('synthetic/readiness.json',self.readiness)
        self.science={'schema':'mise.D2.operation-approval.institutional-backup.v2','explicit_approval':True,
            'operation':g.D2,'decision_payload_sha256':g.approval_payload_sha256(self.doc),'source_text_utf8_exact':text,
            'source_text_sha256':hashlib.sha256(text.encode()).hexdigest(),'author_identity':'SYNTHETIC ONLY',
            'approved_at_utc':datetime.now(timezone.utc).isoformat()}
        self.doc['approval']=self.save('synthetic/scientific-approval.json',self.science)
        self.save(g.AUTHORITIES[g.D2],self.doc)
        self.freeze=self.stack.enter_context(patch.object(g,'verify_annotation_freeze',return_value={'manifest_sha256':g.FREEZE['sha256'],
            'global_annotation_complete':False,'unresolved_preserved':3,'scientific_eligibility':'NOT_ASSESSED'}))
        self.repo=self.stack.enter_context(patch.object(g,'verify_repository',return_value='b'*40))
        self.resources=self.stack.enter_context(patch.object(g,'verify_live_resources'))

    def save(self,name,value):
        b=value if isinstance(value,bytes) else g.canonical(value)+b'\n'
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(b);p.chmod(0o600)
        return {'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    def admit(self):return g.authorize_execution(g.D2,root=self.root)
    def preflight(self,permit):
        out=self.root/g.OUTPUTS[g.D2];out.mkdir(parents=True,mode=0o700)
        w.lifecycle.write_new(out/'preflight.json',permit)
        return out

    def test_real_admission_keeps_all_nonbackup_gates_and_30_initial_final_proofs(self):
        with ExitStack() as stack:
            for name in ('validate_backup_restore','validate_backup_inventory','required_backup_entries','verify_full_git_bundle'):
                stack.enter_context(patch.object(legacy,name,side_effect=AssertionError('full-backup branch called')))
            with patch.object(g,'hash_bound',wraps=g.hash_bound) as hashes:
                permit=self.admit()
            self.assertEqual(sum(c.args[0]['path'].endswith('.pt') for c in hashes.call_args_list),30)
            self.assertEqual(g.worker_count(g.D2),900);self.freeze.assert_called_once();self.repo.assert_called_once();self.resources.assert_called_once()
            committed=self.repo.call_args.args[2]
            for d in (g.AMENDMENT,g.OPERATIONAL_APPROVAL,g.AUTHOR_CONFIRMATION,self.policy_descriptor):self.assertIn(d['path'],committed)
            self.preflight(permit)
            with patch.object(g,'hash_bound',wraps=g.hash_bound) as hashes:g.revalidate_worker(permit,7)
            actual=[c.args[0]['path'] for c in hashes.call_args_list if c.args[0]['path'].endswith('.pt')]
            self.assertEqual(actual,[g.worker_model(permit,7)['checkpoint']['path']])
            with patch.object(g,'hash_bound',wraps=g.hash_bound) as hashes:g.revalidate_completion(permit)
            self.assertEqual(sum(c.args[0]['path'].endswith('.pt') for c in hashes.call_args_list),30)

    def test_every_inherited_gate_failure_prevents_spawn(self):
        actual=g.authorize_execution
        for name in ('validate_preparation','validate_authority','validate_approval','validate_readiness','validate_worker_qualification',
                     'validate_backup_policy','verify_annotation_freeze','verify_repository','verify_live_resources','validate_registry',
                     'validate_historical_bridge','hash_bound'):
            with self.subTest(gate=name),patch.object(g,name,side_effect=g.AdmissionDenied('synthetic gate failure')),\
                 patch.object(g,'authorize_execution',side_effect=lambda op:actual(op,root=self.root)),patch.object(g.subprocess,'run') as spawn:
                with self.assertRaises(PermissionError):g.launch_guarded_worker(g.D2)
                spawn.assert_not_called()

    def test_amendment_alone_is_not_science_or_publication(self):
        (self.root/g.AUTHORITIES[g.D2]).unlink()
        with patch.object(g,'read_bound',side_effect=AssertionError('payload before authority')):
            with self.assertRaises(PermissionError):self.admit()
        with self.assertRaises(PermissionError):g.validate_approval(self.operational,self.doc)

    def test_exact_amendment_and_actual_approval_required(self):
        for key,value in [('explicit_author_approval',False),('explicit_author_approval',1),('amendment_payload_sha256','0'*64),
                          ('scope','D1'),('restoration_verification_claimed',True),('private_publication_authorized',True),
                          ('D2_scientific_execution_authorized',True),('new_scientific_window_authorized',True)]:
            bad=deepcopy(self.operational);bad[key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_backup_policy(self.policy,self.amendment,bad,self.confirmation)
        bad=deepcopy(self.amendment);bad['amendment_payload']['operation']=g.D1
        with self.assertRaises(PermissionError):g.validate_backup_policy(self.policy,bad,self.operational,self.confirmation)

    def test_honest_backup_evidence_never_accepts_inflated_restore_or_coverage(self):
        for key,value in [('operation',g.D1),('full_restore_PASS',True),('full_restore_PASS',0),('restoration','PASS'),
                          ('exact_coverage','PASS'),('snapshot_id','invented'),('capacity_bytes',10**12),('scientific_execution_authorized',True)]:
            bad=deepcopy(self.policy);bad[key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_backup_policy(bad,self.amendment,self.operational,self.confirmation)
        bad=deepcopy(self.confirmation);bad['independent_restoration_verification_performed']=True
        with self.assertRaises(PermissionError):g.validate_backup_policy(self.policy,self.amendment,self.operational,bad)

    def test_bound_policy_source_and_models_tampering_are_rejected(self):
        permit=self.admit();self.preflight(permit)
        for d in (self.policy_descriptor,g.AMENDMENT,g.OPERATIONAL_APPROVAL,g.AUTHOR_CONFIRMATION):
            p=self.root/d['path'];b=p.read_bytes();p.write_bytes(b+b' ')
            try:
                for action in (lambda:g.revalidate_backup_policy(permit),lambda:g.revalidate_worker(permit,0),lambda:g.revalidate_completion(permit)):
                    with self.subTest(path=d['path']),self.assertRaises(PermissionError):action()
            finally:p.write_bytes(b)
        for name in (g.OWN_SOURCE,self.prep['models'][0]['checkpoint']['path'],self.all_prep['models'][0]['checkpoint']['path']):
            p=self.root/name;b=p.read_bytes();p.write_bytes(b+b' ')
            try:
                with self.subTest(path=name),self.assertRaises(PermissionError):g.revalidate_completion(permit)
            finally:p.write_bytes(b)

    def test_missing_or_expired_or_stale_reservation_and_runtime_are_denied(self):
        for key,value in [('verified_at_utc','2000-01-01T00:00:00Z'),('expires_at_utc','2000-01-01T00:00:00Z')]:
            bad=deepcopy(self.readiness);bad[key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_readiness(bad,self.doc)
        for section,key,value in [('resources','reservation_id',''),('resources','parallel_workers',2),('runtime','renderer','egl'),
                                  ('runtime','cuda_runtime','12.4'),('repository','private',False)]:
            bad=deepcopy(self.readiness);bad[section][key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_readiness(bad,self.doc)

    def test_scope_matrix_models_sources_and_permissions_cannot_expand(self):
        for key,value in [('D1',True),('analysis',True),('retry',True),('overwrite',True),('d3',True)]:
            bad=deepcopy(self.doc);bad['permissions'][key]=value
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_authority(g.D2,bad,self.prep)
        for key in ('scope_sha256','matrix_sha256'):
            bad=deepcopy(self.doc);bad[key]='0'*64
            with self.subTest(key=key),self.assertRaises(PermissionError):g.validate_authority(g.D2,bad,self.prep)
        for name in g.REUSED_SOURCE_PINS:
            bad=deepcopy(self.doc);bad['source_sha256'][name]='0'*64
            with self.subTest(path=name),self.assertRaises(PermissionError):g.validate_authority(g.D2,bad,self.prep)
        bad=deepcopy(self.prep);bad['models'].reverse()
        with self.assertRaises(PermissionError):g.validate_authority(g.D2,self.doc,bad)

    def test_no_retry_or_resume_and_selected_assignment_order(self):
        permit=self.admit();self.preflight(permit)
        with self.assertRaises(PermissionError):self.admit()
        cell=g.queue(g.D2,self.prep)[0];g.validate_assignment(permit,0,cell)
        with self.assertRaises(PermissionError):g.validate_assignment(permit,1,cell)
        self.assertEqual(g.OUTPUTS[g.D2],legacy.OUTPUTS[g.D2])

    def test_before_scientific_import_backup_revalidation_is_mandatory(self):
        permit=self.admit()
        with patch.object(g,'revalidate_backup_policy',side_effect=g.AdmissionDenied('changed policy')) as gate,\
             patch.object(adapter,'_FROZEN_D2_SCIENCE',side_effect=AssertionError('science')) as science:
            with self.assertRaises(PermissionError):adapter.run_d2_science(permit,0,self.root/'worker')
            gate.assert_called_once_with(permit);science.assert_not_called()

    def test_qualification_requires_every_gate_and_synthetic_basis(self):
        q=qualification(self.doc);g.validate_worker_qualification(q,self.doc)
        for check in CHECKS:
            bad=deepcopy(q);bad['checks'][check]=False
            with self.subTest(check=check),self.assertRaises(PermissionError):g.validate_worker_qualification(bad,self.doc)
        bad=deepcopy(q);bad['real_model_or_episode_test_performed']=True
        with self.assertRaises(PermissionError):g.validate_worker_qualification(bad,self.doc)


class Boundaries(unittest.TestCase):
    def test_d1_d3_and_generic_scientific_calls_are_denied(self):
        for op in (g.D1,'D3','analysis','training',None):
            for action in (lambda:g.authorize_execution(op),lambda:adapter.main(op,[]),lambda:w.execute(op,'0'*64),lambda:w.worker(op,0,3)):
                with self.subTest(operation=op),self.assertRaises(PermissionError):action()
        with self.assertRaises(PermissionError):d1_guard.authorize_execution(g.D2)
        with self.assertRaises(PermissionError):legacy.validate_backup_restore({}, {})

    def test_frozen_function_bytecode_and_original_guard_are_unchanged(self):
        self.assertIs(frozen_worker.guard,legacy)
        self.assertIs(adapter._FROZEN_D2_SCIENCE.__code__,frozen_worker.run_d2_science.__code__)
        for name in ('identity','verify_predecessors','verify_completion','run_worker','execute','worker','main'):
            self.assertIs(adapter._NAMESPACE[name].__code__,getattr(frozen_worker,name).__code__)
            self.assertIs(adapter._NAMESPACE[name].__globals__['guard'],g)
        self.assertIs(g.verify_live_resources,legacy.verify_live_resources)
        self.assertIs(g.verify_repository,legacy.verify_repository)
        self.assertIs(g.verify_annotation_freeze,legacy.verify_annotation_freeze)

    def test_frozen_three_B5_uncertainties_remain_required(self):
        manifest={'schema':'mise.D.scientific-annotation-freeze.v1','global_annotation_complete':True,'unresolved_preserved':0}
        proof={'status':'PASS','manifest':{'sha256':g.FREEZE['sha256']},'reconciliation_reproduced':True,'unresolved_agreed_B5_preserved':0}
        with patch.object(legacy,'read_bound',side_effect=[g.canonical(manifest),g.canonical(proof),b'{}']),self.assertRaises(PermissionError):
            g.verify_annotation_freeze(Path('/tmp/SYNTHETIC-NOT-RESEARCH'))


# Reuse the old toy-only lifecycle tests against the new namespace. No original
# test or worker globals are mutated, and all processes/models/executors are fake.
_lifecycle_globals={**vars(fixtures),'g':g,'w':w}
_selected=('setUp','complete','factory','test_successful_mock_worker_has_bound_logs_results_and_reap',
    'test_duplicate_worker_claim_never_spawns','test_nonzero_exit_is_retained_without_completion_admission',
    'test_timeout_reaps_and_retains_no_retry_evidence','test_spawn_failure_is_retained',
    'test_missing_completion_or_unknown_cleanup_cannot_complete','test_log_fsync_failure_denies_success',
    'test_child_standalone_missing_pipe_rejected_before_science','test_full_worker_deadline_must_fit_before_claim_or_spawn',
    'test_parent_wait_is_bounded_by_remaining_reservation','test_failure_timeout_and_interruption_markers_override_completion',
    'test_wrong_started_pid_or_parent_cannot_complete','test_fake_d2_executor_receives_exact_frozen_adapter_for_all_contrasts')
_methods={}
for _name in _selected:
    _old=getattr(fixtures.WorkerTests,_name)
    _new=types.FunctionType(_old.__code__,_lifecycle_globals,_old.__name__,_old.__defaults__,_old.__closure__)
    _new.__kwdefaults__=_old.__kwdefaults__;_methods[_name]=_new
_old_setup=_methods['setUp']
def _setup(self):
    _old_setup(self)
    self.permit['document']['worker']['path']=g.WORKERS[g.D2]
    self.policy_gate=patch.object(g,'revalidate_backup_policy');self.policy_gate.start();self.addCleanup(self.policy_gate.stop)
_methods['setUp']=_setup
D2Lifecycle=type('D2Lifecycle',(unittest.TestCase,),_methods)


class ParentLifecycle(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='mise-d2-parent-synthetic-');self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.root.chmod(0o700);self.permit=fixtures.permit(g.D2,self.root)

    def test_full_900_event_loop_final_gate_and_no_retry(self):
        for failure in (False,True):
            out=self.root/('fail' if failure else 'pass');calls=[];counts=[]
            def assigned(name,root=None):return out if name==g.OUTPUTS[g.D2] else self.root/name
            def run(permit,index,output):calls.append(index);return {'filename':'synthetic.json','bytes':1,'sha256':f'{index:064x}'}
            def previous(output,permit,count,**kwargs):counts.append(count);return None
            with patch.object(g,'authorize_execution',return_value=self.permit),patch.object(g,'checked_path',side_effect=assigned),\
                 patch.object(w,'run_worker',side_effect=run),patch.object(w,'verify_predecessors',side_effect=previous),\
                 patch('builtins.print'),patch.object(g,'revalidate_completion',side_effect=g.AdmissionDenied('synthetic final failure') if failure else None):
                if failure:
                    with self.assertRaises(PermissionError):w.execute(g.D2,self.permit['authority_sha256'])
                else:w.execute(g.D2,self.permit['authority_sha256'])
            self.assertEqual(calls,list(range(900)))
            if failure:self.assertFalse((out/'run-completed.json').exists());self.assertTrue((out/'run-stopped.json').exists())
            else:
                self.assertEqual(counts,list(range(901)))
                r=w.lifecycle.read_private(out/'run-completed.json');self.assertEqual(r['assigned_conditions'],900)
                self.assertEqual(r['completed_workers'],900);self.assertFalse(r['scientific_analysis_performed'])
                self.assertEqual(len(list((out/'events').iterdir())),900)

    def test_held_legacy_lock_denies_before_worker(self):
        import fcntl
        out=self.root/g.OUTPUTS[g.D2];out.parent.mkdir(parents=True)
        lock=out.parent/'annotation_first_readiness_v1.lock'
        with lock.open('w') as handle:
            lock.chmod(0o600);fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with patch.object(g,'authorize_execution',return_value=self.permit),patch.object(w,'run_worker') as run,self.assertRaises(BlockingIOError):
                w.execute(g.D2,self.permit['authority_sha256'])
            run.assert_not_called();self.assertFalse(out.exists())

# Genuine durable 900-event toy chain, plus reordered/corrupted predecessor denials.
_prefix_methods={}
for _name,_old in vars(fixtures.PredecessorTests).items():
    if isinstance(_old,types.FunctionType):
        _new=types.FunctionType(_old.__code__,_lifecycle_globals,_old.__name__,_old.__defaults__,_old.__closure__)
        _new.__kwdefaults__=_old.__kwdefaults__;_prefix_methods[_name]=_new
D2PredecessorChain=type('D2PredecessorChain',(unittest.TestCase,),_prefix_methods)


class PrivateRepositoryGate(unittest.TestCase):
    def test_unpublished_wrong_private_remote_or_committed_bytes_denied(self):
        t=tempfile.TemporaryDirectory(prefix='mise-d2-git-synthetic-');self.addCleanup(t.cleanup)
        root=Path(t.name);root.chmod(0o700)
        (root/'control.json').write_bytes(b'{}');(root/'source.py').write_bytes(b'SYNTHETIC')
        head='b'*40;source='c'*40
        ready={'repository':{'reviewed_source_commit':source}}
        def run_case(change):
            def git(cwd,*args):
                if args==('remote','get-url','research'):
                    return change.get('url',('https://github.com/'+g.REPOSITORY+'.git').encode())
                if args==('rev-parse','HEAD'):return head.encode()
                if args[0]=='merge-base':return b''
                if args[0]=='ls-remote':return change.get('live',(head+' refs/heads/main').encode())
                if args[0]=='diff':return change.get('changed',b'control.json')
                if args[0]=='show':
                    name=args[1].split(':',1)[1]
                    return change.get('committed',{}).get(name,(root/name).read_bytes())
                raise AssertionError(args)
            private=types.SimpleNamespace(returncode=0,stdout=change.get('private','true'))
            with patch.object(legacy,'_git',side_effect=git),patch.object(legacy.subprocess,'run',return_value=private):
                return g.verify_repository(root,ready,{'control.json','source.py'},{'source.py'})
        self.assertEqual(run_case({}),head)
        for change in ({'url':b'https://github.com/wrong/repository.git'}, {'live':('d'*40+' refs/heads/main').encode()},
                       {'private':'false'}, {'committed':{'control.json':b'not-published'}},
                       {'committed':{'source.py':b'changed-source'}}, {'changed':b'unreviewed.json'}, {'changed':b'source.py'}):
            with self.subTest(change=change),self.assertRaises(PermissionError):run_case(change)


if __name__=='__main__':unittest.main(verbosity=2)
