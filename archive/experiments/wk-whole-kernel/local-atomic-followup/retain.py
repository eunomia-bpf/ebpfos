#!/usr/bin/env python3
"""Archive actual derived inputs and replay admission/entry tables after retirement."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,subprocess,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/local-atomic-followup-current.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def table(path,rows):
 with path.open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert path.stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['archive','replay','seal']);a=p.parse_args();s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);archive=raw/'replay-inputs.zip'
 frozen=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z/sources/e98bb0237fc343adeb66ee1a3af148ac85b7f790'
 if a.step=='archive':
  assert not archive.exists(),'preserve the first archive'
  inventory=[]
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   def add(p,name):
    b=p.read_bytes();z.writestr(name,b);inventory.append(dict(member=name,bytes=len(b),sha256=sha(b),borrowed_symlink=p.is_symlink()))
   for prefix,base in [('build',build),('raw',raw)]:
    for p in sorted(base.rglob('*')):
     if p.is_file()and p!=archive and '__pycache__'not in p.parts:add(p,prefix+'/'+str(p.relative_to(base)))
   for base,prefix,pattern in [(HERE,'tables','*.csv'),(HERE/'live','tables/live','*.csv'),(frozen/'archive/experiments/wk-whole-kernel','runner/experiments/wk-whole-kernel','*.py')]:
    for p in sorted(base.glob(pattern)):add(p,prefix+'/'+p.name)
   for p in sorted(HERE.glob('*.py')):add(p,'readers/followup/'+p.name)
   for n in ['run.py','report.py']:add(HERE.parent/'local-atomic-authority'/n,'readers/prior/'+n)
   add(ROOT/'tools/componentizer/idioms/test_field_write_table.py','readers/test_field_write_table.py')
   add(frozen/'tools/kvm_guest.py','runner/tools/kvm_guest.py')
  with zipfile.ZipFile(archive)as z:
   assert z.testzip()is None
   for r in inventory:assert sha(z.read(r['member']))==r['sha256']
  table(HERE/'archive-readback.csv',inventory);print(json.dumps(dict(archived=len(inventory),compressed_bytes=archive.stat().st_size)))
 elif a.step=='seal':
  # Keep the first faulty reader as a diagnostic, then freeze its correction
  # and refusal before any deletion. No execution artifacts are changed.
  pending=raw/'replay-inputs-final.zip';inventory=[]
  with zipfile.ZipFile(archive)as before,zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   def add(name,b,borrowed=False):
    z.writestr(name,b);inventory.append(dict(member=name,bytes=len(b),sha256=sha(b),borrowed_symlink=borrowed))
   old={r['member']:r for r in csv.DictReader((HERE/'archive-readback.csv').open())}
   for name in before.namelist():
    target='readers/initial-retain.py'if name=='readers/followup/retain.py'else name
    add(target,before.read(name),old[name]['borrowed_symlink']=='True')
   for name,path in [('readers/followup/retain.py',Path(__file__)),('raw/initial-independent-entry-alias-refusal.json.gz',raw/'initial-independent-entry-alias-refusal.json.gz'),('tables/independent-readback.csv',HERE/'independent-readback.csv'),('analysis.md',HERE/'analysis.md')]:add(name,path.read_bytes())
  with zipfile.ZipFile(pending)as z:
   assert z.testzip()is None
   for r in inventory:assert sha(z.read(r['member']))==r['sha256']
  pending.replace(archive);table(HERE/'archive-readback.csv',inventory);print(json.dumps(dict(sealed=len(inventory))))
 else:
  results=[]
  with tempfile.TemporaryDirectory(prefix='.replay-',dir=raw)as tmp:
   tmp=Path(tmp)
   with zipfile.ZipFile(archive)as z:z.extractall(tmp)
   def command(label,args):
    argv=list(map(str,args));q=subprocess.run(argv,cwd=ROOT,capture_output=True);(raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0));q.check_returncode()
   # Every extracted file is actual saved content, including formerly borrowed
   # objects; only host paths are rebased. No compiler or KVM executes here.
   command('independent-admission-replay',['python3',tmp/'readers/prior/report.py',tmp/'raw','--runner',tmp/'runner/experiments/wk-whole-kernel','--metadata',tmp/'tables/host-controls.csv','--out',tmp/'admission'])
   for p in sorted((tmp/'admission').glob('*.csv')):
    assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
    results.append(dict(scope='paired source/bytecode and subprogram verdicts',table=p.name,bytes=p.stat().st_size,byte_identical=True))
   entry=tmp/'raw/entry';(entry/'kvm').symlink_to('runtime',target_is_directory=True);path=entry/'runtime/input-files.json.gz';data=json.loads(gzip.decompress(path.read_bytes()))
   for k,v in data.items():
    if v.startswith(str(build)):data[k]=str(tmp/'build')+v.removeprefix(str(build))
   path.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
   ready=json.loads((tmp/'build/entry/ready.json').read_text())
   for r in ready:
    for k in ['object','fields']:r[k]=str(tmp/'build')+r[k].removeprefix(str(build))
   (tmp/'ready.json').write_text(json.dumps(ready));(entry/'current-functions.json.gz').unlink(missing_ok=True)
   command('independent-entry-replay',['python3',tmp/'build/entry/source/experiments/rt-live/ondemand_collect.py','--run',entry,'--out',tmp/'live','--baseline',tmp/'build/entry/baseline.json','--prepared',tmp/'ready.json','--candidates',tmp/'build/entry/intake/manifest.json.gz','--busybox',tmp/'build/entry/busybox.csv'])
   for p in sorted((tmp/'live').glob('*.csv')):
    assert p.read_bytes()==(HERE/'live'/p.name).read_bytes(),p.name
    results.append(dict(scope='native compiled failure rollback',table=p.name,bytes=p.stat().st_size,byte_identical=True))
  table(HERE/'independent-readback.csv',results);print(json.dumps(dict(replayed=len(results),compiler_or_KVM_calls=0)))
if __name__=='__main__':main()
