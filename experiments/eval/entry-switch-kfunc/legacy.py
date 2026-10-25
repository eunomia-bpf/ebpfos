"""Check the new optional global reader on the preceding real RAW-clock loop."""
from pathlib import Path
import csv,gzip,importlib.util,json,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'agent-evolution-memory-20261018'))
from archive_replay import expand_run
from runtime.measure.measurement import report,table

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-kfunc-current.json').read_text());raw,work=Path(s['raw']),Path(s['build'])
 source=ROOT/'results/wk-agent-evolution-memory-20261018T212833Z/round2'
 with tempfile.TemporaryDirectory(prefix='legacy-',dir=work)as d:
  temp=Path(d);mirror=expand_run(source,temp/'raw');old_path=temp/'before.py';old_path.write_bytes(gzip.decompress((source/'common-reader-source.py.gz').read_bytes()))
  spec=importlib.util.spec_from_file_location('old_measurement',old_path);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
  before,after=temp/'before',temp/'after';old.report(mirror,before);report(mirror,after)
  assert {p.name for p in before.glob('*.csv')}=={p.name for p in after.glob('*.csv')}
  checks=[]
  for p in sorted(before.glob('*.csv')):
   a=list(csv.DictReader(p.open()));b=list(csv.DictReader((after/p.name).open()));changed=[]
   assert len(a)==len(b)
   for x,y in zip(a,b):
    assert set(x)==set(y)
    for k in x:
     if x[k]!=y[k]:
      assert p.name=='measurement-command-costs.csv'and k=='scope',(p.name,k,x[k],y[k]);changed.append(k)
   checks.append(dict(table=p.name,rows=len(a),execution_fields='identical',scope_annotation_corrections=len(changed),compiler_calls=0,KVM_calls=0))
  assert not (after/'measurement-kernel-switches.csv').exists()
 table(HERE,'legacy-compatibility',checks)
 (raw/'legacy-compatibility.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source.relative_to(ROOT)),tables=checks,scope='new global optional-reader branch on actual retained RAW-clock memory loop;only prior scope-label corrections differ')).encode(),mtime=0))
 print(json.dumps(dict(tables=len(checks),rows=sum(r['rows']for r in checks),scope_annotation_corrections=sum(r['scope_annotation_corrections']for r in checks),compiler_calls=0,KVM_calls=0)),flush=True)

if __name__=='__main__':main()
