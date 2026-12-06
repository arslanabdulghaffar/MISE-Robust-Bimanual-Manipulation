from pathlib import Path
import csv, json, hashlib, re
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from matplotlib import font_manager

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'figures'
for f in font_manager.findSystemFonts():
    if 'LiberationSerif' in f:font_manager.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Liberation Serif','font.size':8.3,
 'mathtext.fontset':'stix','svg.fonttype':'none','pdf.fonttype':42,
 'savefig.facecolor':'white','axes.unicode_minus':True})
C={'ink':'#1F2933','line':'#475969','muted':'#526473','rule':'#CBD5DE',
 'neutral':'#EDF2F5','green':'#18765E','greenfill':'#CDE8E2','blue':'#246493',
 'bluefill':'#CCE3F7','orange':'#A65329','orangefill':'#F8D8C1','greyfill':'#DCE3E8'}
def rows(n):return list(csv.DictReader((ROOT/'data'/n).open()))
def canvas(h):
    f=plt.figure(figsize=(7,h/72));a=f.add_axes([0,0,1,1])
    a.set(xlim=(0,504),ylim=(h,0));a.axis('off');a._image_boxes=[];return f,a
def txt(a,x,y,t,size=8.3,bold=False,ha='left',color=None,va='center',**kw):
    return a.text(x,y,t,fontsize=size,fontweight='bold' if bold else 'normal',
       ha=ha,va=va,color=color or C['ink'],linespacing=1.13,**kw)
def line(a,pts,c=None,lw=.65,ls='-'):
    a.plot(*zip(*pts),color=c or C['line'],lw=lw,ls=ls,zorder=1)
def arr(a,pts,c=None,lw=.75):
    if len(pts)>2:line(a,pts[:-1],c,lw)
    a.add_patch(FancyArrowPatch(pts[-2],pts[-1],arrowstyle='-|>',
      mutation_scale=5.0,color=c or C['line'],linewidth=lw,shrinkA=0,shrinkB=.7,zorder=2))
def box(a,x,y,w,h,t,kind='neutral',size=8.1,bold=False):
    fill=C.get(kind+'fill',C['neutral']);edge=C['line'] if kind=='neutral' else C[kind]
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=2.3',
       facecolor=fill,edgecolor=edge,lw=.75,zorder=2))
    if '\n' in t:
        parts=t.split('\n');step=size*1.13;start=y+h/2-(len(parts)-1)*step/2
        for j,part in enumerate(parts):txt(a,x+w/2,start+j*step,part,size,j==0,ha='center',zorder=3)
    else:txt(a,x+w/2,y+h/2,t,size,bold,ha='center',zorder=3)
def image_at(a,name,x,y,w,h):
    a._image_boxes.append((name,x,y,w,h))
    a.imshow(Image.open(ROOT/'original_images'/name),extent=[x,x+w,y+h,y],interpolation='none',zorder=2)
    a.add_patch(Rectangle((x,y),w,h,fill=False,ec=C['line'],lw=.55,zorder=3))
def panel(a,x,y,label):txt(a,x,y,label,10.2,True)
def save(f,name):
    f.canvas.draw()
    a=f.axes[0];renderer=f.canvas.get_renderer();labels=[];issues=[]
    for artist in a.texts:
        bb=artist.get_window_extent(renderer).transformed(a.transData.inverted())
        labels.append({'text':artist.get_text(),'box':[bb.x0,min(bb.y0,bb.y1),bb.x1,max(bb.y0,bb.y1)],'font_points':artist.get_fontsize()})
    def overlap(b,c):return min(b[2],c[2])-max(b[0],c[0]),min(b[3],c[3])-max(b[1],c[1])
    for i,label in enumerate(labels):
        bb=label['box']
        if bb[0]<0 or bb[1]<0 or bb[2]>504 or bb[3]>a.get_ylim()[0]:issues.append(['page overflow',label['text']])
        for other in labels[i+1:]:
            dx,dy=overlap(bb,other['box'])
            if dx>.2 and dy>.2:issues.append(['text overlap',label['text'],other['text']])
        for source,x,y,w,h in a._image_boxes:
            dx,dy=overlap(bb,[x,y,x+w,y+h])
            if dx>.2 and dy>.2:issues.append(['text over source image',label['text'],source])
    image_ppi=[{'source':n,'width_points':w,'native_ppi':Image.open(ROOT/'original_images'/n).width/(w/72)} for n,x,y,w,h in a._image_boxes]
    audit={'figure':name,'labels':labels,'image_resolution':image_ppi,'issues':issues}
    (ROOT/'provenance'/f'{name}_LAYOUT.json').write_text(json.dumps(audit,indent=2)+'\n')
    if issues:raise ValueError(json.dumps(audit,indent=2))
    # Vector PDFs are the publication masters; 600-dpi PNGs are review copies.
    for ext in ['svg','pdf','png']:f.savefig(OUT/f'{name}.{ext}',dpi=600)
    svg=OUT/f'{name}.svg'
    svg.write_text(svg.read_text().replace('image-rendering:crisp-edges;image-rendering:pixelated','image-rendering:auto'))
    plt.close(f)

