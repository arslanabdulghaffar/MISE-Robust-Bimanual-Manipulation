"""Reconstruct Section 5 results from retained records, without model execution."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / 'provenance/source_snapshots'
D5 = SNAP / 'evidence/journal_strengthening_mechanism_v1'
D6 = SNAP / 'evidence/journal_strengthening_d6_v1'


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def close(a, b):
    assert math.isclose(float(a), float(b), abs_tol=1e-10, rel_tol=1e-12), (a, b)


bindings = json.loads((ROOT / 'provenance/SOURCE_BINDINGS.json').read_text())
for row in bindings:
    assert hashlib.sha256((ROOT / row['snapshot']).read_bytes()).hexdigest() == row['sha256']

# D4: derive completed motion from the recorded reassessment event. The legacy
# boundary_correction_completed flag combines later decision semantics and is
# not used as a motion-completion proxy.
d4 = []
with gzip.open(SNAP / 'D4_ORIGINAL_RECEIPTS.jsonl.gz', 'rt') as stream:
    d4 = [json.loads(line)['record'] for line in stream]
assert len(d4) == 3600
assert len({r['source'] for r in d4}) == 100
groups4 = defaultdict(list)
for row in d4:
    groups4[row['policy'], row['condition']].append(row)
restored_source_union = set()
transition_checks = []
for row in read(SNAP / 'tables/T4_D4_REPAIR_TRANSITIONS.csv'):
    selected = groups4[row['policy'], row['condition']]
    stats = Counter()
    restored_sources = set()
    for record in selected:
        moved = any(e['event'] == 'reassessment' for e in record['timeline'])
        initial = (record.get('arrival_truth') or {}).get('status')
        after = (record.get('reassessment_truth') or {}).get('status')
        restored = initial != 'valid' and after == 'valid'
        accepted = moved and record['monitor_calls'][-1]['accepted']
        stats['motions_completed'] += moved
        stats['validity_restored'] += restored
        stats['restored_and_authorized'] += restored and accepted
        stats['restored_but_stopped'] += restored and not accepted
        stats['task_completed'] += record['result']['success']
        if restored and not accepted:
            restored_sources.add(record['source'])
            if record['policy'] == 'P3':
                restored_source_union.add(record['source'])
    assert len(selected) == int(row['fit_cells'])
    assert len(restored_sources) == int(row['distinct_restored_stopped_sources'])
    for key, value in stats.items():
        assert value == int(row[key]), (row['policy'],row['condition'],key,value,row[key])
    transition_checks.append({'policy':row['policy'],'condition':row['condition'],**dict(stats)})
assert len(restored_source_union) == 94
assert sum(r['motions_completed'] for r in transition_checks if r['policy']=='P3') == 993
assert sum(r['restored_but_stopped'] for r in transition_checks if r['policy']=='P3') == 929

# D5: verify all final policy totals directly from the branch export.
d5 = read(D5 / 'EXECUTED_RUN_CELLS.csv')
assert len(d5) == 19600
assert {r['status'] for r in d5} == {'completed'}
assert len({(r['source'],r['condition'],r['model'],r['fit']) for r in d5}) == 19600
groups5 = defaultdict(list)
for row in d5:
    groups5[row['model'],row['condition']].append(row)
policies = read(D5 / 'POLICY_RESULTS.csv')
for row in policies:
    selected = groups5[row['model'],row['condition']]
    assert len(selected) == int(row['cells'])
    assert len({r['source'] for r in selected}) == int(row['sources'])
    for summary_key, cell_key in [('completed','success'),('invalid_authorized','invalid_authorized'),
                                  ('violations','violations'),('motion','motion'),('restored','restored')]:
        assert sum(int(r[cell_key]) for r in selected) == int(row[summary_key])
    close(sum(int(r['success']) for r in selected)/len(selected),row['rate'])
assert sum(int(r['invalid_authorized']) for r in groups5['M4_repair','mild']) == 35
assert sum(int(r['violations']) for r in groups5['M4_repair','mild']) == 5
assert sum(int(r['invalid_authorized']) for r in groups5['P0','mild']) == 400
assert all(int(r['success'])==0 for r in groups5['M4_stop','mild'])

# Match every displayed completion numerator, denominator, and percentage.
approved = json.loads((ROOT / 'provenance/APPROVED_TABLES.json').read_text())
names = {'P0 schedule':'P0','P1 frozen stop':'P1','P2 deterministic':'P2',
         'P3 frozen recovery':'P3','Deterministic history':'det_history',
         'M3 recovery':'M3_repair','M3-aux recovery':'M3-aux_repair',
         'M4 recovery':'M4_repair','M4 stop':'M4_stop'}
table_cells = 0
for table in [t for t in approved if t['number'] in [4,5]]:
    conditions = [s.lower() for s in table['rows'][0][1:]]
    for row in table['rows'][1:]:
        policy = names[row[0]]
        for condition, cell in zip(conditions,row[1:]):
            match = re.fullmatch(r'(\d+)/(\d+) \((\d+\.\d+)%\)',cell)
            assert match,cell
            k,n,pct = match.groups();k,n=int(k),int(n)
            if table['number']==4:
                selected=groups4[policy,condition]
                actual=sum(r['result']['success'] for r in selected)
            else:
                selected=groups5[policy,condition]
                actual=sum(int(r['success']) for r in selected)
            assert len(selected)==n and actual==k
            digits=len(pct.split('.')[1]);assert round(100*k/n,digits)==float(pct)
            table_cells+=1
assert table_cells==44

# Reconstruct Figure 4 from the common observations, retaining class denominators.
common=read(SNAP / 'COMMON_MILD_STATE_PREDICTIONS.csv')
post=[r for r in common if r['stage']=='post']
assert len({r['source'] for r in post})==400
diagnostics=[]
for row in read(SNAP / 'tables/T4_D5_COVERAGE_TRADEOFF.csv'):
    selected=[r for r in post if r['model']==row['model']]
    valid=[r for r in selected if r['valid']=='True']
    invalid=[r for r in selected if r['valid']=='False']
    av=sum(r['accepted']=='True' for r in valid)
    ai=sum(r['accepted']=='True' for r in invalid)
    assert [len(valid),len(invalid),av,ai]==[int(row[k]) for k in ['valid_decisions','invalid_decisions','accepted_valid','authorized_invalid']]
    close(100*av/len(valid),row['valid_acceptance_percent'])
    close(100*ai/len(invalid),row['invalid_authorization_percent'])
    diagnostics.append({'model':row['model'],'valid':len(valid),'accepted_valid':av,
                        'invalid':len(invalid),'authorized_invalid':ai,
                        'balanced_accuracy_percent':50*(av/len(valid)+1-ai/len(invalid))})

# Recompute the six Figure 5 effects, including their source-paired binary values.
paired=read(SNAP / 'tables/SOURCE_PAIRED_EFFECTS.csv')
audit=read(SNAP / 'RECEIPT_INTEGRITY_AUDIT.csv')
lookup={(r['study'],r['source'],r['condition'],r['policy'],r['fit']):int(r['success']=='True') for r in audit}
effects=[]
for row in read(SNAP / 'tables/T3_PAIRED_EFFECTS.csv'):
    if row['study'] not in ['D4','D5']:continue
    selected=[r for r in paired if r['claim_id']==row['claim_id']]
    assert len(selected)==int(row['n_sources'])==len({r['source'] for r in selected})
    condition='wrist' if row['condition'].startswith('wrist') else row['condition']
    for r in selected:
        diffs=json.loads(r['paired_fit_differences']);fits=json.loads(r['fits'])
        assert len(diffs)==len(fits)==5
        close(sum(diffs)/5,r['source_score'])
        for fit,diff in zip(fits,diffs):
            values=[]
            for policy in [row['candidate'],row['reference']]:
                f=('0' if row['study']=='D5' else '') if policy in ['P0','P2'] else str(fit)
                values.append(lookup[row['study'],r['source'],condition,policy,f])
            assert values[0]-values[1]==diff
    mean=sum(float(r['source_score']) for r in selected)/len(selected)
    radius=math.sqrt(2*math.log(2/float(row['alpha']))/len(selected))
    values=[100*mean,100*max(-1,mean-radius),100*min(1,mean+radius)]
    for actual,key in zip(values,['effect_pp','ci_low_pp','ci_high_pp']):close(actual,row[key])
    effects.append({'claim_id':row['claim_id'],'sources':len(selected),
                    'effect_pp':values[0],'lower_pp':values[1],'upper_pp':values[2],
                    'analysis_status':row['status']})
assert len(effects)==6

# D6 wrist paths and controlled input edits are descriptive, not new execution.
flow=read(D6 / 'D5_WRIST_FAILURE_FLOW.csv')
assert len(flow)==500
valid=[r for r in flow if r['initial_valid']=='True']
rejected=[r for r in valid if r['accepted']=='False']
assert len(valid)==460 and len({r['source'] for r in valid})==92
assert len(rejected)==454 and all(r['attempted']=='True' for r in rejected)
counts=Counter(r['flow'] for r in rejected)
assert counts=={'motion incomplete':365,'motion complete state invalid':88,'successful completion':1}
assert sum(r['success']=='True' for r in rejected if r['flow']=='motion complete state invalid')==5
assert sum(r['success']=='True' for r in flow)==22
for r in flow:
    assert int(r['success']=='True')==lookup['D5',r['source'],'wrist','M4_repair',r['fit']]
edits=read(D6 / 'FROZEN_INPUT_SENSITIVITY.csv')
edit_checks={}
for model,expected_changes in [('M1',574),('M4',713)]:
    selected=[r for r in edits if r['split']=='test' and r['model']==model and r['edit']=='stage_pre']
    assert len(selected)==5 and {r['sources'] for r in selected}=={'400'}
    assert sum(int(r['records']) for r in selected)==4000
    actual=sum(int(r['decision_changes']) for r in selected);assert actual==expected_changes
    edit_checks[model]={'changed':actual,'decisions':4000,'sources':400}

# Development screens and unresolved outcomes remain separately identified.
screen=read(SNAP / 'tables/T6_D6_SCREEN.csv')
control=next(r for r in screen if r['model']=='expanded_stage')
for row in screen:
    close((float(row['valid_acceptance'])+1-float(row['invalid_authorization']))/2,row['balanced_accuracy'])
    assert row['candidate_confirmation_executions']=='0'
    if row['model']!='expanded_stage':assert float(row['balanced_accuracy'])<float(control['balanced_accuracy'])
alignment=read(SNAP / 'tables/T6_D7_ALIGNMENT.csv')
assert len(alignment)==8 and all(float(r['ci_low'])<=0<=float(r['ci_high']) for r in alignment)
unknown=next(r for r in read(SNAP / 'tables/T6_D7_UNKNOWN_OUTCOME_BOUNDS.csv') if r['task']=='table' and r['policy']=='schedule')
assert [int(unknown[k]) for k in ['eligible_assigned','known_successes','unresolved']]==[300,177,27]
close(100*177/300,unknown['lower_percent']);close(100*(177+27)/300,unknown['upper_percent'])
coverage=read(SNAP / 'tables/T6_D7B_COVERAGE.csv')
for partition,inside in [('exploration',12),('final_check',17)]:
    rows=[r for r in coverage if r['task']=='drawer' and r['partition']==partition]
    row=next(r for r in rows if r['case']=='invalid_nonterminal_inside')
    assert int(row['distinct_sources'])==inside<int(row['minimum_required'])==20
    assert next(r for r in rows if r['case']=='valid_exposed_to_correction')['distinct_sources']=='0'
objective=read(SNAP / 'evidence/journal_strengthening_d7b_v1/CONTINUATION_TARGET_OBJECTIVE_AUDIT.csv')
assert [(int(r['scheduled_success']),int(r['invalid_nonterminal_sources'])) for r in objective]==[(78,82),(77,80)]

training=read(D5 / 'TRAINING_RUNS.csv')
assert len(training)==30 and {r['updates'] for r in training}=={'400'}
times=[float(r['seconds']) for r in training]
assert round(min(times),2)==.62 and round(max(times),2)==.84
worker_hours=sum(float(r['branch_seconds']) for r in d5)/3600
assert round(worker_hours,2)==31.58

report={'status':'passed','bound_inputs':len(bindings),'D4_original_receipts':3600,
        'D5_branch_records':19600,'completion_table_cells':table_cells,
        'D4_transitions':transition_checks,'D4_restored_stopped_unique_sources':94,
        'common_state_diagnostics':diagnostics,'paired_effects':effects,
        'initially_valid_wrist_rejection_flows':dict(counts),'stage_edit_checks':edit_checks,
        'development_screen':'Neither candidate met selection rule; no confirmation effect estimated',
        'D7_intervals_including_zero':8,'D7_table_identification_bounds_percent':[59,68],
        'head_fit_seconds_range':[min(times),max(times)],'branch_worker_hours':worker_hours,
        'scope':'Retained-record reconstruction. No simulator execution, model fitting, checkpoint replay, or continuous-dynamics verification.'}
(ROOT/'provenance/RESULTS_CHECK.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'passed','D4_original_receipts':3600,'D5_branch_records':19600,
                  'completion_cells':table_cells,'paired_contrasts':len(effects),
                  'diagnostic_models':len(diagnostics),'wrist_fit_branches':len(flow)},indent=2))
