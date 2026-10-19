"""Replay compact primary tables from original packed KVM exports and frozen readers."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'));from archive_replay import expand_run

def invoke(raw,out,workspace):
 p=subprocess.run([sys.executable,str(workspace/'repository/experiments/eval/accounting-service-agent-20261019/report.py'),'--raw',str(raw),'--out',str(out)],capture_output=True)
 assert p.returncode==0,p.stderr.decode();return json.loads(p.stdout)

def check(raw,out):
 with tempfile.TemporaryDirectory(prefix='wk-service-packed-')as folder:
  temp=Path(folder);virtual=expand_run(raw,temp/'raw')
  with zipfile.ZipFile(raw/'readers.zip')as z:assert z.testzip()is None;z.extractall(temp)
  tables=temp/'tables';result=invoke(virtual,tables,temp);checked=[]
  for p in sorted(tables.glob('*.csv')):
   assert p.read_bytes()==(out/p.name).read_bytes(),p.name
   checked.append(dict(table=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),result='byte-identical fromoriginal packed KVM exports;full-table pilot excluded',compiler_calls=0,KVM_calls=0))
  return result,checked
if __name__=='__main__':
 s=json.loads((ROOT/'.build/wk-whole-kernel/accounting-service-current.json').read_text());r,c=check(Path(s['raw']),HERE);print(json.dumps(dict(result=r,tables=len(c))),flush=True)
