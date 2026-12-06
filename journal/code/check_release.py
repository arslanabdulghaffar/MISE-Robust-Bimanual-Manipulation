"""Check the journal analysis against its retained source records."""
from pathlib import Path
import csv, gzip, hashlib, json, runpy
ROOT=Path(__file__).resolve().parents[1]
def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
# Restore losslessly compressed inputs before checking their original hashes.
for item in json.loads((ROOT/'COMPRESSED_INPUTS.json').read_text()):
    source=ROOT/item['compressed_path'];target=ROOT/item['path']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==item['compressed_sha256']
    raw=gzip.decompress(source.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==item['sha256']
    if target.exists():assert target.read_bytes()==raw, str(target)
    else:target.write_bytes(raw)
manifest=json.loads((ROOT/'SOURCE_SHA256.json').read_text())
for name,digest in manifest.items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest, name
for part in ['design','results']:
    runpy.run_path(str(ROOT/'review'/part/'code'/('check_'+part+'.py')),run_name='__main__')
from reconstruct_added_tables import reconstruct
for name,expected in reconstruct().items():
    assert read(ROOT/'data'/name)==[{k:str(v) for k,v in row.items()} for row in expected],name
for f in (ROOT/'review/results/provenance/source_snapshots/tables').glob('*.csv'):
    current=ROOT/'data'/f.name
    if current.exists():assert read(current)==read(f),f.name
for name,digest in json.loads((ROOT/'provenance/IMAGE_HASHES.json').read_text()).items():
    assert hashlib.sha256((ROOT/'original_images'/name).read_bytes()).hexdigest()==digest
frames=json.loads((ROOT/'sequence/FRAME_MANIFEST.json').read_text())
assert frames['source_id']==1547082119 and len(frames['frames'])==12
for frame in frames['frames']:
    assert hashlib.sha256((ROOT/'sequence'/frame['file']).read_bytes()).hexdigest()==frame['sha256']
print(json.dumps({'status':'passed','bound_files':len(manifest),'D4_branches':3600,'D5_branches':19600,'added_tables':2,'scope':'Retained-record reconstruction; no new simulator runs or model fitting.'},indent=2))
