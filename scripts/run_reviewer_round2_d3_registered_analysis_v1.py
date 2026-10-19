"""Separately authorized CPU-only D3 one-shot projections; no new robot episodes."""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse, hashlib, importlib.util, json, os, signal, stat, time
from pathlib import Path

DEPENDENCY=Path('/root/project/.mise-d1-analysis-workspace-v1/scripts/run_reviewer_round2_d1_registered_analysis_v1.py')
DEPENDENCY_SHA='779e822e75589e3e5caad93cb2e6137ccbde5d363660bba11d8c787e70944b9b'
if hashlib.sha256(DEPENDENCY.read_bytes()).hexdigest()!=DEPENDENCY_SHA:
    raise RuntimeError('Frozen D1 ingestion/utility guard changed')
_spec=importlib.util.spec_from_file_location('pinned_d1_analysis_ingestion',DEPENDENCY)
K=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(K)
for _name in ('require','canonical','same','digest','utc','timestamp','identity','read_bytes','descriptor_shape',
              'bound_bytes','bound_json','directory','write_new','clean_environment','git','github_api','verify_normal_CI'):
    globals()[_name]=getattr(K,_name)

SOURCE=K.SOURCE;SOURCE_COMMIT=K.SOURCE_COMMIT
PUBLICATION=Path('/root/project/.mise-d3-analysis-workspace-v1')
PREP=Path('/root/project/mise/artifacts/research/reviewer_round2_final_completion_analysis_preparation_v1')
INPUT_ROOT=PREP/'d3_analysis_inputs_v1'
OUTPUT=PUBLICATION/'artifacts/research/reviewer_round2_experiment_d_v1/d3_registered_analysis_v1'
GUARD_REL='scripts/run_reviewer_round2_d3_registered_analysis_v1.py'
AUTHORITY_REL='eval/research/reviewer_round2_d3_effect_analysis_authority_v1.json'
APPROVAL_REL='eval/research/reviewer_round2_d3_effect_analysis_author_approval_v1.json'
REPOSITORY=K.REPOSITORY
SCOPE={'source_seeds':list(range(14131,14181)),'boundaries':[3,5],'branches':['sham','disturbance'],
       'fit_seeds':[42,123,2026,3407,7777],'cells':['P0','P1','V0','V1','original_nonaugmented','D2_augmented'],
       'contrasts':[1.0,.8,.5,.375,.25],'observations':200,'continuations':200,'models':30,
       'prediction_conditions':30000,'projected_decisions':30000,'B5_undetermined':3,
       'decision_scope':'ONE_SHOT_THEN_SCHEDULE_ONLY_NO_LATER_LEARNED_CALLS',
       'clean_primary_descriptive_table':True,'other_four_contrasts_secondary_descriptive':True,
       'new_robot_episodes':0,'formal_hypothesis_tests':False,'scalar_safety_or_utility_metric':False}
PERMISSIONS={'D3_projection_analysis':True,'D1_effect_analysis':False,'D2_effect_analysis':False,
             'D1_inference':False,'D2_execution':False,'D3_execution':False,'training':False,
             'retries':False,'resume':False,'overwrite':False,'manuscript_changes':False,
             'generic_scientific_execution':False}
RUNTIME=K.RUNTIME
BACKUP_EVIDENCE={
    'evidence_class':'AUTHOR_CONFIRMED_INSTITUTIONAL_BACKUP',
    'existing_D1_policy_context':K.BACKUP_EVIDENCE['existing_policy'],
    'author_confirmation':K.BACKUP_EVIDENCE['author_confirmation'],
    'new_D3_analysis_risk_acceptance_by_this_separate_approval':True,
    'D1_or_D2_policy_extended_or_modified':False,'full_restore_PASS':False,
    'coverage':'NOT_INDEPENDENTLY_VERIFIED','freshness':'NOT_INDEPENDENTLY_VERIFIED',
    'access_controls':'NOT_INDEPENDENTLY_VERIFIED','restoration':'NOT_INDEPENDENTLY_VERIFIED',
    'analysis_output_coverage':'FUTURE_PENDING','new_storage_allocation_or_admin_contact':False}
