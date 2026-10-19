"""Synthetic-only second recovery; no actual admission, model, episode or effect."""
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

from mise import reviewer_round2_d2_second_recovery_readiness_v4 as g
from mise import reviewer_round2_d2_second_recovery_worker_v4 as w
from mise import reviewer_round2_d2_recovery_worker_v3 as prior_worker
from mise import reviewer_round2_d_worker_annotation_first_v1 as frozen


def descriptor(path='private/fixture.json'):
    return {'path': path, 'bytes': 1, 'sha256': 'a' * 64}


def plan_fixture():
    return {'schema': 'mise.D2.retained-prefix-recovery-plan.v4',
        'status': 'ONE_NEW_ATTEMPT_FOR_UNGENERATED_ORIGINAL_SUFFIX', 'operation': g.D2,
        'prior_authority_sha256': g.OLD_AUTHORITY_SHA, 'prior_head': g.OLD_HEAD,
        'scope_sha256': g.SCOPE_SHA, 'matrix_sha256': g.MATRIX_SHA[g.D2],
        'completed_prefix_count': 641, 'remaining_start': 641, 'remaining_stop_exclusive': 900,
        'total_assignments': 900, 'prefix_last_event_sha256': 'b' * 64,
        **{k: descriptor() for k in ('retained_attempt_manifest', 'prefix_verification',
            'original_authority', 'original_preflight', 'original_run_started', 'original_run_stopped', 'prior_supervisor_exit', 'prior_parent_spawned')},
        'expires_at_utc': g.FIXED_EXPIRY, 'initial_admission_deadline_utc': g.INITIAL_CUTOFF,
        'recovery_semantics': {'historical_run_resumed_in_place': False, 'historical_outputs_modified': False,
            'completed_scientific_episodes_repeated': False,
            'initial_attempt_retained_count': 30, 'previous_recovery_retained_count': 611,
            'next_original_index_never_claimed_in_prior_attempt': 641,
            'historical_no_retry_guard_changed': False, 'new_author_decision_permits_single_recovery_attempt': True,
            'further_retries_or_resume_authorized': False, 'D2_D3_effect_analysis_authorized': False}}


def approval_fixture(document):
    return {'schema': 'mise.D2.semantic-completion-approval.v4', 'explicit_completion_approval': True,
        'operation': g.D2, 'source_text_utf8_exact': 'Complete this',
        'source_text_sha256': hashlib.sha256(b'Complete this').hexdigest(),
        'author_identity': 'Genuine current author reply', 'recorded_at_utc': '2026-10-18T00:00:00Z',
        'agent_derived_authority_payload_sha256': g.approval_payload_sha256(document),
        'hash_specific_author_approval': False,
        'interpretation': {'completed_prefix_preserved': 641, 'remaining_original_assignments': 259,
            'next_original_assignment_index': 641, 'retained_segments_count': 2,
            'new_single_attempt_only': True, 'original_expiry_retained': True,
            'scientific_effect_analysis_authorized': False, 'old_authorities_rewritten': False}}


def permit_fixture(root):
    return {'operation': g.D2, 'authority_sha256': 'a' * 64, 'matrix_sha256': g.MATRIX_SHA[g.D2],
            'root': str(root), 'document': {}, 'reservation_expires_at_utc': g.FIXED_EXPIRY,
            'recovery': {'prefix_last_event_sha256': 'b' * 64, 'prior_authority_sha256': g.OLD_AUTHORITY_SHA}}


