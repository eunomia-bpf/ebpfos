"""Rebuild the key tables from original packed KVM outputs, without a compiler."""
from pathlib import Path
import gzip,json,subprocess,sys,tarfile,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='wk-switch-trace-replay-',dir=ROOT/'.build/wk-whole-kernel') as temp:
  temp=Path(temp);work=temp/'work';work.mkdir();virtual=temp/'raw';(virtual/'kvm').mkdir(parents=True)
  with zipfile.ZipFile(raw/'reader-inputs.zip') as z:
   assert z.testzip()is None
   for name in z.namelist():
    p=temp/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
  (work/'decode').write_bytes((temp/'decoder').read_bytes());(work/'decode').chmod(0o755)
  (virtual/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  for packed in (raw/'kvm').glob('*-output.tar.gz'):
   label=packed.name.removesuffix('-output.tar.gz');target=virtual/'kvm'/label;target.mkdir()
   (virtual/'kvm'/(label+'-command.json.gz')).symlink_to(raw/'kvm'/(label+'-command.json.gz'))
   with tarfile.open(packed) as z:
    for item in z:
     if item.isfile():
      p=target/(item.name.removeprefix('./')+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(z.extractfile(item).read(),mtime=0))
  result=temp/'tables';argv=[sys.executable,str(temp/'repository/experiments/eval/entry-switch-trace/report.py'),'--raw',str(virtual),'--work',str(work),'--out',str(result),'--identity',str(raw.relative_to(ROOT))]
  p=subprocess.run(argv,capture_output=True);assert p.returncode==0,p.stderr.decode()
  checked=[]
  for p in result.glob('*.csv'):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name;checked.append(p.name)
  return checked

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-trace-current.json').read_text());print(json.dumps(check(Path(s['raw']),HERE)),flush=True)
if __name__=='__main__':main()