TRAJECTORY_SHA='559f6fb0c7095bffbb2fdd95b68621b6016e45d01d67941810180e76e14103f2'
TRAJECTORY_SCOPE='FOUR_NONSTUDY_TWIN_CONTINUATIONS_PLUS_STATIC_SCHEDULE_ONLY_NO_LATER_MODEL_CALLS'
PROVENANCE_KEYS=set(K.PROVENANCE_KEYS)|{'trajectory_equivalence','trajectory_source_freeze',
    'continuation_outcome_seal','final_collection_accounting','final_stage1_provenance','previous_D1_seal_verification'}


def validate_authorization(authority,approval,now):
    require(set(authority)=={'schema','status','payload','payload_sha256','approval','execution_authorized'},'AUTHORITY_FIELDS_CHANGED')
    require(authority['schema']=='mise.D3.registered-projection-authority.v1'
            and authority['status']=='D3_PROJECTION_ANALYSIS_ONLY_APPROVED'and authority['execution_authorized']is False,
            'SEPARATE_D3_AUTHORITY_REQUIRED')
    p=authority['payload']
    require(set(p)=={'schema','operation','source_workspace','source_commit','publication_workspace','publication_base_commit',
        'repository','remote','ref','sources','guard','utility_dependency','input_seal','output_root','deadline_utc','runtime','scope','permissions','backup_evidence'},
        'PAYLOAD_FIELDS_CHANGED')
    require(p['schema']=='mise.D3.registered-projection-payload.v1'and p['operation']=='D3_ONE_SHOT_PROJECTION_ANALYSIS'
            and p['source_workspace']==str(SOURCE)and p['source_commit']==SOURCE_COMMIT and p['publication_workspace']==str(PUBLICATION)
            and p['repository']==REPOSITORY and p['remote']=='research'and p['ref']=='refs/heads/main'and p['output_root']==str(OUTPUT),
            'D3_SCOPE_OR_NAMESPACES_CHANGED')
    require(isinstance(p['publication_base_commit'],str)and len(p['publication_base_commit'])==40
            and all(c in '0123456789abcdef'for c in p['publication_base_commit']),'PUBLICATION_BASE_REQUIRED')
    same(p['permissions'],PERMISSIONS,'NO_OTHER_EXPERIMENT_AUTHORIZED');same(p['scope'],SCOPE,'REGISTERED_D3_SCOPE_CHANGED')
    same(p['runtime'],RUNTIME,'CPU_RUNTIME_CHANGED');same(p['backup_evidence'],BACKUP_EVIDENCE,'D3_BACKUP_RISK_ACCEPTANCE_REQUIRED')
    require(digest(p)==authority['payload_sha256'],'PAYLOAD_HASH_CHANGED')
    descriptor_shape(p['guard'],absolute=False);descriptor_shape(p['input_seal']);descriptor_shape(p['utility_dependency'])
    require(p['guard']['path']==GUARD_REL and p['input_seal']['path']==str(INPUT_ROOT/'MANIFEST.json')
            and p['utility_dependency']['path']==str(DEPENDENCY)and p['utility_dependency']['sha256']==DEPENDENCY_SHA,'BOUND_GUARD_OR_INPUT_CHANGED')
    descriptor_shape(authority['approval'],absolute=False)
    require(authority['approval']['path']==APPROVAL_REL,'APPROVAL_PATH_CHANGED')
    require(set(p['sources'])==set(K.FROZEN_SOURCES),'FROZEN_SOURCE_SET_CHANGED')
    for name,row in p['sources'].items():
        descriptor_shape({'path':name,**row},absolute=False)
        require(row['sha256']==K.FROZEN_SOURCES[name],'FROZEN_ESTIMATOR_OR_INGESTION_CHANGED')
    require(set(approval)=={'schema','payload_sha256','explicit_author_approval','source_text_utf8_exact','source_text_sha256',
                           'approved_at_utc','expires_at_utc'},'APPROVAL_FIELDS_CHANGED')
    require(approval['schema']=='mise.D3.registered-projection-author-approval.v1'and approval['explicit_author_approval']is True
            and approval['payload_sha256']==authority['payload_sha256'],'ACTUAL_SEPARATE_D3_APPROVAL_REQUIRED')
    text=approval['source_text_utf8_exact']
    require(isinstance(text,str)and text.strip()and hashlib.sha256(text.encode()).hexdigest()==approval['source_text_sha256'],
            'APPROVAL_TEXT_CHANGED')
    require(approval['expires_at_utc']==p['deadline_utc']and timestamp(approval['approved_at_utc'])<=now<timestamp(p['deadline_utc']),
            'D3_APPROVED_WINDOW_INVALID')
    return p


