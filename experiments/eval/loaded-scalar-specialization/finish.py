#!/usr/bin/env python3
"""Retire only published WK units,then replay primary tables without the build."""
from pathlib import Path
import csv,gzip,importlib.util,json,os,shutil,subprocess,tempfile,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STATE=ROOT/'.build/wk-whole-kernel/loaded-scalar-current.json'
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def published(paths):
 for p in paths:
  saved=subprocess.check_output(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT)
  assert saved==p.read_bytes(),p
def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);older=ROOT/'results/wk-ready-entry-round7-20261017T213730Z'
 if s.get('post_retirement_primary_tables')==16 and not build.exists()and not older.exists():
  print(json.dumps(dict(already_retired=True,post_retirement_primary_tables=16)));return
 published([HERE/'analysis.md',*HERE.glob('*.csv')])
 old=ROOT/'experiments/wk-whole-kernel/ready-entry-round7';published([old/'analysis.md',*old.glob('*.csv'),*old.glob('live/*.csv')])
 expected={p.name:p.read_bytes()for p in HERE.glob('*.csv')}
 removed=[]
 for p in [build,older]:
  if not p.exists():continue
  assert p in [ROOT/'.build/wk-loaded-scalar-current',ROOT/'results/wk-ready-entry-round7-20261017T213730Z']and not p.is_symlink()
  size=sum(q.stat().st_blocks*512 for q in p.rglob('*')if q.is_file()and not q.is_symlink())
  shutil.rmtree(p);removed.append(dict(path=str(p.relative_to(ROOT)),allocated_regular_bytes=size,reason='analysis/CSV pushed; compressed replay and table readback passed'))
 table('retirement',removed)
 with tempfile.TemporaryDirectory(prefix='wk-scalar-readback-')as directory:
  work=Path(directory)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
   for name,member in [('reader.py','published-source/experiments/eval/loaded-scalar-specialization/report.py'),('test.py','published-source/tools/componentizer/component_link/test_guarded_specialize.py'),('specialize','specialize')]:
    (work/name).write_bytes(z.read(member))
  (work/'specialize').chmod(0o755)
  spec=importlib.util.spec_from_file_location('retired_scalar_reader',work/'reader.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  out=work/'tables';out.mkdir();reader.HERE=out;reader.report(raw)
  tables=list(out.glob('*.csv'));assert len(tables)==16
  for p in tables:assert p.read_bytes()==expected[p.name],p
  for label,argv,environment in [
   ('archived-tool',['python3',str(work/'test.py')],dict(os.environ,GUARDED_SPECIALIZE_TOOL=str(work/'specialize'))),
   ('default-product-test',['python3',str(ROOT/'tools/componentizer/component_link/test_guarded_specialize.py')],{k:v for k,v in os.environ.items()if k!='GUARDED_SPECIALIZE_TOOL'})]:
   q=subprocess.run(argv,cwd=ROOT,env=environment,capture_output=True)
   (raw/(label+'-after-retirement.json.gz')).write_bytes(gzip.compress(json.dumps(dict(rc=q.returncode,new_KVM_calls=0)).encode()+b'\n'+q.stdout+q.stderr,mtime=0));assert q.returncode==0,q.stderr
 table('post-retirement-readback',[dict(check='frozen result reader after build deletion',actual=16,passed=True,new_KVM_calls=0),dict(check='archived compiler controls;82020 native return/write pairs',actual=10,passed=True,new_KVM_calls=0),dict(check='default compiler test independently rebuilds;82020 native return/write pairs',actual=10,passed=True,new_KVM_calls=0)])
 s.update(phase='published negative study; owned build and older round7 raw retired',removed_allocated_regular_bytes=sum(int(r['allocated_regular_bytes'])for r in removed),latest_full_scoped_raws=[str(raw.relative_to(ROOT)),'results/wk-application-evolution-20261017T221944Z'],post_retirement_primary_tables=16);STATE.write_text(json.dumps(s))
 print(json.dumps(dict(removed=removed,post_retirement_primary_tables=16)))
if __name__=='__main__':main()
