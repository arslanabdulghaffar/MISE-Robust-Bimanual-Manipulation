"""Frozen image embeddings plus a compact head on current or ordered causal observations."""
import functools
import json
import time
import numpy as np
import torch
from torch import nn
from PIL import Image
from collect import HERE, RAW, d4

FITS = (19453, 107099, 236887, 503821, 869713)
VARIANTS = ("M0","M1","M2","M3","M3-aux","M4")
PHASES = ("receiver_align","receiver_grasp","donor_release","donor_retract","receiver_retention")
STAGES = ("pre","stationary_jaw_reclosure","table_regrasp_to_b5")
VEC = 512+1+3
torch.set_num_threads(1)


class Encoder:
    def __init__(self):
        entry = next(e for e in d4.model_entries() if e["fit"]==42)
        self.backbone = d4.Monitor(entry,"cpu").model.visual_backbone.eval()

    @functools.lru_cache(maxsize=192)
    def embed(self,path):
        with torch.inference_mode(), Image.open(path) as im:
            x = torch.from_numpy(d4.preprocess(im)[None])
            return self.backbone(x).flatten().numpy().copy()

    def vector(self,folder,rec):
        emb=self.embed(folder/(rec["rgb"]+".png"))
        return np.r_[emb,np.float32(rec["jaw"]*20),np.array([rec["stage"]==k for k in STAGES],np.float32)]

    def features(self,folder,history,rec):
        by_phase={r["phase"]:r for r in history}
        past=[self.vector(folder,by_phase[k]) if k in by_phase else np.zeros(VEC,np.float32) for k in PHASES]
        return np.stack([self.vector(folder,rec),*past])


class Head(nn.Module):
    def __init__(self,variant):
        super().__init__()
        self.variant=variant
        self.input=nn.Linear(VEC,24)
        self.direct=nn.Linear(24*2,1)
        self.current=nn.Linear(24,1)
        self.history=nn.Linear(24,1)
        self.temporal=nn.Linear(24*len(PHASES),24)

    def forward(self,x):
        h=torch.tanh(self.input(x))
        curr=h[:,0]
        past=torch.tanh(self.temporal(h[:,1:].flatten(1)))
        if self.variant in ("M0","M1"):
            past=torch.zeros_like(past)
        return torch.cat([self.direct(torch.cat([curr,past],1)),self.current(curr),self.history(past)],1)


def score(logits,variant):
    p=logits.sigmoid()
    return p[:,1:].amin(1) if variant=="M4" else p[:,0]


def dataset(split,enc):
    records=[]
    import csv
    sources=[int(r["source"]) for r in csv.DictReader((HERE/"DATASET_MANIFEST.csv").open()) if r["split"]==split]
    for seed in sources:
        folder=RAW/split/str(seed)
        state=json.loads((folder/"source.json").read_text())
        for cond,b in state["branches"].items():
            for stage in ("pre","post"):
                r=b[stage]
                if r["valid"] is not None and (stage=="pre" or b["moved"]):
                    records.append((seed,cond,stage,r,enc.features(folder,state["history"],r)))
    return records


def tensors(rows):
    return (torch.from_numpy(np.stack([r[-1] for r in rows])),
            torch.tensor([[r[3][k] for k in ("valid","current","history")] for r in rows],dtype=torch.float32))


def calibration(scores,labels):
    # Balanced accuracy; on a tie prefer fewer invalid authorizations then higher threshold.
    curve=[]
    for t in np.r_[0,np.arange(.05,1,.05),1.000001]:
        pred=scores>=t
        tpr=pred[labels].mean() if labels.any() else 0.
        fpr=pred[~labels].mean() if (~labels).any() else 0.
        curve.append(dict(threshold=float(t),tpr=float(tpr),fpr=float(fpr),ba=float((1+tpr-fpr)/2)))
    return max(curve,key=lambda x:(x["ba"],-x["fpr"],x["threshold"])),curve


def fit(rows,val,fit_seed,variant,output):
    torch.manual_seed(fit_seed)
    x,y=tensors(rows)
    vx,vy=tensors(val)
    # One example per identical source-condition trajectory in every variant.
    # Retain all raw observations. Determine substitutions without using outcomes.
    by_case={}
    for i,(seed,condition,stage,_,_) in enumerate(rows):
        by_case.setdefault((seed,condition),{})[stage]=i
    import hashlib
    chosen=[]
    for (seed,condition),stages in by_case.items():
        use_repair=hashlib.sha256(f"D5|{seed}|{condition}".encode()).digest()[0]<128
        stage="post" if variant not in ("M0","M2") and use_repair and "post" in stages else "pre"
        if stage in stages:chosen.append(stages[stage])
    allowed=np.array(chosen)
    rng=np.random.default_rng(fit_seed)
    net=Head(variant)
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    began=time.monotonic()
    for _ in range(400):
        ix=rng.choice(allowed,64)
        logits=net(x[ix])
        loss=nn.functional.binary_cross_entropy_with_logits(logits[:,0],y[ix,0])
        if variant in ("M3-aux","M4"):
            loss+=nn.functional.binary_cross_entropy_with_logits(logits[:,1:],y[ix,1:])
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.inference_mode():
        selected,curve=calibration(score(net(vx),variant).numpy(),vy[:,0].numpy().astype(bool))
    path=output/f"{variant}_{fit_seed}.pt"
    torch.save(dict(state=net.state_dict(),threshold=selected["threshold"],variant=variant,seed=fit_seed),path)
    return dict(variant=variant,fit=fit_seed,sources=len(set(rows[i][0] for i in allowed)),
                trajectories=len(set((rows[i][0],rows[i][1]) for i in allowed)),
                unique_decision_frames=len(set(rows[i][3]["rgb"] for i in allowed)),eligible_records=len(allowed),
                updates=400,batch=64,seconds=time.monotonic()-began,threshold=selected["threshold"],
                sha256=d4.sha(path),curve=curve)


if __name__=="__main__":
    import csv,sys
    enc=Encoder()
    pilot=len(sys.argv)>1 and sys.argv[1]=="pilot"
    out=RAW/"training_pilot" if pilot else HERE/"MODEL_AND_TRAINING_CONFIGS"
    out.mkdir(exist_ok=True)
    start=time.monotonic()
    train=dataset("dev" if pilot else "train",enc)
    val=train if pilot else dataset("val",enc)
    print("features",len(train),len(val),time.monotonic()-start,flush=True)
    results=[fit(train,val,s,v,out) for s in (FITS[:1] if pilot else FITS) for v in (("M4",) if pilot else VARIANTS)]
    d4.atomic_json(out/"calibration.json",results)
    if not pilot:
        with (HERE/"TRAINING_RUNS.csv").open("w") as f:
            w=csv.DictWriter(f,[k for k in results[0] if k!="curve"],extrasaction="ignore");w.writeheader();w.writerows(results)
        features,_=tensors([r for r in train if r[3]["valid"]])
        bank=nn.functional.normalize(features[:,0,:512]).numpy()
        np.save(out/"knn.npy",bank)
        from scipy.spatial import cKDTree
        v,y=tensors(val)
        dist=cKDTree(bank).query(nn.functional.normalize(v[:,0,:512]).numpy(),k=5)[0][:,-1]
        select,_=calibration(np.exp(-dist),y[:,0].numpy().astype(bool))
        d4.atomic_json(out/"knn.json",select)