def validate_manifest(m):
    expected={'schema','analysis','purpose','root','created_at_utc','entries','directories','payload_files','payload_bytes','inputs','provenance',
        'trajectory_source_inventory','existing_D1_input_seal','population','trajectory_equivalence_scope','global_determinism_established',
        'scientific_trajectories_reexecuted','raw_outcomes_predictions_annotations_or_traces_decoded','scientific_effect_estimates_computed',
        'original_data_or_permissions_changed','B5_undetermined_preserved','global_annotation_complete','checkpoint_binaries_duplicated',
        'backup_transfer_or_restoration_performed','immutability_semantics'}
    require(set(m)==expected and m['schema']=='mise.D3.registered-analysis-input-seal.v1'and m['analysis']=='d3'
            and m['purpose']=='SCIENTIFIC'and m['root']==str(INPUT_ROOT),'D3_INPUT_MANIFEST_REQUIRED')
    require(m['B5_undetermined_preserved']==3 and m['global_annotation_complete']is False
            and all(m[k]is False for k in('global_determinism_established','scientific_trajectories_reexecuted',
                'raw_outcomes_predictions_annotations_or_traces_decoded','scientific_effect_estimates_computed',
                'original_data_or_permissions_changed','checkpoint_binaries_duplicated','backup_transfer_or_restoration_performed')),
            'D3_INPUT_INTEGRITY_SCOPE_CHANGED')
    same(m['population'],{'source_seeds':SCOPE['source_seeds'],'boundaries':[3,5],'branches':['sham','disturbance'],
        'observations':200,'continuations':200,'prediction_conditions':30000,'models':30,'B5_undetermined':3},'POPULATION_CHANGED')
    require(m['trajectory_equivalence_scope']==TRAJECTORY_SCOPE,'TRAJECTORY_SCOPE_CHANGED');timestamp(m['created_at_utc'])
    entries={}
    for row in m['entries']:
        require(set(row)=={'path','bytes','sha256','source_path','role','mode'}and row['mode']=='0400','INPUT_ENTRY_CHANGED')
        descriptor_shape({k:row[k]for k in('path','bytes','sha256')},absolute=False)
        require(row['path']not in entries and row['path']not in('.','MANIFEST.json')and Path(row['source_path']).is_absolute(),
                'DUPLICATE_OR_UNSAFE_INPUT')
        entries[row['path']]=row
    directories={'.'}
    for name in entries:directories.update(str(p)for p in Path(name).parents)
    require(set(m['directories'])==directories and len(m['directories'])==len(directories)
            and m['payload_files']==len(entries)and m['payload_bytes']==sum(row['bytes']for row in entries.values()),'INPUT_COUNT_CHANGED')
    require(set(m['inputs'])=={'boundary_manifest','validated_annotations','private_annotation_map','predictions','continuations'},'INPUT_KEYS_CHANGED')
    require(len(m['inputs']['predictions'])==30 and len({d['path']for d in m['inputs']['predictions']})==30,'PREDICTION_PANEL_CHANGED')
    require(PROVENANCE_KEYS<=set(m['provenance']),'D3_PROVENANCE_MISSING')
    continuations=m['inputs']['continuations']
    require(len(continuations)==200 and len({r['record_id']for r in continuations})==200
            and {(r['source_seed'],r['boundary'],r['assignment'])for r in continuations}
            =={(s,b,a)for s in SCOPE['source_seeds']for b in(3,5)for a in('sham','disturbance')},'CONTINUATION_POPULATION_CHANGED')
    descriptions=[m['inputs'][k]for k in('boundary_manifest','validated_annotations','private_annotation_map')]
    descriptions+=m['inputs']['predictions']+list(m['provenance'].values())+[m['existing_D1_input_seal']]
    for row in continuations:
        require(set(row)=={'record_id','source_seed','boundary','assignment','outcome','trace'},'OPAQUE_CONTINUATION_DESCRIPTOR_FIELDS_CHANGED')
        descriptions.extend([row['outcome'],row['trace']])
    for row in m['trajectory_source_inventory']:
        require(set(row)=={'original_relative_path','path','bytes','sha256'},'PROOF_SOURCE_DESCRIPTOR_CHANGED')
        descriptor_shape({'path':row['original_relative_path'],'bytes':row['bytes'],'sha256':row['sha256']},absolute=False)
        descriptions.append({k:row[k]for k in('path','bytes','sha256')})
    for row in descriptions:
        p=descriptor_shape(row);require(p.is_relative_to(INPUT_ROOT),'INPUT_ESCAPES_SEAL')
        relative=str(p.relative_to(INPUT_ROOT));require(relative in entries,'INPUT_NOT_SEALED')
        same({k:row[k]for k in('bytes','sha256')},{k:entries[relative][k]for k in('bytes','sha256')},'BOUND_INPUT_DIFFERS')
    for key,(size,sha)in K.FROZEN_INPUTS.items():
        row=m['inputs'][key]if key in m['inputs']else m['provenance'][key]
        require(row['bytes']==size and row['sha256']==sha,'FROZEN_INPUT_CHANGED')
    require(m['provenance']['trajectory_equivalence']['sha256']==TRAJECTORY_SHA,'REGISTERED_TRAJECTORY_PROOF_CHANGED')
    return entries,directories


