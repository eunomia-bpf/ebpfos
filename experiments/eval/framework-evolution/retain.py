"""Archive derived inputs and replay tables without compilation or KVM."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-evolution-current.json'
def digest(data):return hashlib.sha256(data).hexdigest()
def table(path,rows):
 with path.open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert path.stat().st_size<=1_000_000
def archive(raw,build):
 inventory=[]
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  def add(name,data):z.writestr(name,data);inventory.append(dict(member=name,bytes=len(data),sha256=digest(data)))
  # Only derived guest executables/objects and small framework sources.
  # Images,canonical IR andBTF remain at their original paths.
  for p in sorted(build.rglob('*')):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(build).parts:
    add('build/'+str(p.relative_to(build)),p.read_bytes())
  for p in sorted(HERE.iterdir()):
   if p.suffix in ['.py','.c','.csv','.md','.json']:add('repository/'+str(p.relative_to(ROOT)),p.read_bytes())
  for relative in ['runtime/measure/measurement.py','runtime/measure/measurement_build.py','runtime/measure/measure.py','runtime/link/host/function_measure.cpp','runtime/link/pipeline.py','tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c','tests/test_runtime_measurement_versions.py']:
   p=ROOT/relative;add('repository/'+relative,p.read_bytes())
  # Cold-controller source context at its recorded build revision. The actual
  # executable and retained SDK are primary inputs; no rebuild is claimed.
  revision=json.loads(STATE.read_text())['revision']
  paths=subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--','runtime/host','runtime/link/host','experiments/rt-live','tools/componentizer/idioms'],cwd=ROOT,text=True).splitlines()
  for relative in paths:
   if Path(relative).suffix not in ['.h','.cpp','.c','.py']:continue
   add('controller-source/'+relative,subprocess.check_output(['git','show',revision+':'+relative],cwd=ROOT))
  with zipfile.ZipFile(ROOT/'results/wk-crypto-cost-aware-20261018T083725Z/replay-inputs.zip')as old:
   for name in ['v0.bc','v1.bc','v0-linked.bc','v1-linked.bc']:add('retained-source/'+name,old.read('retained-source/'+name))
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
  q=subprocess.run([sys.executable,str(tmp/'repository/experiments/eval/framework-evolution/report.py'),str(tmp/'raw'),str(tmp/'tables')],capture_output=True)
  (raw/'independent-reader-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode(),new_KVM_calls=0,new_compiler_calls=0)).encode(),mtime=0));q.check_returncode()
  for p in sorted((tmp/'tables').glob('*.csv')):
   assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
   records.append(dict(table=p.name,bytes=p.stat().st_size,byte_identical=True,new_KVM_calls=0))
 table(HERE/'independent-readback.csv',records);print('Replayed',len(records),'tables')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['archive','replay']);a=p.parse_args();s=json.loads(STATE.read_text())
 archive(Path(s['raw']),Path(s['build']))if a.action=='archive'else replay(Path(s['raw']))
