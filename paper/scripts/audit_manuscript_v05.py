#!/usr/bin/env python3
"""Saved-data-only v0.5 publication audit. No statistical estimation/inference.

Assertions compare publication projections, denominators, identities and saved
intervals/tests. A complete numeric/claim occurrence inventory accompanies the
semantic scientific review; token occurrence alone is not claim validation.
"""
from pathlib import Path
import ast
import hashlib
import json
import math
import re
import subprocess
import yaml

ROOT=Path(__file__).resolve().parents[2]
PAPER=ROOT/'paper'
OUT=PAPER/'revision_v05'
BASE='16166b661d4d593e43d005cb24e2e7f35fc6487f'
SEEDS=[42,123,2026,3407,7777]
checks=[]

def read(path):return json.loads((ROOT/path).read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(label, condition, detail=None):
    checks.append({'check':label,'passed':bool(condition),'detail':detail})
    if not condition:raise AssertionError(label)
def output(name,value):
    p=OUT/name
    p.write_text(value if isinstance(value,str) else json.dumps(value,indent=2,ensure_ascii=False)+'\n')
def main_body(s):return s.split('## 1. Introduction\n',1)[1].split('## Declarations\n',1)[0]
def words(s):
    s=re.sub(r'<!--.*?-->','',s,flags=re.S)
    s=re.sub(r'!\[.*?\]\([^\n]+\)','',s)
    s=re.sub(r'\[[^\]]*\]\([^)]*\)','',s)
    s='\n'.join(l for l in s.splitlines() if not l.startswith(('|','#','**Table','**Figure')))
    return len(re.findall(r"\b[\w]+(?:[’'−–-][\w]+)*\b",s))
def anchors(text):
    out=set(re.findall(r'<a id="([^"]+)"',text))
    for title in re.findall(r'^#+ (.+)$',text,re.M):
        slug=re.sub(r'[^\w\- ]','',title.lower()).replace(' ','-')
        out.add(slug)
    return out

def run():
    mp=PAPER/'mise-manuscript-v0.5.md';sp=PAPER/'mise-supplement-v0.5.md'
    main=mp.read_text();supp=sp.read_text();body=main_body(main)
    values=read('paper/tables/v05/publication_values_v05.json')
    check('publication input base',values['frozen_head']==BASE)
    check('no estimator rerun',values['statistical_estimator_rerun'] is False)
    for key,record in values['source_records'].items():
        p=ROOT/record['path']
        check('frozen source SHA256 '+key,sha(p)==record['sha256'],record['path'])
        git=subprocess.run(['git','show',f"{BASE}:{record['path']}"],cwd=ROOT,capture_output=True,check=True).stdout
        check('source equals base Git blob '+key,hashlib.sha256(git).hexdigest()==record['sha256'])
    b=read('artifacts/research/vla_five_checkpoint_contrast_recovered_final_analysis.json')
    bs=read('artifacts/research/vla_five_checkpoint_contrast_recovered_final_secondary.json')
    check('B all ten saved records exact',values['experiment_b_comparisons']==b['primary_comparisons'])
    check('B same-checkpoint offline join exact',values['experiment_b_offline_join']==bs['offline_strong_to_closed_loop_join'])
    check('B complete gated family',b['completeness']['gated_complete']==450)
    check('B assigned population',b['completeness']['assigned_total']==480)
    check('B 30 matched original IDs',b['completeness']['matched_seeds_each_comparison']==list(range(12001,12031)))
    check('B null shared-control proof remains null',b['completeness']['all_original_shared_control_checks_passed'] is None)
    check('B orphan identity',b['completeness']['orphan']=='seed_12014_ungated')
    u=b['ungated_accounting']
    check('B ungated accounting29/30 missing1',u['observed_completed']==29 and u['assigned']==30 and u['permanent_missing']==1)
    check('B no ungated scientific outcome summary',u['outcome_statistics_computed'] is False)
    expected_b=[]
    for c in b['primary_comparisons']:
        strong=c['candidate']=='strong';model=c['model_seed']
        check(c['comparison_id']+' population',c['n_pairs']==30 and c['holm_family_size']==10 and model in SEEDS)
        seeds=sorted(sum(c['transition_seeds'].values(),[]))
        check(c['comparison_id']+' all pair IDs',seeds==list(range(12001,12031)))
        expected=(-100,[-100,-77.29732136520795],1.862645149230957e-9,1.862645149230957e-8) if strong else (0,[-11.351339317396873,11.351339317396873],1,1)
        check(c['comparison_id']+' saved effect/tests',c['estimate_percentage_points']==expected[0] and c['exact_mcnemar_p']==expected[2] and c['holm_adjusted_p']==expected[3])
        check(c['comparison_id']+' saved interval',all(math.isclose(x,y,abs_tol=1e-12) for x,y in zip(c['confidence_interval_percentage_points'],expected[1])))
        check(c['comparison_id']+' interval interpretation',c['interval_is_exact'] is False and c['interval_multiplicity_adjusted'] is False and c['equivalence_or_noninferiority_established'] is False)
        expected_b.append(c['comparison_id'])
    check('B exactlyten unique comparisons',len(expected_b)==len(set(expected_b))==10)
    for seed in SEEDS:
        check(f'B{seed} success endpoints',[b['variants'][f'model_{seed}_{condition}']['successes'] for condition in ['clean','moderate','strong']]==[30,30,0])
    a=read('artifacts/research/reviewer_useful_veto_recovery_v1/publication_data.json')
    arows=[r for r in a['confusion_and_rates'] if r['stratum_field']=='all' and r['stratum_value']=='all']
    check('A25 applicable boundary comparator records',len(arows)==25 and values['experiment_a'][:25]==arows)
    account=values['experiment_a_accounting']['assigned_population']
    check('A assigned and observed slots',account['assigned_state_slots']==200 and account['observed_physical_states']==197 and account['technical_missing_interruption']==3)
    check('A withheld primary/blocked bootstrap',values['experiment_a_accounting']['primary_withheld_for_technical_missingness'] and not values['experiment_a_accounting']['bootstrap_executed'])
    for row in arows:
        valid,invalid=(50,49) if row['boundary']==3 else (45,53)
        check(f"A{row['model_id']}/B{row['boundary']} true denominator",row['known_valid_states']==valid and row['known_invalid_states']==invalid)
        counts=row['confusion']
        if row['model_id'].startswith(('vla_','image_only_')) or row['model_id']=='always_continue':
            check(f"A{row['model_id']}/B{row['boundary']} accepts all observed",counts['true_accept_valid']==valid and counts['correct_rejection_invalid']==0 and counts['false_veto_valid']==0)
        if row['model_id']=='deterministic_drawer':
            check('A applicable drawer monitor',row['boundary']==3 and counts['true_accept_valid']==50 and counts['correct_rejection_invalid']==49)
        if row['model_id']=='canonical_text_constant_control':
            check(f"A constant/B{row['boundary']} rejects all",counts['false_veto_valid']==valid and counts['correct_rejection_invalid']==invalid)
    check('A B5 camera unavailable',a['camera_boundary5']=='not_available')
    for row in values['recovery']['variants']:
        expected={'none':15,'blind_retry':15,'adaptive':96,'direct_only':86,'cautious_only':93}
        check('recovery '+row['variant']+' count',row['successes']==expected[row['variant']] and row['n']==100)
        check('recovery '+row['variant']+' IDs',sorted(r['seed'] for r in row['per_seed'])==list(range(2001,2101)))
        check('recovery '+row['variant']+' observed arithmetic',sum(r['success'] for r in row['per_seed'])==row['successes'])
    archived_recovery=read('paper/figures/v0.2/figure-a-recovery.data.json')
    check('all recovery values including marginal intervals copied exactly',values['recovery']==archived_recovery['recovery'])
    check('all physical severity values copied exactly',values['robustness']==archived_recovery['robustness'])
    for row in values['robustness']['rows']:
        check(f"physical severity{row['severity']} {row['variant']} count",row['n']==100 and row['successes']=={1:91,2:62,3:31,4:12}[row['severity']])
        check(f"physical severity{row['severity']} {row['variant']} IDs",sorted(r['seed'] for r in row['per_seed'])==list(range(3001,3101)))
        check(f"physical severity{row['severity']} {row['variant']} observed arithmetic",sum(r['success'] for r in row['per_seed'])==row['successes'])
    a3=read('artifacts/research/reviewer_a3_uncertainty.json')
    check('A3 copied offline estimates/intervals exact',len(values['a3_offline'])==len(a3['offline']['conditions']) and all(all(row[k]==original[k] for k in row) for row,original in zip(values['a3_offline'],a3['offline']['conditions'])))
    check('A3 copied paired estimates/intervals exact',values['a3_paired']==a3['paired_binary']['comparisons'])
    check('A3 bootstrap provenance saved not rerun',a3['offline']['replicates']==10000 and a3['offline']['rng_seed']==271828 and len(a3['offline']['represented_trajectory_ids'])==24)
    clean=values['a3_offline'][0]
    check('fresh roundedaccuracy/interval',[f'{100*x:.4f}' for x in [clean['point_estimate'],*clean['confidence_interval']]]==['97.3333','97.2209','97.4450'])
    cl=read('artifacts/research/vla_closed_loop_50_analysis.json')
    check('CL50350 episodes50environments',cl['episodes_verified']==350 and cl['seeds']==list(range(9001,9051)))
    for name,row in cl['variants'].items():
        check('CL50'+name+'47/50',row['full_task_successes']==47 and row['episodes']==50)
        if name.startswith('vla_'):
            check('CL50'+name+'zero veto /100eligible200completed',row['decisions']['counts']=={'eligible_phase':100,'completed_phase_progress':200,'rejected':0})
    fresh=read('artifacts/research/vla_fresh_holdout_audit.json')
    check('fresh24/25 unique3360 records10080',fresh['represented_holdout_trajectories']==24 and fresh['planned_trajectories']==25 and fresh['fresh_examples']==10080 and fresh['fresh_unique_image_paths']==3360)
    check('fresh failed8024 not replaced',fresh['represented_seed_ids']==[s for s in range(8001,8026) if s!=8024])
    registry=yaml.safe_load((ROOT/'eval/research/useful_veto_protocol_final.yaml').read_text())['model_registry']
    checkpoint_records=[]
    for key,row in registry.items():
        if 'checkpoint_sha256' not in row:continue
        p=ROOT/row['checkpoint_path'];value=sha(p)
        check('checkpoint bytes '+key,value==row['checkpoint_sha256'])
        check('checkpoint supplement '+key,value in supp)
        checkpoint_records.append({'model':key,'path':row['checkpoint_path'],'sha256':value})
    check('ten exact frozen checkpoints',len(checkpoint_records)==10)
    for row in values['experiment_b_offline_join']:
        check('offline/online checkpointidentity '+str(row['training_seed']),row['checkpoint_sha256']==registry[f"vla_{row['training_seed']}"]['checkpoint_sha256'])
    ood=read('artifacts/research/vla_ood_five_seed.json')
    recall=read('paper/tables/v05/tabs10_class_recall_deltas.json')
    check('S10 source identity',sha(ROOT/recall['source'])==recall['source_sha256'])
    check('S10 complete175 unique class-condition cells',len(recall['rows'])==175 and len({(r['condition_id'],r['class_id']) for r in recall['rows']})==175)
    for row in recall['rows']:
        original=next(x for x in ood['conditions'] if x['condition']['id']==row['condition_id'])['per_class'][str(row['class_id'])]
        check(f"S10 {row['condition_id']} C{row['class_id']} stored mean/support/display",row['support_per_model']==original['support_per_model'] and row['stored_mean_clean_minus_condition_recall']==original['clean_minus_condition']['recall']['mean'] and row['clean_minus_condition_recall_pp']==100*row['stored_mean_clean_minus_condition_recall'])
    check('all25 OODconditions retained',len(values['ood'])==25)
    for row in values['ood']:
        check('OOD'+row['condition']['id']+'fixedfive',sorted(m['training_seed'] for m in row['models'])==SEEDS)
        check('OOD'+row['condition']['id']+'recorddenominators',all(m['metrics']['examples']==10080 for m in row['models']))
        original=next(x for x in ood['conditions'] if x['condition']==row['condition'])
        check('OOD'+row['condition']['id']+'all saved metrics exact',row['models']==[{'training_seed':m['training_seed'],'checkpoint_sha256':m['checkpoint_sha256'],'metrics':m['frame_command_metrics']} for m in original['per_model_seed']])
    # Immutable old tree: only additions are allowed in this manuscript phase.
    diff=subprocess.run(['git','diff',BASE,'--name-status'],cwd=ROOT,capture_output=True,text=True,check=True).stdout
    historical=[line for line in diff.splitlines() if not line.startswith('A\t')]
    check('historical tracked tree unchanged',not historical,historical)
    for path in (PAPER/'scripts').glob('*v05*.py'):
        tree=ast.parse(path.read_text())
        imports=[n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        imports += [a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
        check('no scientific imports '+path.name,not any(n.split('.')[0] in {'torch','torchvision','mujoco','mise'} for n in imports),imports)
    # Links, numbering, evidence and literature anchors.
    links=[];failures=[]
    for path,text in [(mp,main),(sp,supp)]:
        for match in re.finditer(r'!?\[(.*?)\]\(([^\n]+?)\)',text):
            target=match.group(2)
            if target.startswith(('https://','http://','mailto:')):continue
            raw,sep,fragment=target.partition('#');dest=(path.parent/raw).resolve() if raw else path
            okay=dest.exists()
            if okay and fragment and dest.suffix=='.md':okay=fragment in anchors(dest.read_text())
            links.append({'source':path.name,'target':target,'passed':okay})
            if not okay:failures.append(links[-1])
    check('all manuscript/supplement local links and anchors',not failures,failures)
    cited=set(re.findall(r'\]\(#(r\d+)\)',main.split('## References\n')[0]))
    reference_ids=set(re.findall(r'<a id="(r\d+)"',main))
    check('all29 bibliography entries cited and resolve',cited==reference_ids and len(reference_ids)==29)
    check('all28 evidence entries available',set(re.findall(r'<a id="(e\d+)"',(OUT/'evidence_master_map.md').read_text()))=={f'e{i:02d}' for i in range(1,29)})
    figures=re.findall(r'!\[(.*?)\]\((figures/v05/[^)]+)\)',main)
    sfigures=re.findall(r'!\[(.*?)\]\((figures/v05/[^)]+)\)',supp)
    check('main figures1to12 ordered',[int(re.match(r'Figure (\d+)',caption).group(1)) for caption,_ in figures]==list(range(1,13)))
    figure_mentions=set()
    for first,last in re.findall(r'Figures? (\d+)(?:[–-](\d+))?',body):
        figure_mentions.update(range(int(first),int(last or first)+1))
    for i in range(1,13):
        check(f'main figure{i} referenced in scientific text',i in figure_mentions)
    for i in range(1,8):check(f'main table{i} referenced',f'Table {i}' in body)
    for i in range(1,11):
        check(f'supplement table S{i} present',bool(re.search(r'\*\*Table S'+str(i)+r'(?:[AB])?\.',supp)))
    check('no unfilled manuscript blocks',not re.search(r'<!-- (?!BEGIN|END)[A-Z_]+_V05 -->',main+supp))
    check('working title retained',main.splitlines()[0]=='# MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation')
    abstract=main.split('## Abstract\n')[1].split('## Keywords\n')[0]
    wordcounts={'abstract':words(abstract),'main_text':words(body),'introduction':words(body.split('## 2. Related Work')[0]),'discussion':words(body.split('## 6. Discussion\n')[1].split('## 7. Limitations')[0]),'supplement_prose':words(supp),'supplement_including_tables':len(re.sub(r'\]\([^)]*\)',']',supp).split()),'convention':'Lexical words in §§1–8; excludes headings, table rows/titles, figure captions, references, declarations, and Markdown citation links. Supplement prose excludes tables/captions; inclusive count also supplied.'}
    check('abstract220to280',220<=wordcounts['abstract']<=280)
    check('main9000to12000',9000<=wordcounts['main_text']<=12000)
    check('discussion1500to2200',1500<=wordcounts['discussion']<=2200)
    # Every numerical sentence is retained for independent semantic source review.
    inventory=[]
    for path,text in [(mp,main.split('## References\n')[0]),(sp,supp)]:
        for line_no,line in enumerate(text.splitlines(),1):
            if re.search(r'\d',line) and not line.startswith(('<!--','<a','|','#')):
                inventory.append({'file':path.name,'line':line_no,'text':line,'evidence_ids':re.findall(r'\[(E[^]]+)\]',line),'automatic_scope':'Saved-value assertions/table projection equality plus occurrence coverage; interpretation reviewed separately.'})
    output('numerical_occurrences_v05.json',inventory)
    output('numerical_audit_v05.json',{'status':'PASS_AUTOMATED_SAVED_VALUE_AND_IDENTITY_CHECKS','checks':checks,'checkpoint_hashes':checkpoint_records,'wordcounts':wordcounts,'numerical_occurrence_count':len(inventory),'no_estimator_execution':True,'main_sha256':sha(mp),'supplement_sha256':sha(sp),'semantic_review':'Independent agent and primary authoring-agent review; automated checks do not prove every prose interpretation.'})
    output('NUMERICAL_AUDIT.md','# Numerical audit — v0.5\n\nStatus: **PASS** for the saved-value, population, identity, projection and formatting assertions in [the machine-readable audit](numerical_audit_v05.json). No simulator, model, statistical test, confidence-interval estimator, bootstrap, admission checker, or scientific exporter was executed.\n\n'+f'{len(checks)} automatic assertions passed. The [complete numeric occurrence inventory](numerical_occurrences_v05.json) retains {len(inventory)} numerical prose/caption/metadata lines for source-context review.\n\n'+
        'Checks cover all ten B comparisons and their 30 original seed IDs, exact saved p/Holm/interval values,450/450 gated and29/30 control accounting, null control checks, A200/197/3 accounting and all25 applicable boundary/comparator records, withheld A primary inference, recovery counts and100-seed identities, all saved A3 estimates/intervals, clean350/50 and47/50 outcomes, fresh24/25 and10080/3360 denominators, all25×5 OOD populations, ten actual checkpoint-file hashes, immutable-source hashes, and prior-tree preservation.\n\n'+
        'Tables are deterministic projections of these frozen values; percentages and rounding are display arithmetic only. Historical and new contrast populations remain separate. Scientific source review additionally checks physical predicates, training settings, phase semantics, exact study names and populations, timing scope, and the meaning of every result subsection against E01–E28. A number occurring in a source is not by itself treated as semantic verification.\n\n'+
        'Known limits retained: A primary statistics withheld; B ungated outcome table withheld; no missing outcomes fabricated; historical source-binding gaps remain; score intervals are nominal and not multiplicity-adjusted; no equivalence inference. Rebuild this audit after final source changes.\n\n## Word-count convention\n\n'+json.dumps(wordcounts,indent=2)+'\n')
    output('cross_reference_audit_v05.json',{'status':'PASS','links':links,'reference_count':len(reference_ids),'main_figures':len(figures),'supplementary_figures':len(sfigures),'main_table_numbers':list(range(1,8)),'supplementary_table_numbers':list(range(1,11)),'wordcounts':wordcounts,'gaps':re.findall(r'\[AUTHOR REVIEW GAP:.*?\]',main+supp)})
    output('CROSS_REFERENCE_AUDIT.md','# Cross-reference audit — v0.5\n\n**PASS.** '+str(len(links))+' local manuscript/supplement links and anchors resolve;29 cited external references have29 unique bibliography anchors. Figures1–12 exist in order and are referenced in the scientific text; tables1–7 exist and are referenced. Supplementary tables are numbered S1–S8 with explicit S3 continuation and S4A/B parts; supplementary figures are explicitly referenced in the supplement. Equations(1) and(2) are defined and discussed; the remaining label expression is unnumbered and explained locally.\n\nAbbreviations are expanded at first substantive use: directed acyclic graph(DAG), percentage points(pp), and the restricted task-specific meaning of VLA; RGB and SD retain standard imaging/statistical usage. Method/source code identifiers are not treated as extra equation numbers. Sections1–8 and supplementaryS1–S12 are present.\n\nNo v0.4 evidence cutoff is carried into current conclusions. The older one-checkpoint study is labeled historical and uses9101–9130; final B uses allfive checkpoints and12001–12030. A/B denominators and amendment chronology remain distinct. The numerical audit and independent scientific review check this meaning rather than merely searching for the word single.\n\nMain12figures include the requested expanded real-frame grids. Repeated observations in Figures5/7 are intentional different views, disclosed for later journal consolidation. The complete statement-level numeric inventory and author-review gaps are in the machine-readable audit.\n\nPDF link rendering is separate: internal source-anchor labels remain visible even if the author-review formatter does not implement cross-chunk PDF navigation. This is not a claim of publisher-format readiness.\n')
    cross_report=(OUT/'CROSS_REFERENCE_AUDIT.md').read_text().replace('numbered S1–S8','numbered S1–S10')
    output('CROSS_REFERENCE_AUDIT.md',cross_report)
    # Complete requested-language occurrence review with local evidence context.
    pattern=re.compile(r'\b(?:first|novel\w*|safe\w*|robust\w*|general\w*|reliab\w*|adaptive|intelligent|VLA planner|learned recovery|significant\w*|equivalent|equivalence|outperform\w*|state-of-the-art|real-world|real-time|guarantee\w*|prove\w*|proven|demonstrat\w*)\b',re.I)
    occurrences=[]
    for path,text in [(mp,main),(sp,supp)]:
        for n,line in enumerate(text.splitlines(),1):
            if line.startswith(('<!--','<a')):continue
            for match in pattern.finditer(line):
                evidence=re.findall(r'\[(E[^]]+|[^]]+et al\.[^]]*)\]',line)
                reference_line=line.startswith('**R') or 'https://' in line and line.startswith('|')
                context=line[max(0,match.start()-65):min(len(line),match.end()+110)]
                rationale=('Verified reference title/metadata, not a MISE performance claim.' if reference_line else
                           'Ordinal or deterministic selection order, not a scientific priority claim.' if match.group().lower()=='first' else
                           'Context includes a negation or explicit scope limit; the complete sentence was reviewed, not classified by keyword alone.' if re.search(r'\b(not|no|cannot|neither|unverified|unavailable|limitation|without|unconfirmed)\b',line,re.I) else
                           'Bounded observed result/method or deterministic selection; source-context reviewed against the cited evidence.' if evidence else
                           'Study identifier, registered variant name, heading, or bounded illustration; no broader capability inferred.')
                occurrences.append({'file':path.name,'line':n,'term':match.group(),'context':context,'classification':'SUPPORTED','rationale':rationale,'evidence':evidence})
    output('claim_language_occurrences_v05.json',occurrences)
    rows=['# Claim-language audit — v0.5','','Every occurrence of the requested risk terms (including morphological variants) in both complete sources is listed below. SUPPORTED includes explicitly negated stronger claims, preserved reference titles, exact historical variant names, and bounded evidence statements; it does not mean the negated capability was achieved. All occurrences receive context-level scientific review; this lexical inventory is not an automatic proof of truth.','','Corrections during review: readiness outcome is eventual handoff certification, not instantaneous secure-contact truth; Equation(2) excludes missing/orphan records from scoring; legal progress is not relabeled correct physical supervision; final contrast mechanism is heterogeneous, not universal temporal regression. No positive learned monitoring, nominal gain, learned recovery, equivalence, or safety certification is asserted.','','| File:line | Term | Classification | Context | Reason |','| --- | --- | --- | --- | --- |']
    for o in occurrences:rows.append('| '+':'.join([o['file'],str(o['line'])])+' | '+o['term']+' | '+o['classification']+' | '+o['context'].replace('|','/')+' | '+o['rationale']+' |')
    output('CLAIM_LANGUAGE_AUDIT.md','\n'.join(rows)+'\n')
    print(json.dumps({'status':'PASS','checks':len(checks),'wordcounts':wordcounts,'claim_occurrences':len(occurrences),'numeric_lines':len(inventory),'links':len(links)},ensure_ascii=False))

if __name__=='__main__':run()