def inventory():
    directory(INPUT_ROOT,0o500);files={};dirs=set()
    for parent,children,names in os.walk(INPUT_ROOT,followlinks=False):
        parent=Path(parent);directory(parent,0o500);dirs.add(str(parent.relative_to(INPUT_ROOT)))
        for child in children:directory(parent/child,0o500)
        for name in names:
            p=parent/name;s=p.lstat();require(stat.S_ISREG(s.st_mode)and s.st_uid==os.getuid()and s.st_nlink==1
                and stat.S_IMODE(s.st_mode)==0o400,'UNSAFE_SEALED_INPUT')
            files[str(p.relative_to(INPUT_ROOT))]=identity(s)
    return files,dirs


def verify_input_tree(m,seal):
    entries,dirs=validate_manifest(m);before=inventory()
    require(set(before[0])==set(entries)|{'MANIFEST.json'}and before[1]==dirs,'INPUT_INVENTORY_CHANGED')
    for name,row in entries.items():bound_bytes({'path':str(INPUT_ROOT/name),'bytes':row['bytes'],'sha256':row['sha256']},mode=0o400)
    bound_bytes(seal,mode=0o400);require(inventory()==before,'INPUT_CHANGED_DURING_VERIFICATION')


def verify_trajectory_metadata(m):
    proof=bound_json(m['provenance']['trajectory_equivalence'],mode=0o400)
    freeze=bound_json(m['provenance']['trajectory_source_freeze'],mode=0o400)
    require(proof['schema']=='mise.D.trajectory-equivalence.v1'and proof['purpose']=='NON_STUDY_COMMISSIONING'
            and proof['checker_version']==2 and proof['passed']is True and proof['source_seed']==1000003 and proof['branch_count']==4,
            'REGISTERED_NONSTUDY_TRAJECTORY_PROOF_REQUIRED')
    require(proof['scope']==TRAJECTORY_SCOPE and proof['static_metadata_only']is True and proof['checker_actual_immutable_source_passed']is True
            and all(proof[k]is False for k in('global_determinism_established','scientific_trajectories_tested','scientific_analysis',
                'new_model_or_simulator_execution','task_outcomes_aggregated','checkpoint_or_snapshot_loaded')),'TRAJECTORY_PROOF_SCOPE_CHANGED')
    require(all(proof['checks'][k]is True for k in('identical_actions','identical_physics','identical_clock','identical_evaluator','no_later_model_calls')),
            'TRAJECTORY_CHECK_MISSING')
    require(proof['source_sha256']==freeze['source_sha256']and proof['asset_sha256']==freeze['asset_sha256'],'SOURCE_FREEZE_DIFFERS')
    require(m['provenance']['trajectory_source_freeze']['sha256']==proof['source_freeze']['sha256'],'SOURCE_FREEZE_DESCRIPTOR_CHANGED')
    expected={**proof['source_sha256'],**proof['asset_sha256']}
    require(len(m['trajectory_source_inventory'])==len(expected)
            and {r['original_relative_path']:r['sha256']for r in m['trajectory_source_inventory']}==expected,'TRAJECTORY_SOURCE_BINDINGS_CHANGED')
    return {'passed':True,'sha256':TRAJECTORY_SHA,'scope':TRAJECTORY_SCOPE,
            'global_determinism_established':False,'scientific_trajectories_tested':False}


