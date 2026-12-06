from pathlib import Path
import json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
ROOT=Path(__file__).resolve().parent
rows=json.loads((ROOT/'FRAME_MANIFEST.json').read_text())['frames']
plt.rcParams.update({'font.family':'Liberation Sans','pdf.fonttype':42,'svg.fonttype':'none'})
width=504;panel=84;height=236
fig=plt.figure(figsize=(width/72,height/72),facecolor='white')
row_titles=['(a) Setup and transfer preparation','(b) Handoff and monitoring checkpoint']
for r in range(2):
 y=r*118
 fig.text(2/width,1-(y+8)/height,row_titles[r],fontsize=8,fontweight='bold',va='center',color='#212529')
 for c in range(6):
  item=rows[r*6+c];f=ROOT/item['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256']
  ax=fig.add_axes([c/6,1-(y+13+panel)/height,1/6,panel/height])
  ax.imshow(Image.open(f),interpolation='none');ax.set_axis_off()
  label=f"{r*6+c+1:02d}  {item['time_seconds']:.2f} s\n{item['display_label']}"
  fig.text((c*panel+panel/2)/width,1-(y+107)/height,label,fontsize=6.5,ha='center',va='center',color='#212529')
for ext in ['png','pdf','svg']:
 fig.savefig(ROOT/f'MISE_Execution_Sequence_Preview.{ext}',dpi=300,facecolor='white')
plt.close(fig)
print('Rendered 12 unchanged recorded frames, two rows of six, no horizontal gutters.')