# Architecture plates are built by build_architecture.py below.

# Figure 2: disjoint branch outcomes and unchanged recorded frames.
d=[r for r in rows('T4_D4_REPAIR_TRANSITIONS.csv') if r['policy']=='P3']
f,a=canvas(236)
panel(a,8,12,'(a) Correction outcomes')
txt(a,8,28,'100 sources × 5 fits per condition',7.6,color=C['muted'])
x0,x1=53,246
for value in [0,250,500]:
    x=x0+(x1-x0)*value/500
    line(a,[(x,41),(x,161)],C['rule'],.45)
    txt(a,x,173,str(value),7.4,ha='center',color=C['muted'])
styles=[(C['green'],C['green'],None),(C['orangefill'],C['orange'],'///'),(C['greyfill'],'#708491',None)]
for yy,r in zip([56,98,140],d):
    restored=int(r['validity_restored']);other=int(r['motions_completed'])-restored
    no_motion=int(r['fit_cells'])-int(r['motions_completed']);values=[restored,other,no_motion]
    txt(a,8,yy,r['condition'].capitalize(),8.5)
    left=x0
    for value,(fc,ec,hatch) in zip(values,styles):
        width=(x1-x0)*value/500
        if value:a.add_patch(Rectangle((left,yy-7),width,14,fc=fc,ec=ec,lw=.6,hatch=hatch))
        left+=width
    for xx,value,(fc,ec,hatch) in zip([x0+15,x0+84,x0+151],values,styles):
        a.add_patch(Rectangle((xx-7,yy+12),4,4,fc=fc,ec=ec,lw=.45,hatch=hatch))
        txt(a,xx+1,yy+14,str(value),7.8,bold=True)
txt(a,149,187,'Condition-by-fit branches',8.0,ha='center')
for yy,style,label in zip([202,214,226],styles,['Restored, then stopped','Completed, not restored','No completed added motion']):
    fc,ec,hatch=style
    a.add_patch(Rectangle((8,yy-3),6,6,fc=fc,ec=ec,lw=.5,hatch=hatch));txt(a,20,yy,label,7.8)

panel(a,269,12,'(b) Before correction')
panel(a,390,12,'(c) Reassessment')
# Source captures are 256 px. At 57 pt they retain >300 native ppi even
# when this 177.8-mm-wide figure is enlarged to 190 mm.
image_at(a,'D4_2053818501_decision.png',293.5,45,57,57)
image_at(a,'D4_2053818501_reassessment.png',414.5,45,57,57)
txt(a,322,115,'84.5 s',8,ha='center');txt(a,443,115,'94.5 s',8,ha='center')
line(a,[(269,132),(496,132)],C['rule'],.65)
txt(a,269,145,'Source 2053818501 · fit 42 · mild',7.8,color=C['muted'])
txt(a,269,165,'Recorded prerequisites: restored',8.5,True,color=C['green'])
txt(a,269,181,'Reassessment decision: stop',8.5,True,color=C['orange'])
line(a,[(269,197),(496,197)],C['rule'],.65)
txt(a,269,212,'Authorized among restored cases',8.0)
txt(a,496,212,'0 / 929',10,True,ha='right')
save(f,'Figure_3_Correction_Outcomes')