class GuardContracts(unittest.TestCase):
    def test_exact_two_segment_plan(self):
        p = plan_fixture(); self.assertEqual(g.validate_recovery_plan(p), p)

    def test_population_source_identity_and_window_mutations_denied(self):
        changes = {'completed_prefix_count': 640, 'remaining_start': 642, 'remaining_stop_exclusive': 901,
            'total_assignments': 259, 'prior_authority_sha256': 'c' * 64, 'prior_head': 'f' * 40,
            'scope_sha256': 'd' * 64, 'matrix_sha256': 'e' * 64,
            'expires_at_utc': '2026-11-02T00:00:00Z', 'initial_admission_deadline_utc': '2026-10-20T00:00:00Z'}
        for name, value in changes.items():
            with self.subTest(name=name):
                p = plan_fixture(); p[name] = value
                with self.assertRaises(g.AdmissionDenied): g.validate_recovery_plan(p)

    def test_segment_counts_cannot_be_relabelled(self):
        for name, value in [('initial_attempt_retained_count', 31), ('previous_recovery_retained_count', 610),
                            ('next_original_index_never_claimed_in_prior_attempt', 642)]:
            with self.subTest(name=name):
                p = plan_fixture(); p['recovery_semantics'][name] = value
                with self.assertRaises(g.AdmissionDenied): g.validate_recovery_plan(p)

    def test_no_excluded_scope_or_historical_rewrite(self):
        for name in ('historical_run_resumed_in_place', 'historical_outputs_modified',
                     'completed_scientific_episodes_repeated', 'historical_no_retry_guard_changed',
                     'further_retries_or_resume_authorized', 'D2_D3_effect_analysis_authorized'):
            with self.subTest(name=name):
                p = plan_fixture(); p['recovery_semantics'][name] = True
                with self.assertRaises(g.AdmissionDenied): g.validate_recovery_plan(p)

    def test_current_semantic_approval_accepted_without_false_hash_claim(self):
        d = {'approval': descriptor(), 'scope': 'synthetic'}; g.validate_approval(approval_fixture(d), d)

    def test_previous_approval_or_fabricated_hash_approval_denied(self):
        d = {'approval': descriptor(), 'scope': 'synthetic'}
        for name, value in [('source_text_utf8_exact', 'i approve complete this'),
                            ('hash_specific_author_approval', True),
                            ('agent_derived_authority_payload_sha256', 'f' * 64)]:
            with self.subTest(name=name):
                a = approval_fixture(d); a[name] = value
                with self.assertRaises(g.AdmissionDenied): g.validate_approval(a, d)

    def test_effect_expansion_denied(self):
        d = {'approval': descriptor(), 'scope': 'synthetic'}; a = approval_fixture(d)
        a['interpretation']['scientific_effect_analysis_authorized'] = True
        with self.assertRaises(g.AdmissionDenied): g.validate_approval(a, d)

    def test_retained_or_unassigned_indices_rejected_before_registry_lookup(self):
        for index in (-1, 0, 29, 30, 640, 900, True, 641.0):
            with self.subTest(index=index):
                with self.assertRaises(g.AdmissionDenied): g.worker_model({'operation': g.D2}, index)

    def test_remaining_indices_retain_original_model_lookup(self):
        with patch.object(g.previous, 'worker_model', return_value={'model_id': 'synthetic'}) as lookup:
            for index in (641, 899):
                p = {'operation': g.D2}; self.assertEqual(g.worker_model(p, index), {'model_id': 'synthetic'})
                lookup.assert_called_with(p, index)

    def test_cross_operation_denied(self):
        for operation in (g.D1, 'D3', 'effects'):
            with self.assertRaises(g.AdmissionDenied): g.worker_count(operation)

    def test_original_frozen_code_objects_and_namespaces_unchanged(self):
        self.assertIs(g._BASE_ADMIT.__code__, g.previous._admit.__code__)
        self.assertIs(g.verify_live_resources, g.previous.verify_live_resources)
        self.assertIs(w._BASE_EXECUTE.__code__, prior_worker.execute.__code__)
        self.assertIs(w.verify_predecessors.__code__, prior_worker.verify_predecessors.__code__)
        self.assertIs(w._FROZEN_D2_SCIENCE.__code__, frozen.run_d2_science.__code__)
        for name in ('worker', 'run_worker', 'verify_completion', 'identity'):
            self.assertIs(w._NAMESPACE[name].__code__, getattr(frozen, name).__code__)
        self.assertIs(w._FROZEN_LOG_DESCRIPTOR, frozen.lifecycle.log_descriptor)
        self.assertIs(frozen.execute.__globals__['guard'], g.previous.frozen)
        self.assertEqual(g.prior_recovery.FIRST, 30)
        self.assertEqual(g.prior_recovery.OUTPUTS[g.D2], 'artifacts/research/reviewer_round2_experiment_d_v1/d2_recovery_v1')

    def test_freshness_does_not_extend_expiry_or_initial_cutoff(self):
        with patch.object(g, '_BASE_READINESS', side_effect=lambda r,*a,**k:r):
            good = {'expires_at_utc': g.FIXED_EXPIRY}
            g.validate_readiness(good, {}, now=datetime(2026, 10, 19, 10, tzinfo=timezone.utc))
            with self.assertRaises(g.AdmissionDenied):
                g.validate_readiness(good, {}, now=datetime(2026, 10, 20, tzinfo=timezone.utc))
            with self.assertRaises(g.AdmissionDenied):
                g.validate_readiness({'expires_at_utc': '2026-11-02T00:00:00Z'}, {},
                                     now=datetime(2026, 10, 19, 10, tzinfo=timezone.utc))


