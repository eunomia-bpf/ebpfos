"""Rebuild the key CSVs from the original packed KVM outputs."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'))
from archive_replay import expand_run

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='minisign-replay-',dir=ROOT/'.build/wk-whole-kernel')as d:
  temp=Path(d);virtual=expand_run(raw,temp/'raw')
  with zipfile.ZipFile(raw/'readers.zip')as z:assert z.testzip()is None;z.extractall(temp)
  tables=temp/'tables'
  command=[sys.executable,str(temp/'repository/experiments/eval/minisign-transfer-20261019/report.py'),'--raw',str(virtual),'--out',str(tables)]
  p=subprocess.run(command,capture_output=True);assert p.returncode==0,p.stderr.decode()
  checks=[]
  for p in sorted(tables.glob('*.csv')):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checks.append(dict(table=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical fromsix original packed outputs',compiler_calls=0,KVM_calls=0))
  assert checks
  return checks

if __name__=='__main__':
 state=json.loads((ROOT/'.build/wk-whole-kernel/minisign-current.json').read_text());print(json.dumps(check(Path(state['raw']),HERE)))
