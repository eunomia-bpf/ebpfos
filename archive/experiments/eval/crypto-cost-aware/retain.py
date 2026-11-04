"""Retain consumed inputs and replay the cost-aware application's tables."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,subprocess,sys,tempfile,zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/crypto-cost-aware-current.json'

def digest(data):return hashlib.sha256(data).hexdigest()
def packed(path,value):
 path.write_bytes(gzip.compress(json.dumps(value,sort_keys=True).encode(),mtime=0))
def table(path,rows):
 with path.open('w')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert path.stat().st_size<=1_000_000,path

def archive(raw,build):
 inventory=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  def add(name,data,mode=0o644):
   info=zipfile.ZipInfo(name);info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=(mode&0o777)<<16
   z.writestr(info,data);inventory.append(dict(member=name,bytes=len(data),sha256=digest(data)))
  for p in sorted(build.rglob('*')):
   if p.is_file()and not {'guests','__pycache__'}.intersection(p.relative_to(build).parts):
    add('build/'+str(p.relative_to(build)),p.read_bytes(),p.stat().st_mode)
  for relative in ['archive/experiments/eval/crypto-cost-aware','archive/experiments/eval/crypto-agent-loop']:
   for p in sorted((ROOT/relative).iterdir()):
    if p.suffix in ['.py','.cpp','.csv','.md']:add('repository/'+str(p.relative_to(ROOT)),p.read_bytes())
  # Small derived units provide source context,not newly compiled bodies.
  # Full canonical IR,BTF and images are deliberately absent.
  with zipfile.ZipFile(ROOT/'results/wk-crypto-agent-20261018T022619Z/replay-inputs.zip')as old:
   for name in ['v0.bc','v1.bc','v0-linked.bc','v1-linked.bc']:
    add('retained-source/'+name,old.read(name))
  for p in sorted(raw.rglob('*')):
   if p.is_file()and p.name!='replay-inputs.zip':add('raw/'+str(p.relative_to(raw)),p.read_bytes())
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  for row in inventory:assert digest(z.read(row['member']))==row['sha256']
 for i in range(0,len(inventory),2000):table(HERE/f'archive-readback-{i//2000+1:02d}.csv',inventory[i:i+2000])
 packed(raw/'archive-summary.json.gz',dict(members=len(inventory),bytes=sum(r['bytes']for r in inventory),archive_bytes=(raw/'replay-inputs.zip').stat().st_size))
 (raw/'per-function-verdicts.csv.gz').write_bytes(gzip.compress((HERE/'per-subprogram.csv').read_bytes(),mtime=0))
 print('Archived',len(inventory),'members',flush=True)

def replay(raw):
 rows=[]
 with tempfile.TemporaryDirectory(prefix='.reader-replay-',dir=raw)as name:
  tmp=Path(name)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
   for p in sorted(HERE.glob('archive-readback-*.csv')):
    for r in csv.DictReader(p.open()):assert digest(z.read(r['member']))==r['sha256']
   z.extractall(tmp)
  reader=tmp/'repository/experiments/eval/crypto-cost-aware/report.py';out=tmp/'tables'
  q=subprocess.run([sys.executable,str(reader),str(tmp/'raw'),'--out',str(out)],capture_output=True)
  packed(raw/'independent-reader-command.json.gz',dict(rc=q.returncode,new_compiler_calls=0,new_KVM_calls=0,stdout=q.stdout.decode(),stderr=q.stderr.decode()))
  q.check_returncode()
  for p in sorted(out.glob('*.csv')):
   assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
   rows.append(dict(table=p.name,bytes=p.stat().st_size,byte_identical=True))
  for r in csv.DictReader((HERE/'inputs.csv').open()):
   if r['role']=='machine image':continue
   p=tmp/'build'/Path(r['path']).name
   assert digest(p.read_bytes())==r['sha256'],p
 table(HERE/'independent-readback.csv',rows)
 print('Replayed',len(rows),'tables; compiler/KVM calls0',flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['archive','replay']);a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build'])
 archive(raw,build)if a.action=='archive'else replay(raw)
