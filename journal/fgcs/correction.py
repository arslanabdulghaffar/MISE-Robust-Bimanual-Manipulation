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
OUT=ROOT/'figures'/'fgcs'
OUT.mkdir(parents=True,exist_ok=True)
(ROOT/"provenance").mkdir(exist_ok=True)
for f in font_manager.findSystemFonts():
    if 'LiberationSerif' in f:font_manager.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Liberation Serif','font.size':8.3,
 'mathtext.fontset':'stix','svg.fonttype':'none','pdf.fonttype':42,
 'savefig.facecolor':'white','axes.unicode_minus':True})
C={'ink':'#10243B','line':'#324D68','muted':'#415975','rule':'#B6CADB',
 'neutral':'#E8F0F6','green':'#007665','greenfill':'#ADEBD9','blue':'#0953AF',
 'bluefill':'#B5DBFF','orange':'#BE410B','orangefill':'#FFCEAA','greyfill':'#DCE3E8'}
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
    for ext in ['svg','pdf']:f.savefig(OUT/f'{name}.{ext}',dpi=600)
    svg=OUT/f'{name}.svg'
    svg.write_text(svg.read_text().replace('image-rendering:crisp-edges;image-rendering:pixelated','image-rendering:auto'))
    plt.close(f)

from matplotlib.patches import Arc, Circle
f,a=canvas(263)
navy,blue,teal,amber=C['ink'],C['blue'],C['green'],C['orange']
def label(x,y,s,fs=8.3,b=False,col=navy,ha='left'):
 txt(a,x,y,s,fs,b,ha=ha,color=col,zorder=7)
def bar(x,y,w,h,col):
 a.add_patch(Rectangle((x,y),w,h,fc=col,ec='none',zorder=0))
def head(x,y,letter,title,col):
 bar(x,y-6,12,12,col)
 label(x+6,y,letter,8.6,True,'white','center')
 label(x+17,y,title,9.5,True)
def dot(x,y,col,r=1.75):
 a.add_patch(Circle((x,y),r,fc=col,ec='white',lw=.48,zorder=5))
head(3,9,'a','Image pair',navy)
head(153,9,'b','One correction after rejection',blue)
head(393,9,'c','Reassessment',teal)
for x,y,w in [(3,21,134),(153,21,222),(393,21,108)]:bar(x,y,w,.65,C['rule'])
for j,(k,name) in enumerate([('reference','Reference'),('pre','Current')]):
 x=4+68*j
 image_at(a,'D5_1800838727_'+k+'.png',x,29,59,59)
 label(x+29.5,96,name,8.2,True,navy,'center')
 line(a,[(x+29.5,103),(x+29.5,109),(67.5,109)],navy)
arr(a,[(67.5,109),(67.5,116)],navy)
bar(4,117,127,36,'#E7EFF7')
label(67.5,127,'Spoon centroid shift',8.6,True,navy,'center')
label(67.5,142,r'$d=\Vert p-p_{\rm ref}\Vert_2$',10,False,navy,'center')
line(a,[(131,135),(142,135),(142,48)],navy,.84)
arr(a,[(142,48),(153,48)],blue);arr(a,[(142,135),(153,135)],teal);dot(142,135,navy)
bar(154,29,221,39,'#E8F3FF');bar(154,29,2,39,blue)
label(163,40,r'$d\leq 2$ px',9,True,blue)
label(214,40,'Stationary reclosure',9.1,True,blue)
label(163,56,'Hold pose and close the jaw for 15 ticks.',8.5)
for x,v in [(337,1),(366,-1)]:
 line(a,[(x,59),(x,37),(x+v*12,37)],blue,2.0)
 arr(a,[(x+v*3,49),(x+v*11,49)],blue,1.0)
line(a,[(351.5,42),(351.5,59)],amber,2.1)
bar(154,75,221,92,'#E5F6F1');bar(154,75,2,92,teal)
label(163,86,r'$d>2$ px',9,True,teal)
label(214,86,'Tabletop regrasp (10 s)',9.1,True,teal)
label(163,100,'Check target before and after camera clearance.',8.25)
xs=[177,211,245,279,313,347]; hs=[.96,.90,.805,.805,.90,.93]
ys=[121+(.96-h)*133 for h in hs]
line(a,list(zip(xs,ys)),teal,1.4)
for x,y,v,s in zip(xs,ys,hs,['Clear','Approach','Lower','Grasp','Lift','Return']):
 dot(x,y,teal,2.45)
 label(x,y-10 if v==.805 else y-8,('%.3f'%v if v==.805 else '%.2f'%v)+' m',7.5,True,teal,'center')
 label(x,157,s,7.6,False,navy,'center')
line(a,[(375,48),(384,48),(384,120),(375,120)],navy,.85)
dot(384,85,navy)
arr(a,[(384,85),(394,85)],navy)
bar(395,29,105,138,'#F1F5F8')
label(447.5,42,'Motion complete?',8.9,True,navy,'center')
label(447.5,56,'If incomplete, stop.',8,False,amber,'center')
arr(a,[(447,64),(447,74)],teal)
label(447.5,85,'Fresh observation',8.9,True,teal,'center')
label(447.5,98,'Apply the same gate',8.2,False,navy,'center')
arr(a,[(447,106),(447,117)],teal)
for y,s,col in [(129,'Pass → resume task',teal),(150,'Reject → stop',amber)]:
 bar(401,y-8,93,16,'#C5EBDD' if col==teal else '#FCE0CD')
 label(447.5,y,s,8.25,True,col,'center')
bar(3,177,498,.8,navy);bar(250,185,.6,72,C['rule'])
head(3,194,'d','P2 gate at runtime',blue)
head(261,194,'e','Independent evaluator',navy)
label(4,212,'Jaw residual',8.2,True,blue);label(87,212,r'$|q_B-q_{\rm ref}|\leq 0.02$ rad',8.65)
label(4,227,'Image test',8.2,True,blue);label(87,227,'Within 6 px of the reference, or',8.2)
label(87,240,'18 px of the target after regrasp.',8.2)
label(4,254,'Both tests must pass to resume the schedule.',8.3,True)
label(262,212,r'$c$',10,True,teal);label(277,212,'Current grip, drawer opening and geometry',8.2)
label(262,227,r'$h$',10,True,teal);label(277,227,'Handoff, dwell and accumulated violations',8.2)
label(262,241,r'$y=c\wedge h$',9.1,True);label(312,241,'Checkpoint validity',8.2)
label(262,254,'The gate never receives the evaluator label.',8.3,True)
save(f,'Figure_3_Correction_Architecture')
