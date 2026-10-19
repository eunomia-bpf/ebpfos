"""Reconstruct extracts from the actual packed KVM outputs, without execution."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,tarfile,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='wk-switch-kfunc-replay-',dir=ROOT/'.build/wk-whole-kernel')as d:
  temp=Path(d);virtual=temp/'raw';(virtual/'kvm').mkdir(parents=True)
  with zipfile.ZipFile(raw/'reader-inputs.zip')as z:
   assert z.testzip()is None
   z.extractall(temp)
  (virtual/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  for packed in (raw/'kvm').glob('*-output.tar.gz'):
   label=packed.name.removesuffix('-output.tar.gz');target=virtual/'kvm'/label;target.mkdir()
   (virtual/'kvm'/(label+'-command.json.gz')).symlink_to(raw/'kvm'/(label+'-command.json.gz'))
   with tarfile.open(packed)as z:
    for item in z:
     if item.isfile():
      p=target/(item.name.removeprefix('./')+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(z.extractfile(item).read(),mtime=0))
  result=temp/'tables';args=[sys.executable,str(temp/'repository/experiments/eval/entry-switch-kfunc/report.py'),'--raw',str(virtual),'--out',str(result),'--identity',str(raw)]
  p=subprocess.run(args,capture_output=True);assert p.returncode==0,p.stderr.decode()
  checked=[]
  for p in result.glob('*.csv'):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name;checked.append(dict(table=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical',compiler_calls=0,KVM_calls=0))
  return checked

if __name__=='__main__':
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-kfunc-current.json').read_text());print(json.dumps(check(Path(s['raw']),HERE)),flush=True)
