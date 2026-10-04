"""Non-scientific v0.5 publication builder: frozen JSON projection and vector layout.

No robotics/model imports, statistical estimators, inference, simulation or training.
All intervals and p-values are copied from saved, committed analysis artifacts.
Only paper/figures/v05 and paper/tables/v05 are writable destinations.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE = "16166b661d4d593e43d005cb24e2e7f35fc6487f"
FIG = ROOT / "paper/figures/v05"
TAB = ROOT / "paper/tables/v05"
SCRIPT = "paper/scripts/build_publication_assets_v05.py"
SEEDS = [42,123,2026,3407,7777]
R = "artifacts/research/"
PATHS = {
 "recovery": "paper/figures/v0.2/figure-a-recovery.data.json",
 "b": R+"vla_five_checkpoint_contrast_recovered_final_analysis.json",
 "bs": R+"vla_five_checkpoint_contrast_recovered_final_secondary.json",
 "a": R+"reviewer_useful_veto_recovery_v1/publication_data.json",
 "a3": R+"reviewer_a3_uncertainty.json",
 "ood": R+"vla_ood_five_seed.json",
 "index": R+"master_experiment_index.json",
 "ready": R+"handoff_readiness_confirm_summary.json",
 "dwell": R+"handoff_dwell_confirm_100_analysis.json",
 "semantics": "docs/research/vla-label-and-boundary-semantics.md",
 "controller": "src/mise/full_task.py",
 "network": "src/mise/learning/vla_planner.py",
 "planner": "src/mise/planner.py",
 "a_report": "docs/research/useful-veto-study.md",
 "b_report": "docs/research/vla-five-checkpoint-contrast-recovered-final-interpretation.md",
}
COL = {"neutral": ("#F4F6F8","#343A40","#212529"),
       "verified": ("#E6F4EF","#099268","#0B5C46"),
       "learned": ("#E8EDFC","#4263EB","#2B3FA8"),
       "failure": ("#FDEDE4","#D9480F","#A03409")}
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":12,
 "axes.titlesize":15,"axes.labelsize":12,"xtick.labelsize":11,
 "ytick.labelsize":11,"svg.fonttype":"none","pdf.fonttype":42,
 "figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white",
 "axes.spines.top":False,"axes.spines.right":False,"svg.hashsalt":"mise-v05"})
SOURCES = {}
OUTPUTS = []

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def frozen(key):
 p=ROOT/PATHS[key]; data=p.read_bytes()
 archived=subprocess.run(["git","show",f"{BASE}:{PATHS[key]}"],cwd=ROOT,capture_output=True,check=True).stdout
 assert data==archived, f"Frozen input changed: {p}"
 SOURCES[key]={"path":PATHS[key],"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
 return json.loads(data) if p.suffix==".json" else data.decode()
def write(p,data):
 assert p.parent in (FIG,TAB)
 p.parent.mkdir(parents=True,exist_ok=True)
 # Rebuild only current-version generated assets, never historical evidence.
 p.write_text(data if isinstance(data,str) else json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
 OUTPUTS.append(p)
def prov(keys, selector, caption):
 return {"frozen_head":BASE,"generator":{"path":SCRIPT,"sha256":sha(ROOT/SCRIPT)},
 "sources":[SOURCES[k] for k in keys],"selectors":selector,"caption":caption,
 "new_experiment":False,"statistical_estimator_rerun":False,
 "arithmetic":"Formatting, percentages, direct count projection only; uncertainty copied unchanged."}
def savefig(fig,stem,keys,selector,caption,data=None):
 FIG.mkdir(parents=True,exist_ok=True)
 # Native publication geometry: 180 mm wide, with every text element >=8.5 pt.
 # Long interpretation footers belong in the self-contained caption, not in a
 # shrunken raster footnote. No scientific datum or panel is removed.
 scale=(180/25.4)/fig.get_figwidth()
 for footer in list(fig.texts):footer.remove()
 fig.set_size_inches(180/25.4,fig.get_figheight()*scale)
 from matplotlib.text import Text
 for txt in fig.findobj(Text):
  txt.set_fontsize(max(8.5,min(11,txt.get_fontsize()*scale)))
 files=[]
 for ext in ["svg","pdf","png"]:
  p=FIG/f"{stem}.{ext}"; kw={"dpi":210}
  if ext=="pdf":kw["metadata"]={"CreationDate":None,"ModDate":None}
  if ext=="svg":kw["metadata"]={"Date":None}
  fig.savefig(p,**kw);OUTPUTS.append(p);files.append({"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p)})
 plt.close(fig)
 write(FIG/f"{stem}.caption.md",caption+"\n")
 pp=prov(keys,selector,caption);pp["outputs"]=files
 if data is not None:write(FIG/f"{stem}.data.json",data)
 write(FIG/f"{stem}.provenance.json",pp)
def table(stem,title,headers,rows,notes,keys,selectors):
 escaped=lambda v:str(v).replace("|","/").replace("\n"," ")
 body="| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"
 body+="\n".join("| "+" | ".join(escaped(v) for v in row)+" |" for row in rows)
 write(TAB/f"{stem}.md",f"**{title}**\n\n{body}\n\n{notes}\n")
 write(TAB/f"{stem}.json",{"title":title,"headers":headers,"rows":rows,"notes":notes})
 out=io.StringIO();w=csv.writer(out);w.writerow(headers);w.writerows(rows);write(TAB/f"{stem}.csv",out.getvalue())
 write(TAB/f"{stem}.provenance.json",prov(keys,selectors,notes))
def box(ax,x,y,w,h,title,body="",kind="neutral",fs=13,titlefs=15):
 fill,border,color=COL[kind]
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.006,rounding_size=0.008",linewidth=2 if kind!="neutral" else 1.5,edgecolor=border,facecolor=fill,zorder=2))
 ax.text(x+w/2,y+h*(.80 if body else .52),title,ha="center",va="center",weight="bold",fontsize=titlefs,color=color,zorder=3)
 if body:ax.text(x+w/2,y+h*.34,body,ha="center",va="center",fontsize=fs,color=color,zorder=3,linespacing=1.4)
def arrow(ax,a,b,label=None,dashed=False,color="#495057",rad=0):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=14,linewidth=1.5 if not dashed else 1,linestyle="--" if dashed else "-",color=color,connectionstyle=f"arc3,rad={rad}",zorder=1))
 if label:ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.018,label,fontsize=10,ha="center",color=color,bbox={"facecolor":"white","edgecolor":"none","pad":1})
def canvas(w=16,h=7):
 fig,ax=plt.subplots(figsize=(w,h));fig.subplots_adjust(0,0,1,1);ax.set(xlim=(0,1),ylim=(0,1));ax.axis("off");return fig,ax
def panel(ax,title):ax.set_title(title,loc="left",pad=16,weight="bold");ax.grid(axis="x",alpha=.18);ax.set_axisbelow(True)
def ci_text(interval,scale=1,digits=2):return "["+", ".join(f"{x*scale:.{digits}f}" for x in interval)+"]"
def ptext(x):return "1" if x==1 else f"{x:.9g}"

def main():
 d={k:frozen(k) for k in PATHS};rec=d['recovery']['recovery'];rob=d['recovery']['robustness'];b=d['b'];bs=d['bs'];a=d['a'];a3=d['a3'];ood=d['ood']
 mon=[r for r in a['confusion_and_rates'] if r['stratum_field']=='all' and r['stratum_value']=='all']
 assert len(mon)==25 and a['camera_boundary5']=='not_available'
 # This is a presentation-only N/A row, not an invented comparator decision.
 na={"model_id":"deterministic_drawer","boundary":5,"stratum_field":"all","stratum_value":"all","presentation_only":"not_available copied from camera_boundary5","rates":{},"rate_count_pairs":{}}
 for metric in ['valid_state_acceptance_rate','false_veto_rate','invalid_state_rejection_rate','inappropriate_continuation_rate']:
  na['rates'][metric]=None;na['rate_count_pairs'][metric]={"numerator":None,"denominator":None}
 mon.append(na)
 for s in SEEDS:
  assert [b['variants'][f'model_{s}_{c}']['successes'] for c in ['clean','moderate','strong']]==[30,30,0]
 assert len(b['primary_comparisons'])==10
 assert b['completeness']['gated_complete']==450

 # Figure 1: authority graph, with inference at left, constrained control above,
 # execution/verification loop in center and evaluation-only lower branch.
 fig,ax=canvas(16,8)
 ax.text(.025,.989,"MISE: separate inference, control and evaluation",fontsize=23,weight='bold',va='top')
 box(ax,.025,.61,.17,.23,"INPUTS",'“Set the table.”\noverhead RGB',fs=17,titlefs=18)
 box(ax,.235,.455,.255,.405,"LEARNED GATE",'B only: gate-RGB contrast\nResNet-18 image encoder\nToken embeddings\nMasked mean text\nFusion MLP → 7 classes\n0 (WAIT): no authorization',kind='learned',fs=15,titlefs=17)
 box(ax,.545,.745,.19,.13,"VALIDATED DAG",'eligible phase eₜ',kind='verified',fs=14,titlefs=16)
 box(ax,.54,.39,.20,.27,"AUTHORIZATION",'zₜ + completed cₜ\nLₜ: eₜ or defined cₜ\naₜ: accept / veto',kind='verified',fs=14,titlefs=17)
 box(ax,.79,.39,.185,.29,"DETERMINISTIC\nEXECUTOR",'arm A  /  arm B\nshared handoff',fs=15,titlefs=16)
 box(ax,.785,.10,.19,.18,"VERIFICATION",'RGB / bookkeeping\nnot contact-certified',kind='verified',fs=12,titlefs=14)
 box(ax,.54,.075,.20,.18,"BOUNDED RECOVERY",'fixed-score registry\ncorrect → reverify',kind='failure',fs=14,titlefs=15)
 box(ax,.025,.09,.295,.20,"PHYSICS EVALUATOR",'independent contacts / retention\nplacement / collision scoring',kind='learned',fs=14,titlefs=14)
 arrow(ax,(.195,.73),(.235,.73))
 ax.plot([.12,.12,.88],[.846,.901,.901],color='#495057',lw=1.5,zorder=1)
 arrow(ax,(.88,.901),(.88,.686))
 ax.text(.53,.907,'unchanged RGB → localization',fontsize=10,color='#495057',ha='center',va='bottom')
 arrow(ax,(.49,.59),(.54,.59),'zₜ')
 arrow(ax,(.64,.745),(.64,.66),'eₜ')
 arrow(ax,(.74,.54),(.79,.54),'accept')
 arrow(ax,(.882,.39),(.882,.28))
 arrow(ax,(.785,.17),(.74,.17))
 arrow(ax,(.74,.24),(.80,.39),color='#D9480F')
 ax.text(.765,.28,'retry',fontsize=10,color='#D9480F',ha='center',bbox={'facecolor':'white','edgecolor':'none','pad':1})
 arrow(ax,(.785,.25),(.72,.39),rad=.30)
 ax.text(.713,.345,'cₜ',fontsize=10,color='#495057',ha='center',bbox={'facecolor':'white','edgecolor':'none','pad':1})
 ax.plot([.975,.985,.34],[.42,.315,.315],color='#868E96',lw=1,linestyle='--',zorder=1)
 arrow(ax,(.34,.315),(.32,.20),dashed=True,color='#868E96')
 ax.text(.47,.282,'evaluation only',fontsize=10,color='#868E96',ha='center',bbox={'facecolor':'white','edgecolor':'none','pad':1})
 arrow(ax,(.54,.425),(.44,.32),'veto',color='#D9480F')
 ax.text(.395,.345,'STOP / FAIL',ha='center',fontsize=15,color='#A03409',weight='bold',bbox={'facecolor':'white','edgecolor':'none','pad':1})
 ax.text(.882,.421,'continue / complete',ha='center',fontsize=10,color='#212529')
 ax.text(.025,.027,'Blue: inference / measurement     Green: constrained / verified     Orange: recovery / failure',fontsize=12,color='#495057')
 caption="Figure 1. MISE authority boundaries. The network observes RGB and the full task instruction; graph/bookkeeping supplies the legal set only after prediction. The B-only contrast transformation is placed on the learned gate's RGB path before visual encoding; task text and the deterministic controller's camera stream remain unchanged. The deterministic executor retains motor authority. Online camera checks and commanded-step bookkeeping are weaker than independent contact-based physical certification. Bounded recovery is deterministic. The physics evaluator receives execution evidence and supplies no input to the learned gate. The graph validator is specialized to the supported table-setting schedule, not arbitrary task-and-motion planning."
 savefig(fig,'fig01_mise_architecture',['controller','network','planner','semantics','b_report'],['FullTaskController.advance / _verify_step','VLAPlanner.forward','validate_full_plan','Registered secondary findings and limits: gate-only contrast'],caption)

 # Figure 2: actual dependency DAG separately from total execution schedule.
 fig,ax=canvas(15,6.6)
 ax.text(.025,.95,'A  Symbolic prerequisite DAG',fontsize=19,weight='bold')
 nodes={1:(.07,.63,'Drawer','A'),3:(.29,.63,'Retrieve spoon','A'),4:(.51,.63,'Handoff','A + B'),5:(.75,.63,'Spoon right','B'),6:(.29,.38,'Fork left','A'),2:(.51,.38,'Plate center','A'),7:(.75,.38,'Mug upper-right','B')}
 for n,(x,y,label,arm) in nodes.items():box(ax,x,y,.18,.16,f'{n}  {label}',f'Arm {arm}',kind='verified' if n==4 else 'neutral',fs=14,titlefs=15)
 for x,y in [(1,3),(3,4),(4,5)]:arrow(ax,(nodes[x][0]+.18,nodes[x][1]+.08),(nodes[y][0],nodes[y][1]+.08))
 arrow(ax,(.16,.63),(.29,.46),'1 → 6')
 ax.text(.025,.28,'B  Registered execution phases (not extra DAG edges)',fontsize=19,weight='bold')
 labs=['1 ∥ 7\nArms A / B','2\nA: plate','3\nA: retrieve','4\nA + B','5\nB: spoon','6\nA: fork']
 for i,lab in enumerate(labs):
  x=.035+i*.16;box(ax,x,.047,.142,.17,f'Gate {i+1}',lab,kind='verified' if i==3 else 'neutral',fs=11,titlefs=12)
  if i<5:arrow(ax,(x+.142,.13),(x+.16,.13))
 savefig(fig,'fig02_task_dag',['semantics','controller','planner'],['Schedule-specific DAG scope note','_SIGNATURES','validate_full_plan'],'Figure 2. Prerequisite edges (top) are distinct from the registered execution order (bottom). Actual symbolic edges are 1→3, 3→4, 4→5 and 1→6; plate and mug nodes have no prerequisite. Drawer and mug execute concurrently at the first gate call. Handoff synchronizes arms A and B. Node 7 does not create a seventh classifier class or call. Early veto or physical failure can prevent later calls.')

 # Figure 3: explicitly distinguish classifier target from authorization.
 fig,ax=canvas(15,6.2)
 ax.text(.025,.94,'A  Task-specific progress inference',fontsize=20,weight='bold')
 box(ax,.035,.59,.20,.22,'RGB image Iₜ','ResNet-18 features',kind='learned',fs=13)
 box(ax,.035,.26,.20,.23,'Instruction x','tokens → embeddings\nmasked mean (no order)',kind='learned',fs=13)
 box(ax,.28,.43,.16,.26,'Fusion MLP','7-way output\nzₜ ∈ {0, …, 6}',kind='learned',fs=15)
 arrow(ax,(.235,.70),(.28,.60));arrow(ax,(.235,.375),(.28,.49))
 ax.text(.035,.13,'0: command-mismatch WAIT → veto\n1–6: active phases, not motor commands',fontsize=12)
 ax.axvline(.49,.08,.92,color='#CED4DA',lw=1.5)
 ax.text(.53,.94,'B  Graph-constrained authorization',fontsize=20,weight='bold')
 box(ax,.54,.61,.41,.20,'Legal set Lₜ = {eₜ} ∪ {cₜ if defined}','eₜ: eligible phase  •  cₜ: latest completed phase\nGraph and history are NOT network inputs',kind='verified',fs=14)
 arrow(ax,(.745,.61),(.745,.47))
 box(ax,.56,.28,.37,.18,'Accept iff zₜ ∈ Lₜ','Accept prepares eₜ, NOT the predicted zₜ',kind='verified',fs=14)
 ax.text(.54,.11,'Example: eₜ = 2, cₜ = 1, zₜ = 1\nAccept completed progress;\nexecute eligible plate phase 2.',fontsize=14,color='#0B5C46')
 savefig(fig,'fig03_progress_gate_semantics',['semantics','network','controller'],['Runtime authorization rule','WAIT/BLOCKED and language limits','FullTaskController.advance'],'Figure 3. Classification and authorization are different operations. The seven outputs arise from active-phase/command-match labeling. The fixed canonical runtime instruction is “Set the table.” The learned class neither chooses arbitrary actions nor supplies low-level control. A prediction matching the last completed phase can authorize the scheduled successor; class 0 always rejects. The numeric completed-phase maximum is schedule-specific and excludes the parallel mug node.')

 # Figure 4: archived Wilson limits only, no recomputation.
 fig,axs=plt.subplots(1,2,figsize=(14,5.3),gridspec_kw={'width_ratios':[1.3,1]});fig.subplots_adjust(left=.19,right=.97,bottom=.22,top=.84,wspace=.55)
 rr=rec['variants']; labels={'none':'No recovery','blind_retry':'Blind retry','direct_only':'Direct-only','cautious_only':'Cautious-only','adaptive':'Default recovery'}
 for ax,rows,title in [(axs[0],rr,'A  Recovery (100 matched seeds)'),(axs[1],[x for x in rob['rows'] if x['variant']=='normal_rgb'],'B  Joint physical severity')]:
  for i,r in enumerate(rows):
   v=100*r['rate'];lo,hi=[100*x for x in r['wilson95']];ax.errorbar(v,i,xerr=[[v-lo],[hi-v]],fmt='o',color='#099268',capsize=4,ms=6,lw=1.5);ax.text(v-2 if v>70 else v+3,i+.29,f"{r['successes']}/{r['n']}",fontsize=11,ha='right' if v>70 else 'left')
  ax.set(yticks=range(len(rows)),yticklabels=[labels[r['variant']] if 'severity'not in r else f"{r['severity']}×" for r in rows],xlim=(0,105),ylim=(len(rows)-.5,-.5),xlabel='Full-task success (%)');panel(ax,title)
 fig.text(.02,.055,'Marginal 95% Wilson intervals copied from the frozen publication data.  •  Position, mass and friction vary jointly.\nRegistry restrictions are not isolated ranking-policy ablations; no learned gate was used.',fontsize=12)
 savefig(fig,'fig04_recovery_physical_robustness',['recovery'],['recovery.variants[*]','robustness.rows[variant=normal_rgb]'],'Figure 4. Deterministic recovery and the combined physical perturbation envelope. Recovery comparisons use seeds 2001–2100; severity comparisons use a different matched block, 3001–3100. Error bars are archived marginal 95% Wilson intervals, not paired-effect intervals. Direct-only and cautious-only replace registry contents; they do not isolate ranking. Joint scaling prevents factor-specific causal attribution.',{'recovery':rr,'severity':[x for x in rob['rows'] if x['variant']=='normal_rgb']})

 def success_panel(ax,title):
  vals=np.array([[b['variants'][f'model_{s}_{c}']['successes'] for c in ['clean','moderate','strong']]for s in SEEDS]);ax.imshow(vals,vmin=0,vmax=30,cmap='Greens',aspect='auto')
  for i in range(5):
   for j in range(3):ax.text(j,i,f'{vals[i,j]}/30',ha='center',va='center',color='white'if vals[i,j]>15 else '#212529',fontsize=13,weight='bold')
  ax.set(xticks=[0,1,2],xticklabels=['Clean','Mod.','Strong'],yticks=range(5),yticklabels=SEEDS);ax.set_title(title,loc='left',weight='bold',pad=15)
 def boundary_panel(ax,title):
  left=np.zeros(5)
  for key,col,hat in [('1','#4263EB',''),('3','#099268','//'),('4','#D9480F','..')]:
   vals=np.array([b['variants'][f'model_{s}_strong']['first_rejected_boundary_counts'][key]for s in SEEDS]);ax.barh(range(5),vals,left=left,color=col,label=f'Boundary {key}',hatch=hat,height=.62)
   for i,v in enumerate(vals):
    if v:ax.text(left[i]+v/2,i,str(v),ha='center',va='center',color='white',weight='bold',fontsize=12)
   left+=vals
  ax.set(yticks=range(5),yticklabels=SEEDS,xlim=(0,30),xticks=[0,10,20,30],xlabel='Episodes (N = 30)');ax.invert_yaxis();ax.set_title(title,loc='left',weight='bold',pad=15);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncol=1,frameon=False,fontsize=10)
 fig,axs=plt.subplots(1,3,figsize=(15,8),gridspec_kw={'width_ratios':[1.1,1,1.15]});fig.subplots_adjust(left=.09,right=.975,bottom=.29,top=.85,wspace=.53)
 joins=bs['offline_strong_to_closed_loop_join'];xx=[100*j['offline_strong_accuracy']for j in joins];axs[0].barh(range(5),xx,color=['#4263EB'if s==2026 else '#ADB5BD'for s in SEEDS],height=.6)
 for i,v in enumerate(xx):axs[0].text(v+1,i,f'{v:.2f}%',va='center',fontsize=11)
 axs[0].set(yticks=range(5),yticklabels=SEEDS,xlim=(0,110),xlabel='Record accuracy (%)',ylabel='Checkpoint seed');axs[0].invert_yaxis();panel(axs[0],'A  Offline strong contrast')
 success_panel(axs[1],'B  Task success');boundary_panel(axs[2],'C  First strong veto')
 fig.text(.05,.045,'Offline: 24 successful source trajectories, 10,080 records/model.  Online: 30 matched environment seeds/model.\nSame checkpoint hashes, different populations: descriptive comparison, no offline–online correlation.',fontsize=12)
 savefig(fig,'fig05_offline_closed_loop_robustness',['b','bs'],['offline_strong_to_closed_loop_join','variants.model_{seed}_{condition}'],'Figure 5. Offline accuracy does not guarantee correct closed-loop authorization in this bounded evaluation. Checkpoint 2026 has the highest strong-contrast offline accuracy (80.38%) yet, like every fixed checkpoint, completes 0/30 strong episodes. All models complete 30/30 clean and moderate episodes. The first-veto histogram is episode-level (denominator 30), not the conditional probability of rejection at each reached boundary. Panel comparisons share fixed checkpoint identities but not offline and online trajectory populations.',joins)

 # Figure 6 uses descriptive count matrices, not unavailable primary statistics.
 fig=plt.figure(figsize=(16,9));axs=[fig.add_axes([.03,.67,.94,.26]),fig.add_axes([.245,.13,.28,.39]),fig.add_axes([.655,.13,.28,.39])]
 ax=axs[0];ax.axis('off');ax.set_title('A  Sealed physical interventions (truth before continuation)',loc='left',weight='bold',pad=12)
 box(ax,.01,.10,.46,.79,'B3: drawer prerequisite','sham / drawer target loss\n50 valid + 49 invalid observed',kind='verified',fs=12,titlefs=14)
 box(ax,.53,.10,.46,.79,'B5: retention / prerequisites','sham / spoon target loss\n45 valid + 53 invalid observed',kind='failure',fs=12,titlefs=14)
 ids=['vla_42','image_only_42','always_continue','canonical_text_constant_control','deterministic_drawer'];names=['VLA (each of 5)','Image-only (each of 5)','Always continue','Text constant','B3 drawer monitor']
 def mr(mid,bo):return next(r for r in mon if r['model_id']==mid and r['boundary']==bo)
 for ax,metric,title in [(axs[1],'valid_state_acceptance_rate','B  Valid-state acceptance'),(axs[2],'invalid_state_rejection_rate','C  Invalid-state rejection')]:
  ax.set(xlim=(-.5,1.5),ylim=(4.5,-.5),xticks=[0,1],xticklabels=['B3','B5'],yticks=range(5),yticklabels=names if ax is axs[1]else ['']*5);ax.set_title(title,loc='left',weight='bold',pad=18)
  for i,mid in enumerate(ids):
   for j,bo in enumerate([3,5]):
    rate=mr(mid,bo)['rate_count_pairs'][metric];n=rate['denominator'];k=rate['numerator'];val=mr(mid,bo)['rates'][metric]
    fill='#F4F6F8' if val is None else '#E6F4EF'if val==1 else '#FDEDE4';ax.add_patch(plt.Rectangle((j-.44,i-.35),.88,.70,facecolor=fill,edgecolor='#ADB5BD'))
    ax.text(j,i,'N/A'if val is None else f'{k}/{n}',ha='center',va='center',fontsize=14,weight='bold')
  for sp in ax.spines.values():sp.set_visible(False)
 fig.text(.035,.065,'200 assigned slots; 197 observed; 3 technical-missing slots. Entries are descriptive state counts, not independent source counts.\nB5 camera monitoring is unavailable. Five-model rows mean identical counts for each model, not pooled fivefold samples.',fontsize=12)
 savefig(fig,'fig06_valid_invalid_monitoring',['a','a_report'],['confusion_and_rates[stratum_field=all,stratum_value=all]'],'Figure 6. Useful-veto Experiment A distinguishes valid acceptance from invalid rejection. Both learned panels accept all observed states; the text constant rejects all states. The deterministic drawer monitor separates the visible B3 prerequisite, but is not applicable at B5. Counts are per checkpoint, not pooled predictions. B5 invalidity can be partially visible or history-dependent and is not identical to inevitable downstream failure. The full-assignment primary inferential statistics remain withheld because of technical missingness.',mon)

 fig,axs=plt.subplots(1,3,figsize=(16,8),gridspec_kw={'width_ratios':[.95,1.35,1]});fig.subplots_adjust(left=.065,right=.975,bottom=.32,top=.84,wspace=.47)
 success_panel(axs[0],'A  Completed tasks');ax=axs[1]
 for i,s in enumerate(SEEDS):
  for cond,off,col,mark in [('moderate',-.13,'#099268','o'),('strong',.13,'#D9480F','s')]:
   q=next(r for r in b['primary_comparisons']if r['model_seed']==s and r['candidate']==cond);v=q['estimate_percentage_points'];lo,hi=q['confidence_interval_percentage_points'];ax.errorbar(v,i+off,xerr=[[v-lo],[hi-v]],fmt=mark,color=col,capsize=4,ms=6,label=cond.capitalize()+' − clean'if i==0 else None)
 ax.axvline(0,color='#868E96',lw=1,linestyle='--');ax.set(xlim=(-105,18),xticks=[-100,-50,0],yticks=range(5),yticklabels=SEEDS,xlabel='Paired effect (pp)');ax.invert_yaxis();panel(ax,'B  Effect + nominal 95% CI');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.17),frameon=False,fontsize=10)
 boundary_panel(axs[2],'C  First strong veto')
 fig.text(.035,.055,'Tango paired-score intervals; nominal, not exact or multiplicity-adjusted. Moderate zero effect is not equivalence.\nAll ten comparisons: 30 original matched seeds, including 12014. The missing ungated control is outside this primary family.',fontsize=12)
 savefig(fig,'fig07_five_checkpoint_contrast',['b','bs'],['primary_comparisons[*]','variants.model_{seed}_{condition}'],'Figure 7. Registered five-checkpoint contrast replication. Each checkpoint has clean/moderate success 30/30 and strong success 0/30. Strong-minus-clean effects are −100 pp, nominal Tango 95% CI [−100, −77.297321]; each raw exact McNemar p=1.862645149230957e−9 and Holm-ten p=1.862645149230957e−8. Moderate effects are 0 pp, CI [−11.351339, +11.351339], raw/adjusted p=1. Panels A/C intentionally repeat rates and veto locations from Figure 5; the scientific focus here is the complete paired inferential family, not the offline/online mismatch. The checkpoint panel is fixed, not a model population.',b['primary_comparisons'])

 fig,ax=canvas(15,6.1);ax.text(.5,.95,'Observed behavior in the bounded MISE evaluation',ha='center',fontsize=22,weight='bold')
 cols=[(.035,'Valid continuation context\nclean / moderate RGB','LEARNED AUTHORIZATION','Task completes','30/30 per checkpoint\nclean and moderate','verified'),(.365,'Actually invalid state\nB3 / B5 intervention','LEARNED AUTHORIZATION','Invalidity not rejected','Invalid accepted (each model):\nB3 49/49; B5 53/53','failure'),(.695,'Valid continuation context\nstrong gate-only contrast','LEARNED VETO','Execution stops','0/30 task success\nall five checkpoints','failure')]
 for x,scene,decision,outcome,note,kind in cols:
  box(ax,x,.62,.27,.23,'Observed input',scene,fs=15,titlefs=16)
  arrow(ax,(x+.135,.62),(x+.135,.50))
  box(ax,x,.34,.27,.16,decision,'',kind='learned',titlefs=14)
  arrow(ax,(x+.135,.34),(x+.135,.25))
  box(ax,x,.04,.27,.21,outcome,note,kind=kind,fs=12,titlefs=16)
 ax.text(.5,.285,'Progress recognition ≠ physical validity monitoring ≠ robust authorization',ha='center',fontsize=15,color='#495057',bbox={'facecolor':'white','edgecolor':'none','pad':4})
 savefig(fig,'fig08_cross_experiment_summary',['a','b','a_report','b_report'],['B3/B5 descriptive counts','Experiment B primary comparisons'],'Figure 8. Cross-experiment synthesis, not a universal theorem. In Experiment B, the unchanged executor completes all matched clean/moderate episodes, whereas a gate-only strong-contrast observation causes every fixed checkpoint to stop all 30 episodes. Experiment A separately shows authorization of every observed physically invalid B3/B5 state. These are different interventions and populations. No unavailable physical transition after a veto is imputed, and eventual failure is not assumed for every invalid Experiment-A state.')

 # Supplementary diagnostic versus intervention populations remain separate.
 ready=d['ready'];dwell=d['dwell'];dp=dwell['paired_comparisons']['baseline_vs_gated_dwell']['handoff']
 dq=next(q for q in a3['paired_binary']['comparisons']if q['id']=='gated_dwell_minus_baseline_handoff')
 fig,axs=plt.subplots(1,3,figsize=(15,7),gridspec_kw={'width_ratios':[1,1,1.1]});fig.subplots_adjust(left=.12,right=.975,top=.77,bottom=.24,wspace=.68)
 ax=axs[0];mat=np.array([[ready['tp'],ready['fp']],[ready['fn'],ready['tn']]]);ax.imshow(mat,cmap='Blues',vmin=0,vmax=56)
 for i,j in np.ndindex(mat.shape):ax.text(j,i,f"{[['TP','FP'],['FN','TN']][i][j]}\n{mat[i,j]}",ha='center',va='center',fontsize=16,color='white'if mat[i,j]>28 else '#212529')
 ax.set(xticks=[0,1],xticklabels=['Yes','No'],yticks=[0,1],yticklabels=['Secure','Insecure'],ylabel='Predicted',xlabel='Certified handoff');ax.set_title('A  Readiness diagnostic\n5001–5100; 93 reached',loc='left',weight='bold',fontsize=13,pad=18)
 ax=axs[1]
 dwell_counts=[dp['first_successes'],dwell['paired_comparisons']['baseline_vs_always_dwell']['handoff']['second_successes'],dp['second_successes']]
 assert dwell_counts==[68,72,73] and dp['n']==93
 for i,(name,k)in enumerate(zip(['Baseline','Always dwell','Gated dwell'],dwell_counts)):ax.barh(i,k/dp['n']*100,color=['#ADB5BD','#4263EB','#099268'][i]);ax.text(3,i,f'{k}/{dp["n"]}',va='center',fontsize=13,color='white',weight='bold')
 ax.set(yticks=range(3),yticklabels=['Baseline','Always dwell','Gated dwell'],xlim=(0,100),xlabel='Certified handoff (%)');ax.invert_yaxis();ax.set_title('B  Dwell intervention\n7001–7100; 93 reached',loc='left',weight='bold',fontsize=13,pad=18)
 ax=axs[2];val=dq['estimate_percentage_points'];lo,hi=dq['confidence_interval_percentage_points'];ax.errorbar(val,0,xerr=[[val-lo],[hi-val]],fmt='o',color='#099268',capsize=6,ms=6);ax.axvline(0,lw=1,color='#868E96',ls='--');ax.set(xlim=(-6,17),ylim=(-1,1),yticks=[],xlabel='Gated − baseline (pp)');ax.text(.5,.80,f'7 gains / 2 losses\nExact McNemar\np = {dp["exact_two_sided_mcnemar_p"]}',transform=ax.transAxes,ha='center',fontsize=13);ax.text(.5,.10,f'{val:.2f} pp\nTango 95%\n{ci_text([lo,hi],1,2)}',transform=ax.transAxes,ha='center',fontsize=12);ax.set_title('C  Primary paired effect\n93 matched seeds',loc='left',weight='bold',fontsize=13,pad=18)
 fig.text(.04,.065,'Diagnostic sensitivity 56/66 = 84.85%; specificity 27/27 = 100%. These are NOT intervention effects.\nThe distinct fresh dwell confirmation did not establish efficacy. Tango interval is nominal, not exact or multiplicity-adjusted.',fontsize=12)
 savefig(fig,'figS01_readiness_dwell',['ready','dwell','a3'],['tp/fp/tn/fn','paired_comparisons.baseline_vs_gated_dwell.handoff','paired_binary.comparisons[id=gated_dwell_minus_baseline_handoff]'],'Figure S1. Readiness diagnosis and dwell intervention use different seed blocks and distinct reached predicates. A: archived readiness confusion counts are conditional on 93 receiver-grasp episodes among 100 assignments. B/C: a separate fresh matched intervention reaches 93 handoffs in each arm; baseline/always/gated certification counts are 68/72/73. Gated versus baseline has 7 gains and 2 losses; exact primary McNemar p=.1796875. The displayed Tango interval is the previously archived retrospective A3 interval, not a new analysis or an original prospective interval. Diagnostic quality does not establish causal intervention efficacy.',{'readiness':ready,'dwell_handoff':dp,'a3_interval':dq})
 fig,ax=plt.subplots(figsize=(10.5,12));fig.subplots_adjust(left=.29,right=.89,bottom=.11,top=.94)
 vals=np.array([[100*next(x for x in c['per_model_seed']if x['training_seed']==s)['frame_command_metrics']['accuracy']for s in SEEDS]for c in ood['conditions']]);im=ax.imshow(vals,cmap='viridis',vmin=0,vmax=100,aspect='auto')
 for i,j in np.ndindex(vals.shape):ax.text(j,i,f'{vals[i,j]:.2f}',ha='center',va='center',fontsize=10,color='white'if vals[i,j]<58 else '#212529')
 ax.set(xticks=range(5),xticklabels=SEEDS,yticks=range(25),yticklabels=[c['condition']['id'].replace('_',' ')for c in ood['conditions']],xlabel='Fixed checkpoint training seed');ax.set_title('All frozen offline conditions × all five checkpoints',loc='left',fontsize=15,weight='bold',pad=15)
 cb=fig.colorbar(im,ax=ax,fraction=.04,pad=.025);cb.set_label('Record accuracy (%)');cb.set_ticks([0,25,50,75,100])
 fig.text(.035,.032,'10,080 records / 3,360 images / 24 successful source trajectories per cell.\nIdentical fixed checkpoint panel across conditions. Full 0–100% scale; printed values preserve near-ceiling differences.\nThis heatmap reuses archived accuracy only: no image transform, inference or uncertainty recomputation.',fontsize=10)
 savefig(fig,'figS02_offline_ood_panel',['ood'],['conditions[*].per_model_seed[*].frame_command_metrics.accuracy'],'Figure S2. Complete five-model offline condition panel. Accuracy is expressed as a percentage of 10,080 image/command records per model-condition on 24 represented successful fresh source trajectories. Clean predictions are reused. The color scale spans 0–100%, not a truncated near-ceiling range; printed values show small differences. These cells are correlated evaluations of the same trajectories and fixed models, not 125 independent environments. No offline–online correlation or new inferential test is computed.',{'conditions':[c['condition']for c in ood['conditions']],'training_seeds':SEEDS,'accuracy_percent':vals.tolist()})

 # Tables: keep main tables compact; complete metadata and all-condition rows in supplement.
 authority=[['Instruction + RGB','Observed inputs','No physical truth, scheduler ID or evaluator certificate supplied to network'],['Progress classifier','Predicts class 0–6','Task-specific; no arbitrary next-action or motor authority'],['Validated DAG + gate','Schedules eₜ; accepts legal class','Legal set uses eₜ and largest completed ID 1–6; mug 7 excluded'],['Bimanual executor','Deterministic joint-motion programs','Camera-guided localization; no learned low-level policy'],['Online verification','Camera checks / commanded-step bookkeeping','Spoon presentation and commanded transfer are not contact certificates'],['Recovery registry','Bounded feasible corrections','Fixed-score / feasibility filtering; not learned recovery ranking'],['Independent evaluator','Physical scoring','Contact history, retention, placement and forbidden-collision checks; no feedback to gate']]
 table('tab01_authority_boundaries','Table 1. Components and authority boundaries',['Component','Authority','Boundary'],authority,'The separation is implemented within one specialized task; graph validation is not general physical feasibility verification.',['controller','semantics','network'],['Source-code authority audit'])
 schedule=[[1,'1 ∥ 7','Drawer / mug','A / B','none','{1}'],[2,'2','Plate center','A','none','{1,2}'],[3,'3','Retrieve spoon','A','1','{2,3}'],[4,'4','Handoff','A + B','3','{3,4}'],[5,'5','Spoon right','B','4','{4,5}'],[6,'6','Fork left','A','1','{5,6}']]
 table('tab02_task_schedule','Table 2. Registered six-phase schedule',['Gate','Symbolic IDs','Operation','Arm','DAG needs','Legal set'],schedule,'Legal sets apply after successful monotonic completion of prior phases. DAG dependencies do not encode every serialized controller-order constraint. Symbolic completion is [1,7,2,3,4,5,6].',['semantics','controller','planner'],['Schedule-specific DAG scope note','Runtime authorization rule'])
 studyrows=[['REC / REG','2001–2100','100 matched; 5 recovery arms','none','Completion; default 96/100','Historical; no prospective freeze'],['ROB / VIS','3001–3100','100 matched × 4 severities','none','91/62/31/12 successes','Joint factors; historical'],['HANDOFF-DIAG','Selected 3001–3100','50 cases / 28 seeds','none','39 retention failures','Selected failures'],['READY-CONF','5001–5100','100; 93 reached','none','TP56/FP0/TN27/FN10','Threshold frozen; metadata caveat'],['DWELL-CONF','7001–7100','100 × 3; 93 reached','none','68/72/73; primary p=.1796875','Prospective comparison'],['VLA-FIVE','42,123,2026,3407,7777 (fits)','4 test trajectories; 1,665 records','all 5','100% narrow-test accuracy','Corrected weighting; reused test'],['VLA-FRESH / OOD','8001–8025 except 8024','24 successful sources; 10,080 records','all 5','97.3333% clean mean','Frozen; success-conditioned'],['VLA-CL50','9001–9050','50 × 7 = 350 episodes','all 5 + 2 controls','47/50 in every arm','Frozen matched; no gate veto'],['VLA-CONTRAST (prior)','9101–9130','30 × 4 = 120 episodes','2026','29/30 clean; 0/30 strong','Earlier one-checkpoint study'],['Experiment A','11001–11050','200 slots; 197 observed','5 VLA + 5 image-only','0/49 B3 invalid VLA rejects','Frozen; primary inference withheld'],['Experiment B','12001–12030','450/450 gated; 29/30 ungated','all 5','30/30 clean/mod.; 0/30 strong','V4/V5 post-interruption amendment'],['ACT / Intel','63000 / benchmark samples','2 same-seed smokes / 300 calls/device','development / historical','0/1 each / runtime only','Limited binding; secondary']]
 table('tab03_study_index','Table 3. Main study and population index',['Study','Seed block','N / unit','Model','Endpoint / conclusion','Freeze / limitation'],studyrows,'This compact index does not pool studies. Table S1 supplies scientific question, exact populations, models/checkpoints, controller revision, perturbation, endpoint, statistical unit, protocol chronology and source pointers for all 31 historical records plus Experiments A/B and A3. Matching controller blobs is not proof of historical executed repository HEAD.',['index','a','b','a3'],['studies[*]','Experiment A/B accounting','A3 scope'])
 rrows=[]
 for r in rr:rrows.append(['Recovery',labels[r['variant']],f"{r['successes']}/{r['n']}",ci_text(r['wilson95'],100),'2001–2100'])
 for r in rob['rows']:
  if r['variant']=='normal_rgb':rrows.append(['Joint severity',f"{r['severity']}×",f"{r['successes']}/{r['n']}",ci_text(r['wilson95'],100),'3001–3100'])
 table('tab04_recovery_robustness','Table 4. Deterministic recovery and physical envelope',['Study','Condition','Success','Wilson 95% (%)','Matched seeds'],rrows,'Marginal intervals are copied from archived publication data. Default minus no recovery and blind retry: +81 pp, exact p=8.271806125530277e−25; default minus direct-only +10 pp, p=.001953125; default minus cautious-only +3 pp, p=.25. Paired Tango intervals are in Table S4. Restrictions change the registry, not only ranking.',['recovery','a3'],['recovery.variants','robustness.rows[normal_rgb]','paired_binary.comparisons'])
 gate_rows=[]
 for c in a3['offline']['conditions']:gate_rows.append([c['condition']['id'],f"{100*c['point_estimate']:.4f}",ci_text(c['confidence_interval'],100,4),'24 trajectories; fixed 5 fits'])
 table('tab05_learned_gate','Table 5. Fresh learned-gate evidence and archived uncertainty',['Condition','Panel accuracy (%)','Trajectory 95% CI (%)','Statistical scope'],gate_rows,'Original corrected narrow test: all five fits 1,665/1,665 records from only four represented source trajectories. Fresh: 24/25 successful sources; seed 8024 failed collection/verification. Intervals are archived A3 trajectory-bootstrap intervals conditional on five fixed fits, not independent-frame intervals or future-model population uncertainty. Table S5 gives all 25 conditions and all five fits.',['a3','ood','index'],['offline.conditions[*]','VLA-FIVE/VLA-FRESH index'])
 arows=[]
 for label,mid in zip(names,ids):
  vals=[]
  for bo in [3,5]:
   r=mr(mid,bo)
   for met in ['valid_state_acceptance_rate','invalid_state_rejection_rate']:
    q=r['rate_count_pairs'][met];vals.append('N/A'if r['rates'][met]is None else f"{q['numerator']}/{q['denominator']}")
  arows.append([label]+vals)
 table('tab06_experiment_a_monitoring','Table 6. Experiment A observed physical-state monitoring',['Comparator','B3 valid accept','B3 invalid reject','B5 valid accept','B5 invalid reject'],arows,'Each learned-panel row denotes identical counts for every one of five checkpoints, not a pooled estimate. False vetoes are zero for both learned panels and always-continue; the text constant falsely vetoes every valid state. Assigned 200, observed 197, technical missing 3. B5 camera monitoring is unavailable. Full-assignment primary inference was withheld; these observed counts do not repair it.',['a'],['confusion_and_rates[all/all]'])
 brows=[]
 for r in b['primary_comparisons']:
  s=r['model_seed'];vs=[b['variants'][f'model_{s}_{c}']['successes']for c in ['clean','moderate','strong']]
  brows.append([s,r['candidate']+' − clean',*[f'{v}/30'for v in vs],f"{r['estimate_percentage_points']:+.0f}",ci_text(r['confidence_interval_percentage_points'],1,6),ptext(r['exact_mcnemar_p']),ptext(r['holm_adjusted_p'])])
 table('tab07_experiment_b_contrast','Table 7. Experiment B: all ten registered paired comparisons',['Fit seed','Comparison','Clean','Mod.','Strong','Δ pp','Tango nominal 95% CI','Raw p','Holm p'],brows,'Every comparison retains all 30 matched seeds, 12001–12030, including 12014. Holm family size is ten. Score intervals are neither exact nor multiplicity-adjusted; no equivalence/noninferiority is established. Accounting: 480 assigned, 479 complete records, 450/450 gated, 29/30 ungated, one UNKNOWN-cause permanent orphan seed_12014_ungated. V4/V5 completeness amendment followed 208 completions and preceded the remaining 271 executions; it was not original preregistration. No rerun/replacement/imputation; unavailable control-dependent checks remain null.',['b'],['primary_comparisons[*]','completeness','ungated_accounting'])

 # Full historical study records preserve unknowns rather than invent revisions.
 full=['**Table S1. Complete study index (31 frozen historical records plus current A/B and A3).**\n','Each record preserves source-level provenance. No common execution revision is invented for historical studies. Full hashes and exact retained seed lists are copied without change into publication_values_v05.json (study_index); shortened hash prefixes below are display identifiers, not substituted identities.\n']
 def human(value):
  if isinstance(value,dict):return '; '.join(str(k).replace('_',' ')+': '+human(v)for k,v in value.items())
  if isinstance(value,list):
   if len(value)>10 and all(isinstance(v,int)for v in value):return ', '.join(map(str,value))
   return ', '.join(human(v)for v in value)
  return 'unknown / not recorded'if value is None else str(value)
 for s in d['index']['studies']:
  full.append(f"### {s['study_id']}: {s['name']}\n\n")
  model=s['model_checkpoint']
  if isinstance(model,list):model='; '.join('fit '+str(x.get('model_seed','unspecified'))+': SHA-256 '+x.get('sha256','unknown')[:12]+'…'for x in model)
  else:model=human(model)
  rev=s['controller_revision'];context=rev.get('shared_production_context',{});bindings=rev.get('recorded_bindings',[])
  controller=('Compatible source '+context.get('path','unknown')+' SHA-256 '+context.get('sha256','unknown')[:12]+'…; commit '+context.get('last_source_commit','unknown')[:7]+'. ')if context else ''
  controller+=('Saved source bindings; full values in machine index.'if bindings else 'Executed-controller binding not recorded.')
  if rev.get('offline_scope'):controller+=' Offline classification; no motor execution.'
  freeze=s['protocol_freeze'];ftext=s['design_status']+'; freeze commit '+str(freeze.get('commit_abbreviation')or'not established')+'.'
  pop=s['population'];unit='Matched environment seed blocks'if pop.get('independent_environment_units')is not None else 'Source trajectories and fixed training seeds; dependent records are not independent trials'
  if s['study_id']=='INTEL-LEGACY':unit='Timed calls and device samples; no physical task-success population'
  if 'selected_severity_seed_cases'in pop:unit='Selected seed–severity cases nested within distinct seeds; not population-rate sample'
  perturbations={'REC-100':'Nominal table setting; recovery availability/mode varied.','REG-100':'Nominal table setting; entire direct/cautious recovery registries substituted.','ROB-100':'Joint XY-position, mass and friction deviation scaled 1×–4×.','VIS-100':'Same joint physical envelope; privileged localization only at visibility exceptions.','FORK-DIAG':'Selected exhausted-correction cases from the physical severity study.','FORK-DEV':'3×/4× severity; alternate wrist orientation and timeout.','HANDOFF-DIAG':'Selected terminal handoff failures at the physical severity levels.','READY-DEV':'2× joint physical severity; receiver-grasp feature development.','READY-CONF':'2× joint physical severity; frozen readiness rule, no dwell intervention.','REGRASP-DEV':'2× severity; always/gated regrasp interventions.','DWELL-DEV':'2× severity; always/gated dwell interventions.','DWELL-CONF':'2× severity; fresh baseline/always/gated dwell comparison.','VLA-SPLIT':'No new intervention; exact-image/trajectory split audit.','VLA-FIVE':'Narrow original data; corrected training weights and five fitted seeds.','VLA-FRESH':'Fresh nominal successful trajectories from the same task/scene family.','VLA-OOD':'Archived language, brightness, contrast, blur, noise, JPEG, occlusion and combined conditions.','VLA-CL50':'Clean matched nominal physical episodes; gate variants only.','VLA-CONTRAST':'PRIOR study: checkpoint 2026 only; gate RGB contrast factors 1, 0.5, 0.25.','ACT-V1':'Learned full-task motor-policy development smoke.','ACT-V2':'Modified learned motor-policy development smoke, same environment seed.','INTEL-LEGACY':'Historical exported model runtime on CPU/GPU/NPU; not corrected-model control evidence.'}
  perturb=perturbations.get(s['study_id'],'Historical '+s['name']+'; condition list is in the population field.')
  values=[('Scientific question',s['scientific_question']),('Population / seeds / N',human(pop)),('Model / checkpoint',model),('Controller revision',controller),('Perturbation / task domain',perturb),('Primary endpoint',s['primary_endpoint']),('Statistical unit',unit),('Protocol / freeze',ftext),('Conclusion',s['outcome_summary']),('Limits',human(s['known_provenance_limitations'])),('Evidence','; '.join('`'+x+'`'for x in s['result_artifact_paths']))]
  full += [f"- {key}: {value}\n"for key,value in values]
  full.append('\n')
 full.append('### Experiment A — useful-veto monitoring\n\nQuestion: physical-prerequisite discrimination on sealed B3/B5 states. Source seeds 11001–11050; 200 assigned state slots, 197 observed, 3 technical missing; 50 source clusters. Five frozen VLA and five frozen image-only checkpoints, always-continue, non-fitted canonical-text constant and applicable B3 deterministic camera monitor. Controller src/mise/full_task.py is frozen by useful_veto_protocol_final.yaml (SHA-256 71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f). Drawer and receiver-retention interventions; valid acceptance and invalid rejection are distinct endpoints. Source clusters, not predictions, are independent sampling units. Pre-execution scientific freeze a1910bf; no-rerun operational amendment 95205e1. Every learned model accepts every observed state; full-assignment primary inference withheld for missingness. Source: docs/research/useful-veto-study.md and the frozen publication data.\n\n')
 full.append('### Experiment B — five-checkpoint contrast replication\n\nQuestion: checkpoint replication of gate-only contrast failure. Seeds 12001–12030; 480 assigned; 450/450 gated and 29/30 ungated observed. Fixed checkpoints 42, 123, 2026, 3407, 7777. Clean, contrast 0.5 and contrast 0.25 affect only learned-gate RGB. Controller source is unchanged and frozen by vla_five_checkpoint_contrast_protocol_final.yaml; executed authority 8571dc5. Primary endpoint: paired contrast-minus-clean full-task success per checkpoint, 30 matched seed blocks; ten comparisons. Frozen exact McNemar, Tango score intervals and Holm-ten. V4/V5 post-interruption estimand-specific amendment after 208 completions and before 271 remaining executions; not original preregistration. Every fit: 30/30 clean, 30/30 moderate, 0/30 strong. Orphan seed_12014_ungated remains UNKNOWN; required gated checks valid, unavailable control checks null. Sources: recovered-final analysis/secondary and interpretation report.\n\n')
 full.append('### A3 — retrospective saved-data uncertainty supplement\n\nNo episodes, model calls or corruptions were added. Twenty-four successful fresh trajectory clusters and five fixed checkpoints support paired trajectory-bootstrap uncertainty; saved matched physical seed blocks support paired binary score intervals. This is a retrospective supplement, not original-study preregistration. Exact conditional scope and all stored estimates are in reviewer_a3_uncertainty.json and Table S4.\n')
 write(TAB/'tabs01_complete_study_index.md',''.join(full));write(TAB/'tabs01_complete_study_index.provenance.json',prov(['index','a','b','a3'],['studies[*] plus frozen A/B/A3'],'Full 34-entry study map; no pooled sample.'))
 orows=[]
 for c in ood['conditions']:
  per={x['training_seed']:x for x in c['per_model_seed']};orows.append([c['condition']['id']]+[f"{100*per[s]['frame_command_metrics']['accuracy']:.6f}"for s in SEEDS]+[f"{100*c['model_seed_variation']['accuracy']['mean']:.6f}"])
 table('tabs02_all_ood_conditions','Table S2. All frozen offline conditions',['Condition']+[str(s)for s in SEEDS]+['Panel mean (%)'],orows,'Every entry is record accuracy (%), 10,080 dependent records / 3,360 images / 24 represented successful trajectories per checkpoint-condition. Clean is reused, not reevaluated. Fixed-model mean is descriptive, not 120 independent model-trajectories. Exact condition transformations are retained in publication_values_v05.json.',['ood'],['conditions[*].per_model_seed[*].frame_command_metrics.accuracy'])
 afull=[]
 for r in mon:
  vals=[]
  for met in ['valid_state_acceptance_rate','false_veto_rate','invalid_state_rejection_rate','inappropriate_continuation_rate']:
   q=r['rate_count_pairs'][met];vals.append('N/A'if r['rates'][met]is None else f"{q['numerator']}/{q['denominator']}")
  afull.append([r['boundary'],r['model_id']]+vals)
 table('tabs03_experiment_a_full','Table S3. Experiment A: all comparator-specific observed counts',['Boundary','Comparator','Valid accept','False veto','Invalid reject','Invalid accept'],afull,'Descriptive observed counts; no withheld full-assignment aggregate estimator, bootstrap or new uncertainty has been computed. B5 has 53 invalid states from 49 represented source clusters.',['a'],['confusion_and_rates[all/all]'])
 pairs=[]
 for r in a3['paired_binary']['comparisons']:pairs.append([r['id'],r['n_pairs'],f"{r['estimate_percentage_points']:.6f}",ci_text(r['confidence_interval_percentage_points'],1,6),ptext(r['exact_mcnemar_p'])])
 table('tabs04_a3_uncertainty','Table S4. Stored A3 paired-binary uncertainty',['Comparison','Matched N','Effect pp','Nominal Tango 95% CI','Exact McNemar p'],pairs,'Intervals are copied from retrospective A3, not recalculated. They are score intervals, not exact or simultaneous intervals. Zero discordance is not equivalence. The prior one-checkpoint contrast row uses seeds 9101–9130, not Experiment B.',['a3'],['paired_binary.comparisons[*]'])
 mechanism=[]
 for s in SEEDS:
  v=b['variants'][f'model_{s}_strong'];rejs=[r for r in bs['observed_gated_decisions']if r['model_seed']==s and r['condition']=='strong' and not r['accepted']]
  # Direct counts of already stored decisions, not a new statistical estimator.
  counts={}
  for r in rejs:
   key=(r['expected_phase'],r['predicted_phase'],tuple(r['legal_set']));counts[key]=counts.get(key,0)+1
  for (bo,z,legal),n in sorted(counts.items()):mechanism.append([s,bo,z,str(list(legal)),n,'30 episodes/model; reached-boundary denominator differs'])
 table('tabs05_experiment_b_mechanisms','Table S5. Strong-contrast rejected classes and legal sets',['Fit','First boundary','Prediction','Legal set','Episodes','Denominator scope'],mechanism,'At checkpoint 42, boundary 3 is reached in four strong episodes and rejects 4/4 conditional on reaching it, not 4/30 as a conditional rate. Checkpoints 2026/3407 give sequence 1,1,2,2 (lag/stall, not temporal regression). Post-veto transitions remain unobserved.',['b','bs'],['observed_gated_decisions[condition=strong,accepted=false]'])
 values={"frozen_head":BASE,"source_records":SOURCES,"selectors":{"recovery":"recovery/robustness","a":"confusion_and_rates[all/all]","b":"primary_comparisons/variants/completeness","ood":"conditions[*]","a3":"offline.conditions/paired_binary.comparisons","index":"studies[*]"},"readiness":ready,"dwell_handoff":dp,"recovery":rec,"robustness":rob,"experiment_a":mon,"experiment_a_accounting":a['recovery_accounting'],"experiment_b_comparisons":b['primary_comparisons'],"experiment_b_accounting":{"completeness":b['completeness'],"ungated":b['ungated_accounting']},"experiment_b_offline_join":joins,"experiment_b_mechanisms":mechanism,"ood":[{"condition":c['condition'],"models":[{"training_seed":x['training_seed'],"checkpoint_sha256":x['checkpoint_sha256'],"metrics":x['frame_command_metrics']}for x in c['per_model_seed']],"model_seed_variation":c['model_seed_variation']}for c in ood['conditions']],"a3_offline":[{k:v for k,v in c.items()if k in ['condition','point_estimate','confidence_interval','paired_clean_minus_condition','per_model_point_estimates','per_model_confidence_intervals']}for c in a3['offline']['conditions']],"a3_paired":a3['paired_binary']['comparisons'],"study_index":d['index']['studies'],"statistical_estimator_rerun":False,"model_or_simulator_imports":False}
 write(TAB/'publication_values_v05.json',values)
 # Deterministic publication geometry audit, not a scientific computation.
 import pymupdf
 geometry=[]
 for path in [p for p in OUTPUTS if p.suffix=='.pdf']:
  document=pymupdf.open(path);page=document[0]
  spans=[s for block in page.get_text('dict')['blocks']if block.get('type')==0 for line in block['lines']for s in line['spans']]
  outside=[s['text']for s in spans if not page.rect.contains(pymupdf.Rect(s['bbox']))]
  size=min(s['size']for s in spans)
  assert size>=8.499 and not outside,(path,size,outside)
  geometry.append({'path':path.relative_to(ROOT).as_posix(),'width_mm':page.rect.width/72*25.4,'height_mm':page.rect.height/72*25.4,'minimum_font_pt':size,'outside_page_text':outside,'visual_review':'Manual PNG review recorded separately'})
 write(TAB/'publication_geometry_audit_v05.json',{'status':'PASS_NATIVE_180MM_MINIMUM_8_5PT_NO_TEXT_OUTSIDE_PAGE','figures':geometry})
 # Verify every source again after plotting/formatting; no result artifact changed.
 assert all(sha(ROOT/v['path'])==v['sha256']for v in SOURCES.values())
 write(TAB/'publication_build_audit_v05.json',{"status":"PASS_FROZEN_PROJECTIONS_AND_BYTE_PRESERVATION","frozen_head":BASE,"source_records":SOURCES,"new_experiments":False,"new_statistical_estimators":False,"figures":10,"main_figures":8,"supplementary_figures":2,"main_tables":7,"supplementary_tables":5,"outputs":[{"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p),"bytes":p.stat().st_size}for p in OUTPUTS],"visual_qa":"Separate manual rendered inspection is required; existence is not visual QA."})
 print(json.dumps({"status":"PUBLICATION_ASSETS_BUILT","main_figures":8,"supplementary_figures":2,"main_tables":7,"supplementary_tables":5,"outputs":len(OUTPUTS)}))

if __name__=='__main__':main()