# Figure 3: family labels, matched axes, separate marker shapes and exact counts.
data={r['model']:r for r in rows('T4_D5_COVERAGE_TRADEOFF.csv')}
keys=['M0','M2','P3','M1','M3','M3-aux','M4','P2','det_history','knn']
labels=['M0','M2','P3 frozen','M1','M3','M3-aux','M4','P2 deterministic','Deterministic history','Nearest neighbor']
f,a=canvas(342)
txt(a,8,12,'Monitor',9.2,True)
panel(a,112,12,'(a) Accept valid')
panel(a,319,12,'(b) Authorize invalid')
txt(a,112,29,'Higher is better',7.3,color=C['green'])
txt(a,319,29,'Lower is better',7.3,color=C['orange'])
txt(a,284,29,'Count / total',7.3,ha='right',color=C['muted'])
txt(a,496,29,'Count / total',7.3,ha='right',color=C['muted'])
ys=[69,88,107,151,170,189,208,252,271,290]
for lo,hi in [(112,221),(319,428)]:
    for pct in [0,50,100]:
        xx=lo+(hi-lo)*pct/100
        line(a,[(xx,42),(xx,300)],C['rule'],.45)
        txt(a,xx,314,str(pct),7.6,ha='center',color=C['muted'])
    line(a,[(lo,302),(hi,302)],C['line'],.65)
for yy,label in [(48,'Initial-only or frozen'),(130,'Repair-inclusive training'),(231,'Deterministic rules and diagnostic comparator')]:
    a.add_patch(Rectangle((8,yy-7),488,14,fc=C['neutral'],ec='none',zorder=2))
    txt(a,12,yy,label,8.0,True,zorder=3)
for yy,key,label in zip(ys,keys,labels):
    r=data[key];txt(a,8,yy,label,8.2)
    for lo,hi,pct,numerator,denominator,col,right,marker in [
        (112,221,'valid_acceptance_percent','accepted_valid','valid_decisions',C['green'],284,'o'),
        (319,428,'invalid_authorization_percent','authorized_invalid','invalid_decisions',C['orange'],496,'D')]:
        value=float(r[pct]);xx=lo+(hi-lo)*value/100
        line(a,[(lo,yy),(xx,yy)],col,1.15)
        a.plot(xx,yy,marker,ms=4.3,mfc=col if marker=='o' else 'white',mec=col,mew=1.0,zorder=4)
        txt(a,right,yy,f"{int(r[numerator]):,} / {int(r[denominator]):,}",7.8,ha='right',color=C['ink'])
txt(a,166.5,331,'Decision rate (%)',8,ha='center')
txt(a,373.5,331,'Decision rate (%)',8,ha='center')
save(f,'Figure_4_Authorization')

# Figure 4: source-paired effects with preserved inference families.
effects={r['claim_id']:r for r in rows('T3_PAIRED_EFFECTS.csv')}
f,a=canvas(279)
txt(a,8,12,'Policy comparison',9,True)
txt(a,174,12,'Sources',8.5,True,ha='center')
txt(a,281,12,'Completion difference',8.8,True,ha='center')
txt(a,496,12,'Estimate [interval], pp',8.5,True,ha='right')
for yy,col,title in [(35,C['line'],'D4 mild · retrospective 97.5% intervals'),
 (105,C['blue'],'D5 mild · prespecified 97.5% intervals'),
 (175,C['orange'],'Wrist · post hoc pointwise 95% intervals')]:
    a.add_patch(Rectangle((8,yy-8),488,16,fc=C['neutral'],ec='none',zorder=2))
    a.add_patch(Rectangle((8,yy-8),2,16,fc=col,ec='none',zorder=3))
    txt(a,15,yy,title,8.4,True,color=col,zorder=4)
xlo,xhi=204,358
def xp(value):return xlo+(value+100)/200*(xhi-xlo)
for ymin,ymax in [(47,90),(117,160),(187,230)]:
    line(a,[(xp(0),ymin),(xp(0),ymax)],'#788B98',.7,(0,(3,2)))
labels=['P3 recovery − P1 stop','P3 recovery − P2 rule','M4 recovery − M3-aux recovery',
 'M4 recovery − M4 stop','M4 recovery − P0 schedule','M4 recovery − P0, initially valid']
for yy,key,label,col,marker in zip([59,82,129,152,199,222],['C01','C02','C05','C06','C07','C08'],labels,
 [C['line'],C['line'],C['blue'],C['blue'],C['orange'],C['orange']],['s','s','o','o','D','D']):
    r=effects[key];value,lo,hi=[float(r[z]) for z in ['effect_pp','ci_low_pp','ci_high_pp']]
    txt(a,12,yy,label,8.0)
    txt(a,174,yy,str(r['n_sources']),8.2,ha='center')
    line(a,[(xp(lo),yy),(xp(hi),yy)],col,1.2)
    for endpoint in [lo,hi]:line(a,[(xp(endpoint),yy-3.4),(xp(endpoint),yy+3.4)],col,.9)
    a.plot(xp(value),yy,marker,color=col,ms=4.5,zorder=4)
    estimate='0.00' if value==0 else f'{value:+.2f}'
    text=f'{estimate} [{lo:.2f}, {hi:.2f}]'.replace('-','−')
    txt(a,496,yy,text,7.9,ha='right',color=C['ink'])
