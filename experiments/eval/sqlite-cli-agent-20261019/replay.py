"""Reproduce primary tables solely from packed KVM exports and frozen readers."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'));from archive_replay import expand_run

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='wk-sqlite-cli-packed-')as folder:
  t=Path(folder);expand_run(raw/'measurement',t/'data/measurement')
  with zipfile.ZipFile(raw/'readers.zip')as z:assert z.testzip()is None;z.extractall(t)
  args=[sys.executable,str(t/'repository/experiments/eval/sqlite-cli-agent-20261019/report.py'),'--raw',str(t/'data'),'--out',str(t/'tables'),'--view',str(t/'view')]
  p=subprocess.run(args,capture_output=True);assert p.returncode==0,p.stderr.decode()
  result=json.loads(p.stdout);actual=sorted((t/'tables').glob('*.csv'));expected=sorted(out.glob('*.csv'));assert[p.name for p in actual]==[p.name for p in expected]
  checked=[]
  for p in actual:
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checked.append(dict(table=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical fromoriginal packed KVM exports andfrozen readers',compiler_calls=0,KVM_calls=0))
  return result,checked

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r,c=check(a.raw,a.out);print(json.dumps(dict(result=r,tables=len(c))),flush=True)
