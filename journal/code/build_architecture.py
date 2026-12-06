"""Implementation-bound architecture plates in the supplied reference's style.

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
OUT=ROOT/'figures'
for f in font_manager.findSystemFonts():
    if 'LiberationSerif' in f:font_manager.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Liberation Serif','font.size':8,'mathtext.fontset':'stix',
 'svg.fonttype':'none','pdf.fonttype':42,'savefig.facecolor':'white'})
INK='#1F2933';MUTED='#475969';RULE='#B5C5D0'
PAL={'blue':('#CCE3F7','#246493'),'green':('#D5E8C9','#3C763D'),
 'violet':('#E1D3EF','#714794'),'amber':('#FFE6AD','#9A6818'),
 'teal':('#CDE8E2','#246D65'),'rose':('#F6CEDD','#A43E66'),
 'neutral':('#EDF2F5','#708491'),'orange':('#F8D8C1','#A65329')}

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
    for ext in ['svg','pdf','png']:f.savefig(OUT/f'{name}.{ext}',dpi=600)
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
save(f,'Figure_1_Architecture')

# B. Public correction geometry, fixed primitives, and independent labels.
f,a=canvas(600)
panel(a,8,15,'(a) Image-conditioned correction · one additional action')
photo(a,'D5_1800838727_reference.png',12,48,62);t(a,12,124,'Reference RGB',7)
photo(a,'D5_1800838727_pre.png',12,148,62);t(a,12,224,'Current RGB',7)
for yy,label in [(79,r'$p_{\mathrm{ref}}$'),(179,r'$p$')]:
    arrow(a,[(74,yy),(108,yy)])
    a.add_patch(Rectangle((110,yy-18),36,36,fc=PAL['amber'][0],ec=PAL['amber'][1],lw=.75))
    ln(a,[(115,yy),(141,yy)],PAL['amber'][1],.45);ln(a,[(128,yy-13),(128,yy+13)],PAL['amber'][1],.45)
    node(a,128,yy,3,PAL['amber'][1]);t(a,162,yy,label,8.1,ha='center')
arrow(a,[(176,79),(191,79),(191,116),(220,116)])
arrow(a,[(176,179),(191,179),(191,142),(220,142)])
module(a,220,103,115,52,[r'$\|p-p_{\mathrm{ref}}\|_2$','Pixel shift'],'amber',7.6)
arrow(a,[(335,129),(363,129)]);node(a,363,129)
arrow(a,[(363,129),(363,78),(420,78)],PAL['blue'][1])
t(a,390,61,'≤ 2 px',7.4,ha='center',color=PAL['blue'][1])
scope(a,420,40,183,102,'blue')
t(a,511.5,58,'Stationary reclosure',7.8,True,ha='center')
# Schematic jaws: the arrows denote closing, not measured motion.
ln(a,[(446,86),(446,115),(461,115)],PAL['blue'][1],1.9)
ln(a,[(491,86),(491,115),(476,115)],PAL['blue'][1],1.9)
ln(a,[(446,86),(491,86)],PAL['blue'][1],2.1)
arrow(a,[(447,104),(461,104)],PAL['blue'][1]);arrow(a,[(490,104),(476,104)],PAL['blue'][1])
ln(a,[(468.5,95),(468.5,123)],PAL['amber'][1],1.8)
t(a,548,91,'Close target',7.3,ha='center');t(a,548,116,'15 ticks',7.9,True,ha='center')
arrow(a,[(603,91),(884,91)],PAL['blue'][1]);t(a,745,73,'Joint target update',7.4,ha='center',color=PAL['blue'][1])

arrow(a,[(363,129),(363,221),(420,221)],PAL['green'][1])
t(a,354,199,'Otherwise',7.3,ha='right',color=PAL['green'][1])
# Workspace labels are placed outside the admissible region and inside its panel.
scope(a,420,160,183,136,'green')
t(a,511.5,178,'Tabletop localization',7.8,True,ha='center')
ln(a,[(458,208),(458,273),(585,273)],PAL['green'][1],.7)
a.add_patch(Rectangle((464,214),112,45,fc=PAL['green'][0],ec=PAL['green'][1],lw=.75))
t(a,520,236.5,'XY region',7.2,ha='center',color=PAL['green'][1])
t(a,464,285,'0.04',6.8,ha='center');t(a,576,285,'0.22',6.8,ha='center')
t(a,520,285,'x (m)',6.5,ha='center',color=PAL['green'][1])
t(a,450,259,'0.06',6.6,ha='right');t(a,450,214,'0.23',6.6,ha='right')
t(a,442,198,'y (m)',6.5,ha='center',color=PAL['green'][1])
arrow(a,[(603,228),(634,228)],PAL['green'][1])
scope(a,634,160,222,136,'orange')
t(a,745,178,'Fixed IK program · 10 s',7.8,True,ha='center')
t(a,745,199,'Prescribed height sequence',7.0,ha='center',color=PAL['orange'][1])
xx=np.linspace(650,840,6);zz=np.array([.96,.90,.805,.805,.90,.93]);yy=250-(zz-.805)/(.96-.805)*30
ln(a,list(zip(xx,yy)),PAL['orange'][1],1.0)
for x,y,label in zip(xx,yy,['C','A','D','G','L','R']):
    a.add_patch(Circle((x,y),2.9,fc='white',ec=PAL['orange'][1],lw=.75,zorder=3))
    t(a,x,277,label,7,ha='center')
arrow(a,[(856,228),(884,228)],PAL['orange'][1])
tensor(a,884,67,15,174,12,1,kind='teal');t(a,891.5,50,'Targets',7.4,True,ha='center')
arrow(a,[(899,154),(936,154)],PAL['teal'][1])
# Schematic articulated-link icon for the fixed executor.
pts=[(947,214),(947,183),(971,149),(953,120),(984,95)]
ln(a,pts,PAL['teal'][1],2.6)
for pp in pts[1:-1]:a.add_patch(Circle(pp,5,fc=PAL['teal'][0],ec=PAL['teal'][1],lw=.75,zorder=4))
ln(a,[(935,218),(961,218)],PAL['teal'][1],2.5)
ln(a,[(984,95),(990,91),(997,98)],PAL['teal'][1],1.5)
t(a,997,260,'Fixed executor',7.4,True,ha='right');t(a,969,280,'Robot B',7.1,ha='center')
t(a,8,313,'Public RGB geometry selects the correction; privileged evaluator state is excluded.',7.3,color=MUTED)
ln(a,[(8,333),(999,333)],RULE,.7)
ln(a,[(561,345),(561,587)],RULE,.7)

panel(a,8,354,'(b) P2 authorization from public signals')
tensor(a,16,399,16,32,4,1,kind='amber');t(a,24,448,'Pixels',7.1,ha='center')
arrow(a,[(32,415),(87,415)],PAL['amber'][1])
module(a,87,386,262,58,['Reference displacement ≤ 6 px','After table regrasp: target distance ≤ 18 px'],'amber',7.1)
tensor(a,16,487,16,32,4,1,kind='teal');t(a,24,536,'Jaw',7.1,ha='center')
arrow(a,[(32,503),(87,503)],PAL['teal'][1])
module(a,87,478,262,50,[r'$|q_B-q_{\mathrm{ref}}|\leq0.02\ \mathrm{rad}$','Jaw-position retention proxy'],'teal',7.5)
arrow(a,[(349,415),(385,415),(385,445),(421,445)],PAL['amber'][1])
arrow(a,[(349,503),(385,503),(385,473),(421,473)],PAL['teal'][1])
gate(a,421,431,60,56,'&');arrow(a,[(481,459),(507,459)])
t(a,528,459,'Allow',8.2,True,ha='center')

panel(a,581,354,'(c) Independent physical evaluation')
t(a,590,380,'Contacts, poses, velocities and retained events',7.6)
scope(a,583,399,181,132,'teal');scope(a,778,399,218,132,'violet')
t(a,674,417,'Current prerequisites c',7.5,True,ha='center')
# Fit names in dedicated rounded nodes; contact wires stop at their borders.
module(a,597,450,26,26,['B'],'teal',7.0,rounding=13)
module(a,640,450,54,26,['Spoon'],'teal',7.0,rounding=6)
module(a,712,450,44,26,['Table'],'teal',7.0,rounding=6)
ln(a,[(623,463),(640,463)],PAL['teal'][1],.9)
ln(a,[(694,463),(712,463)],PAL['teal'][1],.65,(0,(2,2)))
t(a,703,462,'×',9.5,ha='center',color=PAL['rose'][1],bbox={'fc':PAL['teal'][0],'ec':'none','pad':.2})
t(a,674,509,'Open drawer + geometry',7.1,ha='center')
t(a,887,417,'Recorded requirements h',7.5,True,ha='center')
a.add_patch(Circle((803,463),11,fc='white',ec=PAL['violet'][1],lw=.8))
ln(a,[(803,453),(803,463),(810,468)],PAL['violet'][1],.7)
t(a,828,452,'Handoff and dwell',7.3);t(a,828,473,'conditions',7.3)
t(a,887,509,'No accumulated violations',7.1,ha='center')
arrow(a,[(674,531),(674,553),(789,553)])
arrow(a,[(887,531),(887,553),(823,553)])
fusion(a,806,553,16,'&',kind='amber',fs=10)
t(a,806,582,r'$y=c\wedge h$',8.4,ha='center')
save(f,'Figure_2_Correction_Architecture')

CAP_A=('Figure 2. D5 observation encoder and matched M3-aux/M4 heads. '
'(a) The current RGB image and five ordered handoff slots use the same frozen V0-fit-42 ResNet-18 backbone. Each 512-dimensional visual embedding is concatenated with the measured receiver-jaw value multiplied by 20 and a three-way stage indicator, giving six 516-dimensional records. The shared affine projection and tanh produce six 24-dimensional representations. Missing input slots are zero-filled before projection; they are not guaranteed to remain zero after the affine bias. '
'(b) C denotes concatenation. Five past representations are concatenated and mapped from 120 to 24 dimensions. The direct head receives the concatenated current and past representations; component heads use the corresponding representation separately. '
'(c) M4 thresholds the minimum component probability; M3-aux thresholds the direct probability. Each score has its own validation threshold. Both use the same architecture and loss form, with binary cross-entropy on logits. The diagram does not depict snapshot or initial-only variants. Tensor tiles and slot cards are schematic, not measured activations; the current RGB inset is an unchanged original capture.')
CAP_B=('Figure 3. Implemented correction interface and physical evaluation. '
'(a) Public reference and current spoon centroids select stationary jaw reclosure when their displacement is at most 2 pixels; otherwise the calibrated locator must return a target inside the shown XY region. The region is checked both before and after camera clearance. The table routine clears the camera, approaches, descends, grasps, lifts and returns (C, A, D, G, L, R). The miniature path shows prescribed relative height progression, not a measured trajectory. The full command vector contains both arms; the added motion updates robot B while retaining the other targets. The gripper and arm drawings are schematic. At most one added correction is permitted, and reassessment occurs only after completed motion. An unavailable or incomplete correction, or a second rejection, stops this branch. The stock executor retains its existing recovery. '
'(b) P2 uses the shown pixel and jaw conditions for authorization. These are not the learned D5 score rule. '
'(c) Privileged simulator state supplies current and recorded predicates for offline validity labels. The contact graph indicates B-spoon retention without external table support; the full implementation also excludes other external support. Recorded conditions include certified handoff, drawer and placement dwell, and absence of accumulated violations. Their values can change after the stored observation window. Final task completion is evaluated separately. Neither these labels nor simulator object poses enter the deployed monitor or correction selector. The RGB insets are unchanged captures; all other representations are schematic.')
(ROOT/'ARCHITECTURE_CAPTIONS.md').write_text('# Architecture captions\n\n'+CAP_A+'\n\n'+CAP_B+'\n')
(ROOT/'data/ARCHITECTURE_METADATA.json').write_text(json.dumps({'width_points':504,'figures':[
 {'file':'Figure_1_Architecture','height_points':238,'caption':CAP_A},
 {'file':'Figure_2_Correction_Architecture','height_points':300,'caption':CAP_B}]},indent=2))
print('Built two implementation-bound architecture plates.')