def verify_publication(authority_raw,approval_raw,p):
    directory(SOURCE,0o700);directory(PUBLICATION,0o700)
    require(Path(__file__).resolve()==PUBLICATION/GUARD_REL,'PUBLISHED_D3_GUARD_REQUIRED')
    guard_raw=bound_bytes(p['guard'],root=PUBLICATION)
    require(git(SOURCE,'rev-parse','HEAD').decode().strip()==SOURCE_COMMIT,'FROZEN_SOURCE_HEAD_CHANGED')
    head=git(PUBLICATION,'rev-parse','HEAD').decode().strip()
    require(git(PUBLICATION,'rev-parse','HEAD^').decode().strip()==p['publication_base_commit'],'REVIEWED_PUBLICATION_BASE_CHANGED')
    changed=git(PUBLICATION,'diff-tree','--no-commit-id','--name-status','-r',head).decode().splitlines()
    require(set(changed)=={'A\t'+name for name in(GUARD_REL,AUTHORITY_REL,APPROVAL_REL)},'ONLY_THREE_REVIEWED_ADDITIONS_ALLOWED')
    for name,raw in((GUARD_REL,guard_raw),(AUTHORITY_REL,authority_raw),(APPROVAL_REL,approval_raw)):
        require(git(PUBLICATION,'show',head+':'+name)==raw and read_bytes(PUBLICATION/name)==raw,'EXACT_COMMITTED_BYTES_CHANGED')
    require(git(PUBLICATION,'remote','get-url','research').decode().strip()=='https://github.com/'+REPOSITORY+'.git','PRIVATE_REMOTE_CHANGED')
    require(hashlib.sha256(read_bytes(K.GH)).hexdigest()==K.GH_SHA,'GITHUB_CLIENT_CHANGED')
    repository=github_api('');require(repository['full_name']==REPOSITORY and repository['private']is True,'PRIVATE_REPOSITORY_REQUIRED')
    require(git(PUBLICATION,'ls-remote','research','refs/heads/main').decode().split()==[head,'refs/heads/main'],'LIVE_REMOTE_HEAD_CHANGED')
    return head,verify_normal_CI(head)


