"""Export atomic receipts, common risk sets, finite-cohort contrasts and uncertainty."""
import csv,json,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from collect import HERE,RAW,d4

def write(name,rows):
    rows=list(rows)
    with (HERE/name).open("w") as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)

def stats(x,alpha=.05):
    x=np.asarray(x)
    m=x.mean()
    e=np.sqrt(2*np.log(2/alpha)/len(x))
    return dict(n=len(x),effect_pp=100*m,lower_pp=100*max(-1,m-e),upper_pp=100*min(1,m+e))

def analyze():
    plan=list(csv.DictReader((HERE/"EXPECTED_RUN_CELLS.csv").open()))
    cells=[];group=defaultdict(dict)
    for row in plan:
        s,c,n,f=[row[k] for k in ("source","condition","model","fit")]
        path=RAW/row["split"]/s/"closed"/f"{c}_{n}_{f}"/"receipt.json"
        x=json.loads(path.read_text()) if path.exists() else {"status":"missing"}
        ok=x["status"]=="completed"
        z=x.get("result",{})
        calls=x.get("calls",[])
        truth=calls[-1]["observation"]["valid"] if calls else None
        r=dict(**row,status=x["status"],success=int(z["success"]) if ok else "",independent=z.get("independent_success"),
               attempts=int(bool(x.get("choice"))),motion=int(bool(x.get("moved"))),restored=int(len(calls)==2 and calls[0]["observation"]["valid"] is False and truth is True),
               authorized=int(bool(x.get("authorized"))),completion_after_authorization=int(bool(x.get("authorized") and z.get("success"))),invalid_authorized=int(bool(x.get("authorized")) and truth is False),
               violations=int(bool((z.get("evaluation") or {}).get("violations"))),progress=len(z.get("completed_steps",[])),
               sim_seconds=z.get("time"),branch_seconds=x.get("elapsed"),inference_ms=sum(t["decision"]["ms"] for t in calls),
               termination=x.get("termination"),receipt_sha256=d4.sha(path) if path.exists() else "")
        cells.append(r)
        if ok:group[s,c,n][f]=r["success"]
    write("EXECUTED_RUN_CELLS.csv",cells)
    effects=[];summary=[]
    for control in ("M3-aux_repair","M4_stop"):
        values=[]
        for s in sorted({r["source"] for r in plan if r["condition"]=="mild"}):
            f=json.loads((HERE/"protocol.json").read_text())["fits"]
            a=group[s,"mild","M4_repair"];b=group[s,"mild",control]
            if len(a)!=5 or len(b)!=5:raise ValueError(f"incomplete primary {s} {control}")
            diff=[a[str(i)]-b[str(i)] for i in f]
            values.append(np.mean(diff))
            effects.append(dict(source=s,control=control,fit_differences=json.dumps(diff),effect=values[-1]))
        rng=np.random.default_rng(88216)
        lo,hi=np.quantile(rng.choice(values,size=(10000,len(values))).mean(axis=1),[.0125,.9875])*100
        summary.append(dict(control=control,**stats(values,.025),nominal_boot_lo_pp=lo,nominal_boot_hi_pp=hi))
    write("SOURCE_LEVEL_RESULTS.csv",effects);write("PRIMARY_COMPARISONS.csv",summary)
    diag=[]
    for folder in sorted([*(RAW/"test").iterdir(),*(RAW/"ood").iterdir()]):
        for r in json.loads((folder/"diagnostics.json").read_text()):
            d={k:r.get(k) for k in ("source","condition","stage","model","fit","choice","rgb","current","history","valid","accepted","prob","threshold","logits","ms")}
            d["logits"]=json.dumps(d["logits"]);diag.append(d)
    write("COMMON_STATE_PREDICTIONS.csv",diag)
    def groups(rows,keys):
        out=defaultdict(list)
        for r in rows:out[tuple(r[k] for k in keys)].append(r)
        return out.items()
    diagnostics=[]
    for key,rows in groups(diag,["condition","stage","choice","model","fit"]):
        rows=[r for r in rows if r["valid"] is not None]
        if not rows:continue
        valid=[r for r in rows if r["valid"]];invalid=[r for r in rows if not r["valid"]]
        a=sum(r["accepted"] for r in valid);b=sum(not r["accepted"] for r in invalid)
        comp=[r for r in rows if r["model"] in ("M4","M3-aux")]
        diagnostics.append(dict(zip(["condition","stage","choice","model","fit"],key))|
            dict(sources=len({r["source"] for r in rows}),valid=len(valid),accepted_valid=a,invalid=len(invalid),rejected_invalid=b,
                 current_errors=sum((json.loads(r["logits"])[1]>=0)!=r["current"] for r in comp) if comp else "",
                 history_errors=sum((json.loads(r["logits"])[2]>=0)!=r["history"] for r in comp) if comp else "",
                 component_threshold=.5,brier=np.mean([(r["prob"]-r["valid"])**2 for r in rows]),ms=np.mean([r["ms"] for r in rows])))
    write("POST_REPAIR_DIAGNOSTICS.csv",diagnostics)
    agg=[]
    for (condition,name),rows in groups(cells,["condition","model"]):
        bysource=defaultdict(list)
        for r in rows:bysource[r["source"]].append(r)
        scores=[np.mean([r["success"] for r in rr]) for rr in bysource.values()]
        rate=np.mean(scores)
        # Bernoulli source averages lie in [0,1].
        e=np.sqrt(np.log(40)/(2*len(scores)))
        agg.append(dict(condition=condition,model=name,sources=len(scores),cells=len(rows),completed=sum(r["success"] for r in rows),rate=rate,lo=max(0,rate-e),hi=min(1,rate+e),
                        **{k:sum(r[k] for r in rows) for k in ("attempts","motion","restored","authorized","completion_after_authorization","invalid_authorized","violations")},
                        **{k:np.mean([r[k] for r in rows]) for k in ("sim_seconds","branch_seconds","inference_ms","progress")}))
    write("POLICY_RESULTS.csv",agg)
if __name__=="__main__":
    from audit_calls import audit
    audit()
    analyze()
