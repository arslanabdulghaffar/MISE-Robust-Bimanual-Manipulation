#!/usr/bin/env python3
"""Mechanical v0.5 publication inclusion only; never executes scientific code.

Authored prose stays in the two new Markdown sources. Named inclusion blocks are
refreshed from versioned v0.5 tables/captions/references. Historical files are
read-only. This is a formatting operation, not an experiment or estimator.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import yaml

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'


def rebase(text, source, destination):
    def sub(m):
        target = m.group(2)
        if target.startswith(('http:', 'https:', '#', 'mailto:')):
            return m.group(0)
        base, sep, fragment = target.partition('#')
        new = os.path.relpath(source.parent / base, destination.parent)
        return m.group(1) + new + (sep + fragment if sep else '') + ')'
    return re.sub(r'(!?\[[^\]]*\]\()([^\s)]+)\)', sub, text)


def include(text, name, body, marker=None):
    begin = f'<!-- BEGIN {name} -->'
    end = f'<!-- END {name} -->'
    block = begin + '\n\n' + body.strip() + '\n\n' + end
    pattern = re.escape(begin) + r'.*?' + re.escape(end)
    if re.search(pattern, text, re.S):
        return re.sub(pattern, lambda m: block, text, flags=re.S)
    marker = marker or f'<!-- {name} -->'
    if marker not in text:
        raise ValueError(f'Missing inclusion marker {name}')
    return text.replace(marker, block)


def tables(text, dest, renumber=None):
    names = re.findall(r'<!-- TABLE: ([^>]+) -->', text)
    names += re.findall(r'<!-- BEGIN TABLE: ([^>]+) -->', text)
    for name in dict.fromkeys(n.strip() for n in names):
        source = PAPER / name
        body = source.read_text()
        if renumber and source.name in renumber:
            original, current = renumber[source.name]
            body = body.replace(f'Table {original}', f'Table {current}')
        if source.name == 'tabs04_a3_uncertainty.md':
            values=json.loads((PAPER/'tables/v05/publication_values_v05.json').read_text())
            lines=['**Table S4A. Saved offline trajectory-cluster uncertainty.**','',
                   '| Condition | Accuracy (%) | Nominal 95% interval (%) | Clean minus condition (pp) | Nominal paired interval (pp) |',
                   '| --- | --- | --- | --- | --- |']
            interval=lambda xs:'['+', '.join(f'{100*x:.4f}' for x in xs)+']'
            for row in values['a3_offline']:
                drop=row['paired_clean_minus_condition']
                lines.append(f"| {row['condition']['id']} | {100*row['point_estimate']:.4f} | {interval(row['confidence_interval'])} | {100*drop['point_estimate']:.4f} | {interval(drop['confidence_interval'])} |")
            lines += ['', 'Nominal pointwise percentile intervals over the 24 represented source trajectories, conditional on five fixed models; not simultaneous or model-population uncertainty. Clean minus itself is zero by identity, not equivalence evidence.', '']
            body='\n'.join(lines)+'\n'+body.replace('Table S4.','Table S4B.')
        text = include(text, 'TABLE: '+name, rebase(body, source, dest), '<!-- TABLE: '+name+' -->')
    return text


def checkpoint_table():
    p = ROOT / 'eval/research/useful_veto_protocol_final.yaml'
    registry = yaml.safe_load(p.read_text())['model_registry']
    rows = ['**Table S3. Frozen checkpoint identities.**', '',
            '| Model | Training seed | SHA-256 of evaluated checkpoint |',
            '| --- | --- | --- |']
    for name, entry in registry.items():
        if 'checkpoint_sha256' not in entry:
            continue
        rows.append(f"| {name} | {entry.get('training_seed', name.rsplit('_',1)[-1])} | `{entry['checkpoint_sha256']}` |")
    rows += ['', 'Source: frozen Experiment-A `model_registry`; the five multimodal hashes also match the final Experiment-B same-checkpoint offline join. These are byte identities, not an assertion that every large weight is publicly released.']
    return '\n'.join(rows)


def main():
    mp = PAPER / 'mise-manuscript-v0.5.md'
    sp = PAPER / 'mise-supplement-v0.5.md'
    manuscript = tables(mp.read_text(), mp)
    refs = (PAPER/'references-v0.5.md').read_text().split('\n',1)[1]
    manuscript = include(manuscript, 'REFERENCES_V05', refs)
    captions=[]
    for i in range(1,9):
        path=next((PAPER/'figures/v05').glob(f'fig{i:02d}_*.caption.md'))
        caption=path.read_text().strip()
        png=path.name.replace('.caption.md','.png')
        captions.append(f'![{caption}](figures/v05/{png})')
    inventory=(PAPER/'revision_v05/FRAME_INVENTORY_AND_GAPS.md').read_text()
    for label, target in re.findall(r'!\[(.*?)\]\(([^)]+)\)',inventory):
        captions.append(f'![{label}]({target.removeprefix("../")})')
    assert len(captions)==12
    manuscript=include(manuscript,'FIGURES_V05','\n\n'.join(captions))
    mapping={'tabs01_complete_study_index.md':('S1','S1'),
             'tabs02_all_ood_conditions.md':('S2','S5'),
             'tabs03_experiment_a_full.md':('S3','S6'),
             'tabs04_a3_uncertainty.md':('S4','S4'),
             'tabs05_experiment_b_mechanisms.md':('S5','S8')}
    supplement=tables(sp.read_text(),sp,mapping)
    compare=PAPER/'revision_v05/closest_work_comparison.md'
    body=compare.read_text().split('## Full authority-and-evaluation comparison\n',1)[1].split('## Primary-source anchors',1)[0]
    supplement=include(supplement,'CLOSEST_WORK_V05','**Table S2. Closest-work authority and evaluation comparison.**\n\n'+rebase(body,compare,sp))
    supplement=include(supplement,'CHECKPOINTS_V05',checkpoint_table())
    btable=(PAPER/'tables/v05/tab07_experiment_b_contrast.md').read_text().replace('Table 7.','Table S7.')
    supplement=include(supplement,'EXPERIMENT_B_TABLE_V05',btable)
    clean=json.loads((ROOT/'artifacts/research/vla_closed_loop_50_analysis.json').read_text())
    order=['ungated','oracle','vla_42','vla_123','vla_2026','vla_3407','vla_7777']
    lines=['**Table S9. Complete clean-study seed matrix (a separate population from Experiment B).**','',
           '| Environment | Ungated | Structural | 42 | 123 | 2026 | 3407 | 7777 |',
           '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for row in clean['environment_seed_outcome_matrix']:
        lines.append('| '+str(row['environment_seed'])+' | '+' | '.join('1' if row['outcomes'][v] else '0' for v in order)+' |')
    lines += ['', '1 = independently scored task success; 0 = observed physical non-success. All 350 episode records exist. Each column is 47/50 on the same 50 environment seeds, with shared failures 9004, 9007, and 9043; no learned gate rejection. These are not 350 independent environments. Source: archived `environment_seed_outcome_matrix` in `vla_closed_loop_50_analysis.json`; no outcome was reconstructed or inferred.']
    supplement=include(supplement,'CLEAN_MATRIX_V05','\n'.join(lines))
    supplementary_figures=[]
    for i in [1,2,3]:
        if i==3 and not list((PAPER/'figures/v05').glob('figs03_*.caption.md')):
            continue
        path=next((PAPER/'figures/v05').glob(f'figS{i:02d}_*.caption.md' if i<3 else 'figs03_*.caption.md'))
        png=path.name.replace('.caption.md','.png')
        supplementary_figures.append(f'![{path.read_text().strip()}](figures/v05/{png})')
    supplement=include(supplement,'SUPPLEMENT_FIGURES_V05','\n\n'.join(supplementary_figures))
    # Authored cross-references follow order of appearance, not builder filenames.
    supplement=supplement.replace('Table S2 and Figure S2 retain','Table S5 and Figure S2 retain')
    supplement=supplement.replace('Table S3 preserves every learned comparator','Table S6 preserves every learned comparator')
    supplement=supplement.replace('Table S5 preserves checkpoint-specific','Table S8 preserves checkpoint-specific')
    for path, text in [(mp,manuscript),(sp,supplement)]:
        assert not re.search(r'<!-- (?:TABLE:|[A-Z_]+_V05 -->)',text)
        path.write_text(text)
    print(json.dumps({'operation':'mechanical inclusion only','main_sha256':hashlib.sha256(mp.read_bytes()).hexdigest(),'supplement_sha256':hashlib.sha256(sp.read_bytes()).hexdigest(),'figures':12,'supplementary_figures':len(supplementary_figures)}))


if __name__=='__main__':
    main()
