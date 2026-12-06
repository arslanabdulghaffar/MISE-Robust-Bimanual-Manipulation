"""Record design, seed audit, provenance and precision without opening locked observations."""
import csv,hashlib,json,math,platform,subprocess,time
from collections import Counter
from pathlib import Path
import importlib.metadata
import numpy as np
from scipy.spatial import cKDTree
from collect import HERE,ROOT,RAW,d4

def cmd(*args):
    return subprocess.check_output(args,cwd=ROOT,text=True).strip()
rows=list(csv.DictReader((HERE/"DATASET_MANIFEST.csv").open()))
assert len(set(x["source"] for x in rows))==len(rows)
# Regenerate known reset parameters before physics and audit the closest pair across splits.
def coords(seed):
    rng=np.random.default_rng(int(seed))
    return rng.random(10)
nearest=10
pair=None
for a in ("dev","train","val","test","ood"):
    ar=[r for r in rows if r["split"]==a]
    others=[r for r in rows if r["split"]!=a]
    dist,ix=cKDTree([coords(r["source"]) for r in others]).query([coords(r["source"]) for r in ar])
    k=int(dist.argmin())
    if dist[k]<nearest:nearest=dist[k];pair=(ar[k]["source"],others[ix[k]]["source"])
assert nearest>.001
p=json.loads((ROOT/"eval/research/journal_strengthening_v1/d4_frozen.json").read_text())
q=json.loads((ROOT/"eval/research/journal_strengthening_v1/d2_confirmation_frozen.json").read_text())
h=set(p["seeds"]+p["development_seeds"]+q["seeds"])
assert not h.intersection(int(r["source"]) for r in rows)
(HERE/"SPLIT_AND_LEAKAGE_AUDIT.md").write_text(f"""# Lineage audit
{len(rows)} distinct source IDs and lineages. Disjoint from frozen D4 and D2 confirmation. No frame-level splits. The nearest two resets across different splits have Euclidean distance {nearest:.8f} in the ten independent unit-interval draws used for object XY offsets, mass and friction (sources {pair}). The duplicate tolerance was .001 in this normalized space. The simulator intentionally has a narrow geometry envelope, so reset distance cannot establish perceptual distinctness or independence. Every descendant retains its reset identity. Source-wise sampling and isolated environment state motivate the conditional independent-source model.
""")
bindings={}
for cfg in (p,q):
    for path,hsh in cfg["source_hashes"].items():
        current=d4.sha(ROOT/path)
        bindings[path]=dict(frozen=hsh,inspected=current,match=hsh==current)
for path in [ROOT/'paper/mise-manuscript-v0.5.md',ROOT/'paper/mise-supplement-v0.5.md',d4.REGISTRY,*ROOT.glob('docs/research/journal_strengthening*/*.zip')]:
    if HERE not in path.parents:bindings[str(path.relative_to(ROOT))]=d4.sha(path)
for r in p['models']+q['checkpoints']:
    path=ROOT/r['path'];assert d4.sha(path)==r['sha256'];bindings[r['path']]=r['sha256']
d4.atomic_json(HERE/"PROVENANCE_MANIFEST.json",dict(at=d4.utc(),checkout=str(ROOT),branch=cmd("git","branch","--show-current"),head=cmd("git","rev-parse","HEAD"),dirty=cmd("git","status","--short"),remotes=cmd("git","remote","-v"),python=platform.python_version(),hardware=cmd("nvidia-smi","-L"),versions={p:importlib.metadata.version(p) for p in ("mujoco","torch","torchvision","numpy","scipy","Pillow","PyOpenGL")},bindings=bindings,local_only="Large archives, raw records, new models and untracked sources have no verified off-host restore. Branch mechanism-v1 marks base only; working branch preserved."))
qual=json.loads((RAW/"pilot_checks/qualification.json").read_text())
dev=[json.loads(x.read_text()) for x in (RAW/"dev").glob("*/source.json")]
train=[json.loads(x.read_text()) for x in list((RAW/"train").glob("*/source.json"))[:5]]
budget=json.loads((HERE/"PILOT_BUDGET.json").read_text())
bench=json.loads((RAW/"training_pilot/calibration.json").read_text())[0]
secs=max(x["seconds"] for x in qual)
(HERE/"COMPUTE_AND_STORAGE_REPORT.md").write_text(f"""# Resource sizing before final evaluation
Four pilot resets took {min(r['elapsed'] for r in dev):.1f}–{max(r['elapsed'] for r in dev):.1f} seconds each with full compressed native snapshot. Peak process RSS {max(r['rss_kib'] for r in dev)/1024**2:.2f} GiB. Two independent re-executions exactly matched handoff history frames, initial and B5 fingerprints and the mild pre-correction record. Four P2 qualification branches took {min(r['seconds'] for r in qual):.2f}–{secs:.2f} s per branch, excluding prefix. Wrist action executed without breaking validity on both pilot sources. This shift may be benign. Training pilot used 24 records and 400 updates in {bench['seconds']:.2f} seconds. Pilot calibration reused development data purely to benchmark throughput.
 
At 19,600 cells and {secs:.2f} seconds each, five CPU workers imply {19600*secs/5/3600:.2f} hours of continuation time before prefix, I/O and inference. Six or fewer CPU workers share an eight-CPU quota and 50 GB memory. One 47,488 MiB H100 NVL partition is visible. CPU training and inference consume zero GPU-hours. Starting free space {budget['free']/1024**4:.2f} TiB, reserve 100 GiB. Four bulky pilot snapshots are retained. Reset reconstruction plus native integration arrays, controller-state fingerprints, complete history and lossless PNGs reduce representative training source storage to {sum(p.stat().st_size for p in (RAW/'train'/str(train[0]['source'])).iterdir() if p.is_file())/1024**2:.2f} MiB. Final allocation allows 20 GiB for data and receipts. Ceph free space is shared and account quota unverified.

At 400 sources the primary half-width is {100*math.sqrt(2*math.log(80)/400):.4f} pp. The 100-source secondary cohorts have pointwise half-width {100*math.sqrt(2*math.log(40)/100):.4f} pp for paired differences. Five fits do not multiply n. Keep the planned mild sample to detect large gains. Reduce secondary sham/strong to the first 100 paired sources; reserve a separate 100 for wrist displacement. No stopping or expansion for significance.
""")
d4.atomic_json(HERE/"protocol.json",dict(id="D5-B5-mechanism-v1",at=d4.utc(),master_seed=71398510,draw="Python random.sample(range(1800000000,1900000000),1204)",sources=dict(Counter(r["split"] for r in rows)),fits=[19453,107099,236887,503821,869713],primary=["M4_repair-M3-aux_repair","M4_repair-M4_stop"],condition="mild",endpoint="result.success",cap_attempts=1,ticks=7500,alpha=.025,bootstrap=dict(seed=88216,draws=10000),expected_cells=19600,stop_utc_epoch=budget["start"]+48*3600,protocol_sha256=d4.sha(HERE/"PROTOCOL_V1.md"),plan_sha256=d4.sha(HERE/"EXPECTED_RUN_CELLS.csv"),split_sha256=d4.sha(HERE/"DATASET_MANIFEST.csv")))
