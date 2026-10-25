"""Archive derived inputs and replay tables without compilation or KVM."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/kernel-call-costs-current.json'
def digest(data):return hashlib.sha256(data).hexdigest()
def table(path,rows):
 with path.open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert path.stat().st_size<=1_000_000
def archive(raw,build):
 inventory=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  def add(name,data):z.writestr(name,data);inventory.append(dict(member=name,bytes=len(data),sha256=digest(data)))
  # Never archive the full canonical IR/BTF/image; consumed-inputs.zip already
  # holds only the actual small guest objects,executables andcompiler sources.
  for base in [build/'entry/prepared',build/'entry/tools',build/'entry/support']:
   for p in sorted(base.rglob('*')):
    if p.is_file()and not p.is_symlink():add('build/'+str(p.relative_to(build)),p.read_bytes())
  for p in sorted(HERE.iterdir()):
   if p.suffix in ['.py','.c','.csv','.md','.json']:add('repository/'+str(p.relative_to(ROOT)),p.read_bytes())
  for name in ['function_measure_report.py','function_measure.cpp','function_measure_build.py']:
   p=ROOT/'experiments/rt-live'/name;add('repository/'+str(p.relative_to(ROOT)),p.read_bytes())
  for relative in ['runtime/measure/measurement.py','runtime/measure/measurement_build.py','runtime/link/host/function_measure.cpp']:
   p=ROOT/relative;add('repository/'+relative,p.read_bytes())
  for p in sorted(raw.rglob('*')):
   if p.is_file()and p.name!='replay-inputs.zip':add('raw/'+str(p.relative_to(raw)),p.read_bytes())
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  for r in inventory:assert digest(z.read(r['member']))==r['sha256']
 for i in range(0,len(inventory),1800):table(HERE/f'archive-readback-{i//1800+1:02d}.csv',inventory[i:i+1800])
 (raw/'per-function-verdicts.csv.gz').write_bytes(gzip.compress((HERE/'per-subprogram.csv').read_bytes(),mtime=0))
 print('Archived',len(inventory),'members')
def replay(raw):
 records=[]
 with tempfile.TemporaryDirectory(prefix='.reader-replay-',dir=raw)as d:
  tmp=Path(d)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
   for p in HERE.glob('archive-readback-*.csv'):
    for r in csv.DictReader(p.open()):assert digest(z.read(r['member']))==r['sha256']
   z.extractall(tmp)
  q=subprocess.run([sys.executable,str(tmp/'repository/experiments/eval/kernel-call-costs/report.py'),str(tmp/'raw'),str(tmp/'tables')],capture_output=True)
  (raw/'independent-reader-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode(),new_KVM_calls=0,new_compiler_calls=0)).encode(),mtime=0));q.check_returncode()
  for p in sorted((tmp/'tables').glob('*.csv')):
   assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
   records.append(dict(table=p.name,bytes=p.stat().st_size,byte_identical=True,new_KVM_calls=0))
 table(HERE/'independent-readback.csv',records);print('Replayed',len(records),'tables')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['archive','replay']);a=p.parse_args();s=json.loads(STATE.read_text())
 archive(Path(s['raw']),Path(s['build']))if a.action=='archive'else replay(Path(s['raw']))
