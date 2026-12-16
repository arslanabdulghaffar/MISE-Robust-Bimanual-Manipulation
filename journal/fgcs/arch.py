"""MiSE observation encoding and temporal prediction heads.

Tensor tiles, image-slot cards, gripper glyphs and program paths are schematics.
Only the explicit RGB insets are experimental images. No activations are invented.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle,Polygon,FancyBboxPatch,FancyArrowPatch,Circle,Arc,PathPatch
from matplotlib.path import Path as MPath
from matplotlib.text import Text

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'figures'/'fgcs'
OUT.mkdir(parents=True,exist_ok=True)
(ROOT/"provenance").mkdir(exist_ok=True)
for f in font_manager.findSystemFonts():
    if 'LiberationSerif' in f:font_manager.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Liberation Serif','font.size':8,'mathtext.fontset':'stix',
 'svg.fonttype':'none','pdf.fonttype':42,'savefig.facecolor':'white'})
INK='#10243B';MUTED='#324D68';RULE='#91B2CC'
PAL={'blue':('#B5DBFF','#0953AF'),'green':('#BCEBDA','#087558'),
 'violet':('#D8C9FC','#6530AF'),'amber':('#FFD58D','#995000'),
 'teal':('#ADEBD9','#007462'),'rose':('#F6CEDD','#A43E66'),
 'neutral':('#E8F0F6','#708491'),'orange':('#FFCEAA','#BE410B')}

class StableMathText(Text):
    """Outline only formula labels in SVG to avoid STIX font substitution."""
    def draw(self,renderer):
        with matplotlib.rc_context({'svg.fonttype':'path'}):
            return super().draw(renderer)

def canvas(h):
    f=plt.figure(figsize=(7,h/144));a=f.add_axes([0,0,1,1]);a.set(xlim=(0,1008),ylim=(h,0));a.axis('off');a._layout_boxes=[];a._layout_obstacles=[];return f,a
def t(a,x,y,s,fs=8,bold=False,ha='left',color=INK,va='center',**kw):
    fs=max(8.6 if '$' in s else 7.0,fs)
    artist=a.text(x,y,s,fontsize=fs,fontweight='bold' if bold else 'normal',ha=ha,va=va,color=color,linespacing=1.1,**kw)
    if '$' in s:artist.__class__=StableMathText
    return artist
def ln(a,pts,c=INK,lw=.65,ls='-',z=1):a.plot(*zip(*pts),color=c,lw=lw,ls=ls,zorder=z)
def arrow(a,pts,c=INK,lw=.8):
    if len(pts)>2:ln(a,pts[:-1],c,lw)
    a.add_patch(FancyArrowPatch(pts[-2],pts[-1],arrowstyle='-|>',mutation_scale=5.1,color=c,lw=lw,shrinkA=0,shrinkB=1,zorder=2))
def node(a,x,y,r=2.4,c=INK):a.add_patch(Circle((x,y),r,fc=c,ec='none',zorder=4))
def module(a,x,y,w,h,lines,kind='blue',fs=8,rounding=3):
    a._layout_boxes.append((x,y,x+w,y+h,'module'))
    fc,ec=PAL[kind];a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={rounding}',fc=fc,ec=ec,lw=.8,zorder=2))
    if isinstance(lines,str):lines=lines.split('\n')
    step=fs*2.4
    for i,s in enumerate(lines):t(a,x+w/2,y+h/2+(i-(len(lines)-1)/2)*step,s,fs,i==0,ha='center',zorder=3)
def scope(a,x,y,w,h,kind='neutral'):
    a._layout_boxes.append((x,y,x+w,y+h,'scope'))
    fc,ec=PAL[kind];a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=7',fc=fc,ec=ec,lw=.7,zorder=0))
def panel(a,x,y,s):t(a,x,y,s,10.1,True)
def photo(a,name,x,y,w):
    a._layout_obstacles.append((x,y,x+w,y+w,'RGB inset'))
    a.imshow(Image.open(ROOT/'original_images'/name),extent=[x,x+w,y+w,y],interpolation='none',zorder=3)
    a.add_patch(Rectangle((x,y),w,w,fill=False,ec=PAL['neutral'][1],lw=.65,zorder=4))
def tensor(a,x,y,w,h,rows=6,cols=8,colors=None,kind='blue',depth=0):
    a._layout_obstacles.append((x,y-depth,x+w+depth,y+h,'tensor'))
    if depth:
        a.add_patch(Polygon([(x,y),(x+depth,y-depth),(x+w+depth,y-depth),(x+w,y)],fc='#EEF3F5',ec=PAL[kind][1],lw=.5))
        a.add_patch(Polygon([(x+w,y),(x+w+depth,y-depth),(x+w+depth,y+h-depth),(x+w,y+h)],fc=PAL[kind][0],ec=PAL[kind][1],lw=.5))
    for i in range(rows):
        fc,ec=PAL[colors[i] if colors else kind]
        a.add_patch(Rectangle((x,y+i*h/rows),w,h/rows,fc=fc,ec=ec,lw=.4,zorder=2))
    for j in range(1,cols):ln(a,[(x+j*w/cols,y),(x+j*w/cols,y+h)],PAL[kind][1],.25,z=3)
def fusion(a,x,y,r=10,label='C',kind='amber',fs=7.5):
    fc,ec=PAL[kind];a.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=.65,zorder=2));t(a,x,y,label,fs,ha='center',zorder=3)
def gate(a,x,y,w,h,label='&',kind='amber'):
    fc,ec=PAL[kind]
    verts=[(x,y),(x+w*.45,y),(x+w,y),(x+w,y+h/2),(x+w,y+h),(x+w*.45,y+h),(x,y+h),(x,y)]
    codes=[MPath.MOVETO,MPath.LINETO,MPath.CURVE3,MPath.CURVE3,MPath.CURVE3,MPath.CURVE3,MPath.LINETO,MPath.CLOSEPOLY]
    a.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec=ec,lw=.75,zorder=2));t(a,x+w*.45,y+h/2,label,10,True,ha='center',zorder=3)
def lock(a,x,y):
    a.add_patch(Arc((x+5,y+4),7,8,theta1=180,theta2=360,ec=PAL['blue'][1],lw=.7,zorder=3))
    a.add_patch(Rectangle((x,y+4),10,9,fc=PAL['blue'][0],ec=PAL['blue'][1],lw=.6,zorder=3))
def save(f,name):
    f.canvas.draw()
    a=f.axes[0];renderer=f.canvas.get_renderer();labels=[]
    for artist in a.texts:
        bb=artist.get_window_extent(renderer).transformed(a.transData.inverted())
        labels.append({'text':artist.get_text(),'box':[bb.x0,min(bb.y0,bb.y1),bb.x1,max(bb.y0,bb.y1)]})
    issues=[]
    def intersect(b,c):return min(b[2],c[2])-max(b[0],c[0]),min(b[3],c[3])-max(b[1],c[1])
    for i,label in enumerate(labels):
        bb=label['box']
        if bb[0]<0 or bb[1]<0 or bb[2]>1008 or bb[3]>a.get_ylim()[0]:issues.append(['page overflow',label['text']])
        for other in labels[i+1:]:
            dx,dy=intersect(bb,other['box'])
            if dx>.5 and dy>.5:issues.append(['text overlap',label['text'],other['text']])
        for x0,y0,x1,y1,kind in a._layout_boxes:
            dx,dy=intersect(bb,[x0,y0,x1,y1])
            if dx>.5 and dy>.5 and not (bb[0]>=x0+4 and bb[1]>=y0+4 and bb[2]<=x1-4 and bb[3]<=y1-4):
                issues.append(['container clearance',label['text'],kind,[x0,y0,x1,y1]])
        for x0,y0,x1,y1,kind in a._layout_obstacles:
            dx,dy=intersect(bb,[x0,y0,x1,y1])
            if dx>.5 and dy>.5:issues.append(['text over object',label['text'],kind,[x0,y0,x1,y1]])
    audit={'figure':name,'coordinate_units_per_point':2,'labels':labels,'container_count':len(a._layout_boxes),'obstacle_count':len(a._layout_obstacles),'minimum_container_padding_points':2,'issues':issues}
    (ROOT/'provenance'/f'{name}_LAYOUT.json').write_text(json.dumps(audit,indent=2)+'\n')
    if issues:raise ValueError(json.dumps({'figure':name,'layout_issues':issues},indent=2))
    for ext in ['svg','pdf']:f.savefig(OUT/f'{name}.{ext}',dpi=600)
    svg=OUT/f'{name}.svg'
    svg.write_text(svg.read_text().replace('image-rendering:crisp-edges;image-rendering:pixelated','image-rendering:auto'))
    plt.close(f)

# A. Observation encoding plus the exact matched compact-head computation.
f,a=canvas(476)
panel(a,8,15,'(a) Observation encoding')
photo(a,'D5_1800838727_pre.png',12,49,58)
t(a,12,123,r'Current $I_t$',7.5)
for j in [4,3,2,1,0]:
    x=12+j*5;y=154-j*3
    a.add_patch(Rectangle((x,y),45,27,fc='#F8F9FA',ec=PAL['violet'][1],lw=.5,zorder=2))
    if j==0:t(a,x+22.5,y+13.5,r'$I_1\ldots I_5$',7,ha='center',zorder=3)
t(a,12,194,'5 handoff slots',7.0)
arrow(a,[(70,78),(102,78),(102,111),(128,111)])
arrow(a,[(77,166),(102,166),(102,111)],PAL['violet'][1]);node(a,102,111)
t(a,174,51,'128 × 128 RGB',7.3,ha='center')
poly=[(128,75),(231,87),(231,135),(128,147)]
a.add_patch(Polygon(poly,fc=PAL['green'][0],ec=PAL['green'][1],lw=.8,zorder=2))
t(a,180,100,'ResNet-18',8.4,True,ha='center');t(a,180,122,'Frozen encoder',7.4,ha='center')
lock(a,214,61);t(a,180,164,'V0 fit 42 backbone',7,ha='center',color=PAL['green'][1])
arrow(a,[(231,111),(267,111)])
tensor(a,267,72,82,78,6,8,['blue']+['violet']*5,depth=5)
t(a,308,54,'RGB embeddings',7.8,True,ha='center');t(a,308,166,'6 × 512',7.7,ha='center')
tensor(a,384,49,13,48,6,1,kind='teal');t(a,390.5,33,r'$20q_i$',7.4,ha='center')
tensor(a,430,49,36,48,6,3,kind='amber');t(a,448,33,r'Stage $s_i$',7.4,ha='center')
ln(a,[(390.5,97),(390.5,109),(470,109)],PAL['teal'][1],.8)
ln(a,[(448,97),(448,109)],PAL['amber'][1],.8)
node(a,448,109,1.9,PAL['amber'][1])
arrow(a,[(470,109),(470,120)],PAL['teal'][1])
fusion(a,470,132,12)
arrow(a,[(349,111),(363,111),(363,132),(458,132)])
t(a,427,166,'1 jaw + 3 stage features',7.2,ha='center')
arrow(a,[(482,132),(512,132)])
tensor(a,512,72,118,78,6,12,['blue']+['violet']*5,depth=5)
ln(a,[(612,72),(612,150)],PAL['amber'][1],.9,z=4)
t(a,572,54,'Observation tensor X',7.8,True,ha='center');t(a,572,166,'6 × (512 + 1 + 3)',7.6,ha='center')
arrow(a,[(635,111),(658,111)])
module(a,658,74,151,74,['Shared projection','516 → 24','tanh'],'blue',7.8)
t(a,731,163,'Same weights in all slots',7.1,ha='center',color=PAL['blue'][1])
arrow(a,[(809,111),(833,111)])
tensor(a,833,72,91,78,6,6,['blue']+['violet']*5,depth=5)
t(a,879,54,'Projected slots H',7.8,True,ha='center');t(a,879,166,'6 × 24',7.6,ha='center')
arrow(a,[(924,111),(959,111)])
t(a,981,111,'(b)',8.5,True,ha='center')
ln(a,[(8,208),(999,208)],RULE,.7)
ln(a,[(651,218),(651,465)],RULE,.7)

panel(a,8,224,'(b) Matched temporal heads: M3-aux / M4')
for j in range(5):
    tensor(a,15+j*20,263,12,44,4,1,kind='violet')
    t(a,21+j*20,320,rf'$h_{j+1}$',6.9,ha='center')
t(a,15,246,'Past slots · 5 × 24',7.6,True)
arrow(a,[(108,285),(136,285)],PAL['violet'][1])
fusion(a,148,285,12,kind='violet')
arrow(a,[(160,285),(185,285)],PAL['violet'][1])
module(a,185,258,116,54,['120 → 24','tanh'],'violet',8.2)
arrow(a,[(301,285),(332,285)],PAL['violet'][1])
tensor(a,332,267,16,36,4,1,kind='violet');t(a,340,323,r'$h_{\mathrm{past}}$',7.4,ha='center')
tensor(a,15,387,16,36,4,1,kind='blue');t(a,15,439,r'Current $h_0$',7.2)
arrow(a,[(348,285),(429,285)],PAL['violet'][1])
arrow(a,[(31,405),(429,405)],PAL['blue'][1])
module(a,429,268,79,34,['24 → 1'],'violet',8.2)
module(a,429,388,79,34,['24 → 1'],'blue',8.2)
fusion(a,396,345,11,kind='teal')
arrow(a,[(366,285),(366,334),(387,334),(391,335)],PAL['violet'][1]);node(a,366,285,c=PAL['violet'][1])
arrow(a,[(333,405),(333,356),(387,356),(391,355)],PAL['blue'][1]);node(a,333,405,c=PAL['blue'][1])
arrow(a,[(407,345),(429,345)],PAL['teal'][1]);t(a,396,376,'48 D',6.8,ha='center')
module(a,429,328,79,34,['48 → 1'],'teal',8.2)
for yy,kind,label in [(285,'violet',r'$p_h$'),(345,'teal',r'$p_d$'),(405,'blue',r'$p_c$')]:
    arrow(a,[(508,yy),(537,yy)],PAL[kind][1]);fusion(a,548,yy,10,r'$\sigma$',kind=kind,fs=9.5)
    arrow(a,[(558,yy),(588,yy)],PAL[kind][1]);t(a,605,yy,label,9.2,ha='center')
t(a,472,447,'Linear heads + sigmoid',7.7,True,ha='center')
t(a,178,447,'C: concatenation',7.0,color=MUTED)

panel(a,674,224,'(c) Authorization and supervision')
t(a,691,266,r'$p_c$',9,ha='center');t(a,691,303,r'$p_h$',9,ha='center')
arrow(a,[(708,266),(742,266)],PAL['blue'][1]);arrow(a,[(708,303),(728,303),(728,291),(742,291)],PAL['violet'][1])
gate(a,742,249,68,58,'min')
arrow(a,[(810,278),(838,278)],PAL['amber'][1]);module(a,838,260,79,36,[r'$\geq\tau_{M4}$'],'amber',9)
arrow(a,[(917,278),(947,278)],PAL['amber'][1]);t(a,973,278,'M4',8.8,True,ha='center')
t(a,691,349,r'$p_d$',9,ha='center');arrow(a,[(708,349),(838,349)],PAL['teal'][1])
module(a,838,331,79,36,[r'$\geq\tau_d$'],'teal',9);arrow(a,[(917,349),(936,349)],PAL['teal'][1])
t(a,967,349,'M3-aux',8,True,ha='center')
scope(a,674,391,321,66)
t(a,834.5,406,'Shared training loss · labels (y, c, h)',7.7,True,ha='center')
t(a,834.5,432,r'$\ell_d+\frac{1}{2}(\ell_c+\ell_h)$',10.4,ha='center')
save(f,'Figure_2_Architecture')