class Lifecycle(unittest.TestCase):
    def paths(self, temporary):
        root = Path(temporary); output = root / g.OUTPUTS[g.D2]; output.parent.mkdir(parents=True, mode=0o700)
        prior = root / 'prior/d2'; prior.mkdir(parents=True, mode=0o700)
        initial = root / 'initial/d2'; initial.mkdir(parents=True, mode=0o700)
        for p in (prior, initial):
            lock = p.parent / 'annotation_first_readiness_v1.lock'; lock.write_bytes(b''); lock.chmod(0o600)
        return root, output, prior, initial

    def test_one_pass_exact259_original_indices(self):
        with tempfile.TemporaryDirectory() as temporary:
            root, output, prior, initial = self.paths(temporary); permit = permit_fixture(root); indices=[]
            def child(p, index, out):
                indices.append(index); return {'filename':'synthetic.json','bytes':1,'sha256':'c'*64}
            with patch.object(g,'authorize_execution',return_value=permit), patch.object(g,'OLD_OUTPUT',prior), \
                 patch.object(g.prior_recovery,'OLD_OUTPUT',initial), patch.object(g,'revalidate_completion') as end, \
                 patch.dict(w._REUSED_NAMESPACE,{'run_worker':child,'verify_predecessors':lambda *a,**k:'b'*64}), \
                 patch('builtins.print'):
                w.execute(g.D2,permit['authority_sha256'])
            self.assertEqual(indices,list(range(641,900)));self.assertEqual(len(list((output/'events').iterdir())),259)
            complete=json.loads((output/'run-completed.json').read_bytes())
            self.assertEqual((complete['retained_workers'],complete['new_completed_workers'],complete['assigned_conditions']),(641,259,900))
            self.assertFalse(complete['scientific_analysis_performed']);end.assert_called_once_with(permit)
            self.assertEqual(json.loads((output/'events/000641.json').read_bytes())['previous_sha256'],'b'*64)

    def test_failure_stops_without_claiming_next_or_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,output,prior,initial=self.paths(temporary);permit=permit_fixture(root);calls=[]
            def failure(p,index,out):calls.append(index);raise PermissionError('synthetic strict check failure')
            with patch.object(g,'authorize_execution',return_value=permit),patch.object(g,'OLD_OUTPUT',prior), \
                 patch.object(g.prior_recovery,'OLD_OUTPUT',initial), \
                 patch.dict(w._REUSED_NAMESPACE,{'run_worker':failure,'verify_predecessors':lambda *a,**k:None}):
                with self.assertRaises(PermissionError):w.execute(g.D2,permit['authority_sha256'])
            self.assertEqual(calls,[641]);stopped=json.loads((output/'run-stopped.json').read_bytes())
            self.assertEqual(stopped['completed_workers'],641);self.assertEqual(stopped['new_completed_workers'],0)
            self.assertFalse((output/'run-completed.json').exists())

    def test_each_historical_lock_prevents_start(self):
        for which in ('prior','initial'):
            with self.subTest(which=which),tempfile.TemporaryDirectory() as temporary:
                root,output,prior,initial=self.paths(temporary);permit=permit_fixture(root)
                selected=prior if which=='prior' else initial
                fd=os.open(selected.parent/'annotation_first_readiness_v1.lock',os.O_RDWR)
                try:
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    with patch.object(g,'authorize_execution',return_value=permit),patch.object(g,'OLD_OUTPUT',prior), \
                         patch.object(g.prior_recovery,'OLD_OUTPUT',initial):
                        with self.assertRaises(BlockingIOError):w.execute(g.D2,permit['authority_sha256'])
                    self.assertFalse(output.exists())
                finally:os.close(fd)

    def test_new_workspace_lock_prevents_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,output,prior,initial=self.paths(temporary);permit=permit_fixture(root)
            lock=output.parent/'annotation_first_readiness_v1.lock';lock.write_bytes(b'');lock.chmod(0o600)
            fd=os.open(lock,os.O_RDWR)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with patch.object(g,'authorize_execution',return_value=permit),patch.object(g,'OLD_OUTPUT',prior), \
                     patch.object(g.prior_recovery,'OLD_OUTPUT',initial):
                    with self.assertRaises(BlockingIOError):w.execute(g.D2,permit['authority_sha256'])
                self.assertFalse(output.exists())
            finally:os.close(fd)

    def test_existing_output_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,output,prior,initial=self.paths(temporary);permit=permit_fixture(root);output.mkdir(mode=0o700)
            sentinel=output/'sentinel';sentinel.write_bytes(b'original')
            with patch.object(g,'authorize_execution',return_value=permit),patch.object(g,'OLD_OUTPUT',prior), \
                 patch.object(g.prior_recovery,'OLD_OUTPUT',initial):
                with self.assertRaises(FileExistsError):w.execute(g.D2,permit['authority_sha256'])
            self.assertEqual(sentinel.read_bytes(),b'original')

    def test_worker_index_override_cli_not_available(self):
        with self.assertRaises(SystemExit):w.main(g.D2,['--authority-sha256','a'*64,'--start-index','642'])

    def test_predecessor_indices_below641_denied(self):
        with self.assertRaises(g.AdmissionDenied):w.verify_predecessors(Path('/absent'),{},640,parent_pid=1)