line(a,[(xlo,242),(xhi,242)],C['line'],.65)
for value in [-100,-50,0,50,100]:
    line(a,[(xp(value),242),(xp(value),245)],C['line'],.65)
    txt(a,xp(value),254,str(value).replace('-','−'),7.5,ha='center')
txt(a,281,269,'Percentage points (first − second policy)',7.7,ha='center')
save(f,'Figure_5_Paired_Effects')

CAPTIONS=[
'Figure 4. D4 correction outcomes and one retained example. (a) Each condition contains 500 P3 fit branches from the same 100 sources and five fixed fits. The three disjoint categories sum to 500. No completed added motion includes branches that never needed or never completed an added correction; it is not a count of failed attempts. Of 993 completed motions, 929 restored the evaluated prerequisites and all 929 were stopped at reassessment. These cases involve 94 unique sources. (b,c) Unaltered captures for mild source 2053818501, fit 42, at 84.5 and 94.5 s. Restoration is established by recorded predicates, not inferred from image appearance. Only 16 of 993 second-call images had prior replay verification.',
'Figure 5. Authorization on common mild post-motion observations. Valid acceptance and invalid authorization are shown on separate percentage scales, with exact decision counts beside each point. The 400 sources contain 388 valid and 12 invalid observations; learned-policy totals pool five fixed fits, while deterministic and nearest-neighbor decisions are counted once per source. Labeled bands separate initial-only or frozen models, repair-inclusive models, and deterministic or nearest-neighbor comparators. Filled circles show valid acceptance and open diamonds show invalid authorization; both axes run from 0 to 100%. The nearest-neighbor model is a diagnostic comparator, not a separately executed closed-loop arm. Counts are descriptive and correlated within source; no independent-decision confidence interval is implied.',
'Figure 6. Source-paired completion differences and Hoeffding intervals. D4 intervals are retrospective 97.5% sensitivity intervals for its two original primary contrasts. D5 mild intervals are prespecified 97.5% intervals for a separate two-comparison family. Wrist intervals and the initially valid subgroup are post hoc, pointwise 95%. Model-fit outcomes are averaged within each source. No joint confidence claim is made across these groups. P0 retains stock recovery; M3-aux is the matched direct-head control. Positive values favor the first policy in each comparison.'
]
# Rebuild the detailed architecture plates; never restore the retired flowchart.
import runpy
runpy.run_path(str(ROOT/'code/build_architecture.py'),run_name='__main__')
architecture=json.loads((ROOT/'data/ARCHITECTURE_METADATA.json').read_text())['figures']
results=[{'file':n,'height_points':h,'caption':cap} for n,h,cap in zip(
 ['Figure_3_Correction_Outcomes','Figure_4_Authorization','Figure_5_Paired_Effects'],
 [236,342,279],CAPTIONS)]
runpy.run_path(str(ROOT/'sequence/build_sequence.py'),run_name='__main__')
import shutil
for ext in ['pdf','png','svg']:shutil.copy2(ROOT/'sequence'/('MISE_Execution_Sequence_Preview.'+ext),ROOT/'figures'/('Figure_1_Execution_Sequence.'+ext))
figures=[{'file':'Figure_1_Execution_Sequence','height_points':236}]+architecture+results
final_captions=json.loads((ROOT/'data/FINAL_CAPTIONS.json').read_text())
for index,figure in enumerate(figures,1):
    figure['caption']='Figure '+str(index)+'. '+final_captions[str(index)]
    figure['png_dpi']=300 if index==1 else 600
(ROOT/'CAPTIONS.md').write_text('# Figure captions\n\n'+'\n\n'.join(i['caption'] for i in figures)+'\n')
(ROOT/'data/FIGURE_METADATA.json').write_text(json.dumps({'width_points':504,'figures':figures},indent=2))
print('Built six figures: sequence PNG at 300 dpi, other PNGs at 600 dpi, with vector PDF/SVG exports.')