def admit(authority_sha):
    require(isinstance(authority_sha,str)and len(authority_sha)==64,'EXPLICIT_AUTHORITY_HASH_REQUIRED')
    raw=read_bytes(PUBLICATION/AUTHORITY_REL);require(hashlib.sha256(raw).hexdigest()==authority_sha,'AUTHORITY_HASH_CHANGED')
    authority=json.loads(raw);approval_raw=bound_bytes(authority['approval'],root=PUBLICATION);approval=json.loads(approval_raw)
    p=validate_authorization(authority,approval,time.time());head,ci=verify_publication(raw,approval_raw,p)
    K.verify_runtime_and_sources(p);bound_bytes(p['utility_dependency'])
    bound_bytes(p['backup_evidence']['existing_D1_policy_context']);bound_bytes(p['backup_evidence']['author_confirmation'],mode=0o400)
    m=bound_json(p['input_seal'],mode=0o400);validate_manifest(m)
    require(timestamp(m['created_at_utc'])<=timestamp(approval['approved_at_utc']),'INPUTS_MUST_PRECEDE_APPROVAL')
    require(not os.path.lexists(OUTPUT),'NO_RETRY_RESUME_OR_OVERWRITE')
    return authority,m,head,ci


def attach_continuations(rows,documents,descriptors,collection_authority_sha):
    indexed={r['record_id']:r for r in rows};require(len(indexed)==len(rows),'DUPLICATE_OBSERVATION')
    require(len(documents)==len(descriptors)and len({d['record_id']for d in descriptors})==len(descriptors),'CONTINUATION_COUNT_CHANGED')
    seen=set()
    for document,expected in zip(documents,descriptors):
        rid=expected['record_id'];require(rid in indexed and rid not in seen,'UNASSIGNED_OR_DUPLICATE_CONTINUATION')
        row=indexed[rid]
        require(document['purpose']=='SCIENTIFIC'and document['protocol_sha256']==collection_authority_sha
                and document['record_id']==rid and row['split']=='final_test','CONTINUATION_AUTHORITY_OR_IDENTITY_CHANGED')
        require(all(document[k]==expected[k]==row[k]for k in('source_seed','boundary','assignment')),'CONTINUATION_BRANCH_CHANGED')
        require(document['initial_validity']==row['physical_validity']and document['failed_predicates']==row['failed_predicates']
                and document['used_for_validity_label']is False,'FUTURE_OUTCOME_CANNOT_RELABEL_INITIAL_STATE')
        require(document.get('learned_gate_calls',0)==0 and document.get('model_inference_calls',0)==0,'SCHEDULE_ONLY_CONTINUATION_CHANGED')
        # Identity/hash proof binds the trace; the projection never parses or replays it.
        trace=document['trace_artifact'];same({k:trace[k]for k in('bytes','sha256')},{k:expected['trace'][k]for k in('bytes','sha256')},'TRACE_BINDING_CHANGED')
        require('continuation'not in row,'EXISTING_CONTINUATION_OVERWRITE')
        row['continuation']=dict(document);seen.add(rid)
    require(seen==set(indexed),'UNMATCHED_OBSERVATION_OR_CONTINUATION')
    return rows


def load_project_records(m):
    # This routine is reachable only after explicit approval and exclusive claim.
    frozen,rows=K.load_analysis_records(m)
    seal=bound_json(m['provenance']['continuation_outcome_seal'],mode=0o400)
    require(seal['status']=='PASS'and seal['schema']=='mise.D.stage1.continuation-outcome-seal.v1'
            and seal['generated_branch_count']==len(seal['records'])==200,'VERIFIED_COLLECTION_SEAL_REQUIRED')
    old={r['record_id']:r for r in seal['records']}
    for row in m['inputs']['continuations']:
        require(row['record_id']in old,'CONTINUATION_NOT_IN_COLLECTION_SEAL')
        prior=old[row['record_id']]
        for key in('source_seed','boundary','assignment'):require(row[key]==prior[key],'SEALED_BRANCH_CHANGED')
        for key in('outcome','trace'):same({k:row[key][k]for k in('bytes','sha256')},{k:prior[key][k]for k in('bytes','sha256')},'COLLECTION_PAYLOAD_HASH_CHANGED')
    documents=[bound_json(r['outcome'],mode=0o400)for r in m['inputs']['continuations']]
    rows=attach_continuations(rows,documents,m['inputs']['continuations'],seal['authority_sha256'])
    require(len(rows)==200 and sum(len(r['decisions'])for r in rows)==30000,'D3_PROJECTION_POPULATION_CHANGED')
    return frozen,rows