class DiagnosticChecks(unittest.TestCase):
    def layout(self, temporary):
        root=Path(temporary);output=root/g.OUTPUTS[g.D2];output.mkdir(parents=True,mode=0o700)
        cell=output/'worker_000641';cell.mkdir(mode=0o700)
        path=cell/'stderr.log';path.write_bytes(b'');path.chmod(0o600)
        return root,output,path

    def test_success_calls_exact_frozen_guard_once_with_unchanged_durable_flag(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,out,path=self.layout(temporary)
            with patch.object(w,'_FROZEN_LOG_DESCRIPTOR',wraps=frozen.lifecycle.log_descriptor) as check,patch.object(g,'ROOT',root):
                actual=w.lifecycle.log_descriptor(path,durable=True)
            self.assertEqual(actual,{'bytes':0,'sha256':hashlib.sha256(b'').hexdigest()})
            check.assert_called_once_with(path,durable=True)
            self.assertEqual(list(out.glob('verification-diagnostic-*')),[])

    def test_failure_reraises_same_error_once_and_records_no_content(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,out,path=self.layout(temporary);error=PermissionError('synthetic guard failure')
            with patch.object(w,'_FROZEN_LOG_DESCRIPTOR',side_effect=error) as check,patch.object(g,'ROOT',root):
                with self.assertRaises(PermissionError) as captured:w.lifecycle.log_descriptor(path)
            self.assertIs(captured.exception,error);check.assert_called_once_with(path,durable=False)
            records=list(out.glob('verification-diagnostic-*'));self.assertEqual(len(records),1)
            record=json.loads(records[0].read_bytes())
            self.assertEqual(record['relative_artifact_path'],str(path.relative_to(root)))
            self.assertFalse(record['metadata_samples_are_exact_internal_failed_fstat_values'])
            self.assertFalse(record['artifact_contents_read_by_diagnostic']);self.assertFalse(record['automatic_retry_performed'])
            self.assertEqual(record['frozen_descriptor_calls'],1)

    def test_actual_frozen_mtime_guard_failure_is_not_relaxed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,out,path=self.layout(temporary);original=os.fstat;count=[0]
            def changing(fd):
                row=original(fd)
                if row.st_ino==path.stat().st_ino:
                    count[0]+=1
                    if count[0]==2:
                        values={k:getattr(row,k) for k in dir(row) if k.startswith('st_')}
                        values['st_mtime_ns']+=1
                        return types.SimpleNamespace(**values)
                return row
            with patch.object(g,'ROOT',root),patch.object(os,'fstat',side_effect=changing):
                with self.assertRaisesRegex(PermissionError,'Worker log changed during verification'):
                    w.lifecycle.log_descriptor(path)
            self.assertEqual(count[0],2);self.assertEqual(len(list(out.glob('verification-diagnostic-*'))),1)

    def test_diagnostic_write_failure_does_not_mask_integrity_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            root,out,path=self.layout(temporary);error=PermissionError('strict failure')
            with patch.object(w,'_FROZEN_LOG_DESCRIPTOR',side_effect=error),patch.object(g,'ROOT',root), \
                 patch.object(w._FROZEN_LIFECYCLE,'write_new',side_effect=OSError('synthetic full disk')):
                with self.assertRaises(PermissionError) as caught:w.lifecycle.log_descriptor(path)
            self.assertIs(caught.exception,error)

    def test_world_readable_symlink_or_hardlink_does_not_pass(self):
        for mutation in ('permissions','symlink','hardlink'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as temporary:
                root,out,path=self.layout(temporary)
                if mutation=='permissions':path.chmod(0o644)
                elif mutation=='symlink':
                    original=path.with_name('original');path.rename(original);path.symlink_to(original)
                else:os.link(path,path.with_name('other'))
                with patch.object(g,'ROOT',root):
                    with self.assertRaises((PermissionError,OSError)):w.lifecycle.log_descriptor(path)


class RetainedTwoSegmentProof(unittest.TestCase):
    def build(self, root, *, broken_chain=False, extra_claim=False, live_parent=False):
        output=root/'prior_output';output.mkdir(mode=0o700);(output/'events').mkdir(mode=0o700)
        values={}
        def raw_file(name,raw):
            path=output/name;path.write_bytes(raw);path.chmod(0o600)
            return {'filename':path.name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
        def save(name,value):return raw_file(name,json.dumps(value,sort_keys=True,separators=(',',':')).encode()+b'\n')
        initial={'plan_sha256':'d'*64,'completed_prefix_count':30,'remaining_count':870,
            'prefix_last_event_sha256':'b'*64,'prior_authority_sha256':'f'*64,'retained_manifest':descriptor()}
        authority={'scope_sha256':g.SCOPE_SHA,'matrix_sha256':g.MATRIX_SHA[g.D2]}
        pid=os.getpid() if live_parent else 2147483647
        if live_parent:
            text=Path(f'/proc/{pid}/stat').read_text();ticks=int(text[text.rfind(')')+2:].split()[19])
        else:ticks=123
        preflight={'authority_sha256':g.OLD_AUTHORITY_SHA,'head':g.OLD_HEAD,'matrix_sha256':g.MATRIX_SHA[g.D2],
            'scope_sha256':g.SCOPE_SHA,'root':str(g.OLD_ROOT),'document':authority,'recovery':initial,
            'preparation':{'synthetic':True}}
        preflight_saved=save('preflight.json',preflight)
        start={'parent_pid':pid,'authority_sha256':g.OLD_AUTHORITY_SHA,'matrix_sha256':g.MATRIX_SHA[g.D2],
            'workers':900,'retained_workers':30,'new_workers':870,'historical_authority_sha256':initial['prior_authority_sha256'],
            'retained_prefix_last_event_sha256':initial['prefix_last_event_sha256'],'preflight_sha256':preflight_saved['sha256']}
        save('run-started.json',start)
        cells=[{'environment_seed':i,'fit_seed':42,'panel':'original','contrast':1.0} for i in range(900)]
        model={'model_id':'synthetic-only','checkpoint':{'path':'synthetic.pt','sha256':'c'*64}}
        previous=initial['prefix_last_event_sha256']
        for index in range(30,641):
            base=f'worker_{index:06d}/';(output/base).mkdir(mode=0o700)
            identity={'operation':g.D2,'worker_index':index,'authority_sha256':g.OLD_AUTHORITY_SHA,
                'matrix_sha256':g.MATRIX_SHA[g.D2],'model_id':model['model_id'],
                'checkpoint_sha256':model['checkpoint']['sha256'],'checkpoint_path':model['checkpoint']['path'],**cells[index]}
            claim=save(base+'claim.json',{'identity':identity,'parent_pid':pid,'no_retry':True})
            begun=save(base+'started.json',{'identity':identity,'parent_pid':pid,'pid':index+200000})
            # Deliberately non-JSON bytes: any accidental result decode fails this test.
            result=raw_file(base+'result.json',b'\xffopaque-scientific-payload-never-decoded')
            complete=save(base+'completion.json',{'identity':identity,'status':'COMPLETE','episode_count':1,
                'cleanup':'CLOSED_ON_NORMAL_RETURN','result':result})
            logs={}
            for name in ('stdout.log','stderr.log'):
                description=raw_file(base+name,b'');logs[name]={k:description[k] for k in ('bytes','sha256')}
            parent=save(base+'parent_exit.json',{'identity':identity,'status':'GENERATED','exit_code':0,
                'worker_reaped':True,'timed_out':False,'cleanup_errors':[],'completion_verified':True,
                'error_class':None,'no_retry':True,'worker_pid':index+200000,'logs':logs,
                'verified':dict(zip(('claim.json','started.json','completion.json','result.json'),
                                   (claim['sha256'],begun['sha256'],complete['sha256'],result['sha256'])))})
            event=save(f'events/{index:06d}.json',{'worker_index':index,
                'previous_sha256':'a'*64 if broken_chain and index==30 else previous,'parent_exit':parent})
            previous=event['sha256']
        stopped={'status':'STOPPED_REQUIRES_AUTHOR_REVIEW','completed_workers':641,'retained_workers':30,
            'new_completed_workers':611,'last_event_sha256':previous,'error_class':'PermissionError',
            'no_retry_or_resume_within_recovery_attempt':True}
        save('run-stopped.json',stopped)
        if extra_claim:
            (output/'worker_000641').mkdir(mode=0o700);save('worker_000641/claim.json',{'forbidden':True})
        terminal={'status':'STOPPED_PRESERVE_EVIDENCE_NO_AUTOMATIC_RETRY','parent_pid':pid,'parent_reaped':True,
            'remaining_owned_processes':[],'parent_exit_code':1,'completion_marker_present':False,
            'errors':[],'no_automatic_retry':True}
        spawned={'parent_identity':{'pid':pid,'start_ticks':ticks}}
        proof={'schema':'mise.D2.second-interruption-independent-prefix-audit.v1',
            'status':'PASS_ALL_641_COMPLETED_ASSIGNMENTS_RETAINABLE','completed_workers':641,
            'all_641_honestly_retainable':True,'mismatch_count':0,
            'scientific_results_logs_annotations_or_model_payloads_decoded':False,
            'scientific_calls_tests_or_production_verifier_reruns':False,'worker_audit_pass_count':641,
            'original_completed_workers':30,'recovery_completed_workers':611,'remaining_original_assignments':259}
        rows=[{'path':str(p.relative_to(output)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
              for p in sorted(output.rglob('*')) if p.is_file()]
        manifest={'schema':'mise.D2.first-recovery-retained-attempt-manifest.v1','source_root':str(output),'entries':rows}
        plan=plan_fixture();plan['prefix_last_event_sha256']=previous
        mapping={'retained_attempt_manifest':manifest,'prefix_verification':proof,'original_authority':authority,
            'original_preflight':preflight,'original_run_started':start,'original_run_stopped':stopped,
            'prior_supervisor_exit':terminal,'prior_parent_spawned':spawned}
        for name,value in mapping.items():
            plan[name]=descriptor('synthetic/'+name+'.json');values[plan[name]['path']]=value
        plan['original_authority']['sha256']=g.OLD_AUTHORITY_SHA
        document={'recovery_plan':descriptor(g.PLAN_PATH)};values[g.PLAN_PATH]=plan
        def bound(description,*a,**k):return json.dumps(values[description['path']]).encode()
        return output,document,initial,cells,model,bound,values

    def check(self, root, fixture):
        output,document,initial,cells,model,bound,values=fixture
        with patch.object(g,'OLD_OUTPUT',output),patch.object(g,'read_bound',side_effect=bound), \
             patch.object(g.prior_recovery,'verify_recovery_inputs',return_value=initial), \
             patch.object(g.prior_recovery,'worker_model',return_value=model),patch.object(g,'queue',return_value=cells):
            return g.verify_recovery_inputs(document,root)

    def test_retains_exact641_with_two_authorities_and_opaque_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);result=self.check(root,self.build(root))
            self.assertEqual((result['completed_prefix_count'],result['remaining_count']),(641,259))
            self.assertEqual([(x['start'],x['stop_exclusive'],x['count']) for x in result['retained_segments']],[(0,30,30),(30,641,611)])

    def test_resealed_broken_event_bridge_still_denied(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            with self.assertRaisesRegex(g.AdmissionDenied,'event chain'):self.check(root,self.build(root,broken_chain=True))

    def test_extra_previously_claimed641_denied(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            with self.assertRaisesRegex(g.AdmissionDenied,'Unexpected predecessor'):self.check(root,self.build(root,extra_claim=True))

    def test_prior_live_parent_identity_denied(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            with self.assertRaisesRegex(g.AdmissionDenied,'parent process remains live'):self.check(root,self.build(root,live_parent=True))

    def test_effect_inspection_claim_invalidates_independent_prefix_proof(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);fixture=self.build(root)
            fixture[-1]['synthetic/prefix_verification.json']['scientific_results_logs_annotations_or_model_payloads_decoded']=True
            with self.assertRaisesRegex(g.AdmissionDenied,'Independent complete641'):self.check(root,fixture)


if __name__=='__main__':unittest.main()
