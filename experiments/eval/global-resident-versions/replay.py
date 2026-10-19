"""Reconstruct the scoped extracts from the eight original packed guest outputs."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,tarfile,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='wk-global-replay-',dir=ROOT/'.build/wk-whole-kernel')as d:
  temp=Path(d);virtual=temp/'raw';(virtual/'kvm').mkdir(parents=True)
  with zipfile.ZipFile(raw/'readers.zip')as z:
   assert z.testzip()is None;z.extractall(temp)
  (virtual/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  for name in ['commands.jsonl.gz','old-commands.jsonl.gz']:(virtual/name).symlink_to(raw/name)
  archives=list((raw/'kvm').glob('*-output.tar.gz'));assert len(archives)==8
  for archive in archives:
   label=archive.name.removesuffix('-output.tar.gz');target=virtual/'kvm'/label;target.mkdir()
   (virtual/'kvm'/(label+'-command.json.gz')).symlink_to(raw/'kvm'/(label+'-command.json.gz'))
   with tarfile.open(archive)as z:
    for member in z:
     if member.isfile():
      p=target/(member.name.removeprefix('./')+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(z.extractfile(member).read(),mtime=0))
  tables=temp/'tables';p=subprocess.run([sys.executable,str(temp/'repository/experiments/eval/global-resident-versions/report.py'),'--raw',str(virtual),'--out',str(tables)],capture_output=True);assert p.returncode==0,p.stderr.decode()
  checks=[]
  for p in sorted(tables.glob('*.csv')):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checks.append(dict(table=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical',compiler_calls=0,KVM_calls=0))
  return checks

if __name__=='__main__':
 s=json.loads((ROOT/'.build/wk-whole-kernel/global-resident-current.json').read_text());print(json.dumps(check(Path(s['raw']),HERE)),flush=True)
