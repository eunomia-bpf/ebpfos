"""Archive the scoped compiler inputs and replay body/entry reporting independently."""
from pathlib import Path
import gzip,hashlib,json,os,stat,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

from tools.eval.cli import command as evaluation_command

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text());raw=Path(state['raw']);work=Path(state['build']);out=Path(state['out'])
 archive=raw/'derived-inputs.zip';files=[];links=[]
 command=json.loads(gzip.decompress((raw/'prepare-command.json.gz').read_bytes()).split(b'\n',1)[0])['argv']
 borrowed=[Path(command[command.index(flag)+1])for flag in ['--native-pass','--storage-pass','--null-pass','--global-bounds-pass','--percpu-bounds-pass']]
 compiler=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T152115Z'
 borrowed.extend([compiler/'loader',compiler/'result-codec'])
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in sorted(work.rglob('*')):
   mode=p.lstat().st_mode
   if stat.S_ISREG(mode):z.write(p,'build/'+str(p.relative_to(work)));files.append(p)
   elif stat.S_ISLNK(mode):z.writestr('symlinks/'+str(p.relative_to(work)),os.readlink(p));links.append(p)
  for p in (ROOT/'runtime').rglob('*.py'):z.write(p,'repository/'+str(p.relative_to(ROOT)))
  for p in Path(__file__).parent.glob('context_*.py'):z.write(p,'repository/'+str(p.relative_to(ROOT)))
  for p in borrowed:z.write(p,'borrowed-compiler-tools/'+p.name)
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for p in files:assert z.read('build/'+str(p.relative_to(work)))==p.read_bytes()
  for p in links:assert z.read('symlinks/'+str(p.relative_to(work))).decode()==os.readlink(p)
  for p in borrowed:assert z.read('borrowed-compiler-tools/'+p.name)==p.read_bytes()
  members=len(z.namelist())
 table(out,'archives',[dict(archive=str(archive.relative_to(ROOT)),members=members,bytes=archive.stat().st_size,actual_regular_member_readbacks=len(files),actual_symlink_readbacks=len(links),CRC='pass',canonical_copies=0)])
 table(out,'compiler-inputs',[dict(input=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,retained_member='borrowed-compiler-tools/'+p.name)for p in borrowed])
 checks=[]
 with tempfile.TemporaryDirectory(prefix='context-replay-',dir=work)as temporary,zipfile.ZipFile(archive)as z:
  temp=Path(temporary);repository=temp/'repository';result=temp/'tables';result.mkdir()
  for name in z.namelist():
   if name.startswith('repository/'):
    p=temp/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
  (result/'preparation.csv').write_bytes((out/'preparation.csv').read_bytes())
  report=repository/'tools/eval/whole_image/context_report.py'
  p=subprocess.run([*evaluation_command(report),str(raw),str(result)],cwd=repository,capture_output=True)
  (raw/'independent-reader.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=p.returncode,compiler_calls=0,KVM_calls=0)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
  assert p.returncode==0,p.stderr.decode()
  for p in sorted(result.glob('*.csv')):
   if p.name=='preparation.csv':continue # Consumed input, not independently derived output.
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checks.append(dict(table=p.name,bytes=p.stat().st_size,byte_identical=True,compiler_calls=0,KVM_calls=0))
 table(out,'independent-readback',checks)
 print(json.dumps(dict(archive_members=members,archive_bytes=archive.stat().st_size,reproduced_tables=len(checks))),flush=True)
