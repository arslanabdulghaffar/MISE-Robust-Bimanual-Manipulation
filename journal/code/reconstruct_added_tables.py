"""Reconstruct the added descriptive tables from retained branch records."""
from pathlib import Path
from collections import defaultdict
import csv
ROOT=Path(__file__).resolve().parents[1]
SNAP=ROOT/'review/results/provenance/source_snapshots/evidence'
def read(p):return list(csv.DictReader(p.open()))
def reconstruct():
    runs=read(SNAP/'journal_strengthening_mechanism_v1/EXECUTED_RUN_CELLS.csv')
    flow=read(SNAP/'journal_strengthening_d6_v1/D5_WRIST_FAILURE_FLOW.csv')
    index={(r['source'],r['fit']):r for r in runs if r['model']=='M4_repair' and r['condition']=='wrist'}
    assert len(flow)==len(index)==500
    groups=defaultdict(list)
    for r in flow:
        b=index[r['source'],r['fit']]
        for a,k in [('success','success'),('authorized','authorized'),('moved','motion')]:assert int(r[a]=='True')==int(b[k])
        assert r['post_state_evidence']==('not queried' if r['accepted']=='True' else 'matched forced branch')
        groups[r['initial_valid'],r['accepted'],r['flow']].append(r)
    labels={'initially accepted':'No added correction','motion incomplete':'Motion incomplete','motion complete state invalid':'Motion complete; invalid label','successful completion':'Motion complete; valid label'}
    order=[('True','True','initially accepted'),('True','False','motion incomplete'),('True','False','motion complete state invalid'),('True','False','successful completion'),('False','False','motion incomplete'),('False','False','motion complete state invalid'),('False','False','successful completion')]
    assert set(groups)==set(order)
    paths=[]
    for a,b,c in order:
        rs=groups[a,b,c]
        paths.append(dict(initial_label='Valid' if a=='True' else 'Invalid',first_decision='Allow' if b=='True' else 'Reject',path=labels[c],branches=len(rs),authorized=sum(r['authorized']=='True' for r in rs),completed=sum(r['success']=='True' for r in rs)))
    fixed=[]
    for model in ['M3-aux_repair','M4_repair']:
        for fit in ['19453','107099','236887','503821','869713']:
            row=dict(model=model,fit=fit)
            for cond,n in [('mild',400),('sham',100),('strong',100),('wrist',100)]:
                rs=[r for r in runs if (r['model'],r['fit'],r['condition'])==(model,fit,cond)]
                assert len(rs)==n
                row[cond+'_successes']=sum(int(r['success']) for r in rs);row[cond+'_sources']=n
            fixed.append(row)
    return {'T7_WRIST_PATHS.csv':paths,'S2_D5_FIXED_FITS.csv':fixed}
if __name__=='__main__':
    for name,rows in reconstruct().items():
        with (ROOT/'data'/name).open('w') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        print(name, len(rows),'rows reconstructed')