def execute_claimed(authority,m,head,authority_sha,ci):
    p=authority['payload'];deadline=timestamp(p['deadline_utc']);require(time.time()<deadline,'D3_DEADLINE_REACHED')
    directory(OUTPUT.parent,0o700);os.mkdir(OUTPUT,0o700)
    write_new(OUTPUT/'claim.json',{'schema':'mise.D3.registered-projection-claim.v1','status':'SINGLE_ATTEMPT_CLAIMED',
        'started_at_utc':utc(),'pid':os.getpid(),'authority_sha256':authority_sha,'payload_sha256':authority['payload_sha256'],
        'publication_commit':head,'normal_CI':ci,'input_seal':p['input_seal'],'deadline_utc':p['deadline_utc'],'no_retry_resume_overwrite':True})
    def expired(_signum,_frame):raise TimeoutError('APPROVED_D3_DEADLINE_REACHED')
    previous=signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,max(.001,deadline-time.time()))
    try:
        verify_input_tree(m,p['input_seal']);validation=verify_trajectory_metadata(m)
        frozen,rows=load_project_records(m)
        result=frozen.project_d3(rows,assigned_sources=tuple(SCOPE['source_seeds']),trajectory_validation=validation)
        require(result['schema']=='mise.D.d3.projection.v1'and result['status']=='DESCRIPTIVE_PROJECTION'
                and len(result['records'])==30000 and result['accepted_projection_validation']is True
                and result['not_executed_gated_episodes']is True,'REGISTERED_PROJECTION_CONTRACT_CHANGED')
        result['provenance']={'input_seal':p['input_seal'],'source_commit':SOURCE_COMMIT,'trajectory_validation':validation,
            'existing_prediction_conditions':30000,'existing_schedule_only_continuations':200,'new_robot_episodes':0,
            'B5_undetermined_preserved':3,'global_annotation_complete':False,
            'interpretation':'One-shot decision projections using observed schedule-only suffixes; rejection is terminate-only noncompletion with unobserved hypothetical physical future.',
            'safety_or_scalar_utility_benefit_claimed':False,'no_later_learned_gate_calls':True}
        result['assigned_source_accounting']=frozen.reconcile_records(rows,tuple(SCOPE['source_seeds']))
        result['observability_accounting']=[{'record_id':row['record_id'],'source_seed':row['source_seed'],
            'boundary':row['boundary'],'assignment':row['assignment'],'annotation_complete':row['annotation_complete'],
            'observability_category':row['observability_category']}for row in rows]
        K.verify_runtime_and_sources(p);bound_bytes(p['utility_dependency']);require(time.time()<deadline,'D3_DEADLINE_REACHED')
        artifact=write_new(OUTPUT/'result.json',result)
        write_new(OUTPUT/'completion.json',{'schema':'mise.D3.registered-projection-completion.v1',
            'status':'COMPLETE_REQUIRES_INDEPENDENT_VERIFICATION','finished_at_utc':utc(),'result':artifact,
            'authority_sha256':authority_sha,'payload_sha256':authority['payload_sha256'],'publication_commit':head,
            'normal_CI':ci,'input_seal':p['input_seal'],'projection_records':30000,'observations':200,
            'existing_schedule_only_continuations':200,'new_robot_episodes':0,'B5_undetermined_preserved':3,
            'backup_restoration_independently_verified':False,'no_retry_resume_overwrite':True})
        return artifact
    except BaseException as exc:
        write_new(OUTPUT/'failure.json',{'schema':'mise.D3.registered-projection-failure.v1','status':'STOPPED_PRESERVE_EVIDENCE_NO_RETRY',
            'failed_at_utc':utc(),'error_class':type(exc).__name__,'errno':getattr(exc,'errno',None),
            'authority_sha256':authority_sha,'no_retry_resume_overwrite':True})
        raise
    finally:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authority-sha256',required=True);a=p.parse_args(argv)
    authority,m,head,ci=admit(a.authority_sha256)
    print(json.dumps(execute_claimed(authority,m,head,a.authority_sha256,ci),sort_keys=True))

if __name__=='__main__':main()
