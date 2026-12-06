"""Reconstruct manuscript design counts and paired effects from retained records.

Uses the Python standard library. Does not run the simulator or load a model.
Run from any directory: python code/check_design.py
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
import random

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / 'provenance/source_snapshots'
D5 = SNAP / 'evidence/journal_strengthening_mechanism_v1'


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def close(a, b):
    assert math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-10), (a, b)


for binding in json.loads((ROOT / 'provenance/SOURCE_BINDINGS.json').read_text()):
    assert hashlib.sha256((ROOT / binding['snapshot']).read_bytes()).hexdigest() == binding['sha256']

manifest = read(D5 / 'DATASET_MANIFEST.csv')
splits = Counter(r['split'] for r in manifest)
assert splits == {'dev': 4, 'train': 600, 'val': 100, 'test': 400, 'ood': 100}
assert len({r['source'] for r in manifest}) == 1204
assert len({r['lineage'] for r in manifest}) == 1204
draw = random.Random(71398510).sample(range(1800000000, 1900000000), 1204)
assert [int(r['source']) for r in manifest] == draw
freeze = json.loads((D5 / 'FINAL_FREEZE.json').read_text())
for name in ['DATASET_MANIFEST.csv', 'EXPECTED_RUN_CELLS.csv', 'PROTOCOL_V1.md', 'protocol.json']:
    assert hashlib.sha256((D5 / name).read_bytes()).hexdigest() == freeze['bindings'][name]

expected = read(D5 / 'EXPECTED_RUN_CELLS.csv')
executed = read(D5 / 'EXECUTED_RUN_CELLS.csv')
keys = ['split', 'source', 'condition', 'model', 'fit']
key = lambda r: tuple(r[k] for k in keys)
assert len(expected) == len(executed) == 19600
assert len({key(r) for r in expected}) == 19600
assert Counter(map(key, expected)) == Counter(map(key, executed))
assert {r['status'] for r in executed} == {'completed'}
assert {r['success'] for r in executed} <= {'0', '1'}
assert all(int(r['success']) == (r['independent'] == 'True') for r in executed)
conditions = Counter(r['condition'] for r in executed)
assert conditions == {'mild': 11200, 'sham': 2800, 'strong': 2800, 'wrist': 2800}
assert len({r['source'] for r in executed}) == 500
assert len({(r['source'], r['condition']) for r in executed}) == 700
groups = defaultdict(list)
for r in executed:
    groups[r['source'], r['condition']].append(r)
for group in groups.values():
    assert Counter(r['model'] for r in group) == {
        'M4_repair': 5, 'M4_stop': 5, 'M3_repair': 5, 'M3-aux_repair': 5,
        'P3': 5, 'P0': 1, 'P2': 1, 'det_history': 1}
    for model in ['M4_repair', 'M4_stop', 'M3_repair', 'M3-aux_repair']:
        assert {int(r['fit']) for r in group if r['model'] == model} == {19453,107099,236887,503821,869713}
    assert {int(r['fit']) for r in group if r['model'] == 'P3'} == {42,123,2026,3407,7777}
test = [r['source'] for r in manifest if r['split'] == 'test']
ood = {r['source'] for r in manifest if r['split'] == 'ood'}
for condition in ['sham', 'strong']:
    assert {r['source'] for r in executed if r['condition'] == condition} == set(test[:100])
assert {r['source'] for r in executed if r['condition'] == 'mild'} == set(test)
assert {r['source'] for r in executed if r['condition'] == 'wrist'} == ood

audit = read(SNAP / 'RECEIPT_INTEGRITY_AUDIT.csv')
audit = [r for r in audit if r['study'] in ['D4', 'D5', 'D2_confirmation']]
assert Counter(r['study'] for r in audit) == {'D4':3600, 'D5':19600, 'D2_confirmation':600}
for r in audit:
    assert r['nonfinite_fields'] == ''
    assert r['timeline_regressions'] == '0'
    assert r['terminal_before_decision'] == r['observation_clock_mismatch'] == 'False'
    assert r['endpoint_disagreement'] == r['potentially_affected'] == 'False'
    expected_time = .6 + math.floor(int(r['control_steps']) * 500 / 30) * .002
    assert abs(float(r['terminal_time']) - expected_time) < 1e-5
assert len({r['source'] for r in audit if r['study'] == 'D4'}) == 100
assert not {r['source'] for r in audit if r['study'] in ['D4','D2_confirmation']}.intersection(r['source'] for r in manifest)
lookup = {(r['study'],r['source'],r['condition'],r['policy'],r['fit']): int(r['success']=='True') for r in audit}

paired = read(SNAP / 'tables/SOURCE_PAIRED_EFFECTS.csv')
summary = read(SNAP / 'tables/T3_PAIRED_EFFECTS.csv')
checks = []
for row in summary:
    selected = [r for r in paired if r['claim_id'] == row['claim_id']]
    n = int(row['n_sources'])
    assert len(selected) == len({r['source'] for r in selected}) == n
    for r in selected:
        differences = json.loads(r['paired_fit_differences'])
        fits = json.loads(r['fits'])
        assert len(differences) == len(fits) == 5
        assert set(differences) <= {-1,0,1}
        close(sum(differences)/5, r['source_score'])
        if row['study'] in ['D4','D5']:
            condition = 'wrist' if row['condition'].startswith('wrist') else row['condition']
            for fit,difference in zip(fits,differences):
                values=[]
                for policy in [row['candidate'],row['reference']]:
                    if policy in ['P0','P2','det_history']:
                        f = '0' if row['study'] == 'D5' else ''
                    else:
                        f = str(fit)
                    values.append(lookup[(row['study'],r['source'],condition,policy,f)])
                assert values[0]-values[1] == difference
    mean = sum(float(r['source_score']) for r in selected)/n
    radius = math.sqrt(2*math.log(2/float(row['alpha']))/n)
    effect,lower,upper = 100*mean,100*max(-1,mean-radius),100*min(1,mean+radius)
    close(effect,row['effect_pp']);close(lower,row['ci_low_pp']);close(upper,row['ci_high_pp'])
    checks.append({'claim_id':row['claim_id'],'sources':n,'effect_pp':effect,
                   'ci_low_pp':lower,'ci_high_pp':upper,'unclipped_half_width_pp':100*radius,
                   'status':row['status']})

report = {'status':'passed','source_snapshots':17,'D5_split_counts':dict(splits),
          'D5_executed_branches':19600,'D5_unique_final_sources':500,
          'D5_source_condition_assignments':700,'branches_by_condition':dict(conditions),
          'D4_executed_branches':3600,'audited_records_checked':len(audit),
          'source_paired_rows_checked':len(paired),'paired_contrasts':checks,
          'scope':'Numerical reconstruction from retained records; no new simulation, model fit, image replay, or continuous-dynamics audit.'}
out=ROOT / 'provenance/DESIGN_CHECK.json'
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
