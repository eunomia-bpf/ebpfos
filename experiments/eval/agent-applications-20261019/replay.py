"""Rebuild every primary table from original packed guest outputs."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,tarfile,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='applications-replay-',dir=ROOT/'.build/wk-whole-kernel')as d:
  temp=Path(d);virtual=temp/'raw';(virtual/'kvm').mkdir(parents=True)
  with zipfile.ZipFile(raw/'readers.zip')as z:assert z.testzip()is None;z.extractall(temp)
  (virtual/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  archives=list((raw/'kvm').glob('*-output.tar.gz'));assert len(archives)==6
  for archive in archives:
   label=archive.name.removesuffix('-output.tar.gz');target=virtual/'kvm'/label;target.mkdir()
   (virtual/'kvm'/(label+'-command.json.gz')).symlink_to(raw/'kvm'/(label+'-command.json.gz'))
   with tarfile.open(archive)as z:
    for member in z:
     if member.isfile():
      p=target/(member.name.removeprefix('./')+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(z.extractfile(member).read(),mtime=0))
  tables=temp/'tables'
  p=subprocess.run([sys.executable,str(temp/'repository/experiments/eval/agent-applications-20261019/report.py'),'--raw',str(virtual),'--out',str(tables)],capture_output=True)
  assert p.returncode==0,p.stderr.decode()
  checks=[]
  for p in sorted(tables.glob('*.csv')):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checks.append(dict(table=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical fromoriginal packed outputs',compiler_calls=0,KVM_calls=0))
  assert checks
  return checks

if __name__=='__main__':
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-applications-current.json').read_text())
 print(json.dumps(check(Path(state['raw']),HERE)))
