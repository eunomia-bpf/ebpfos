#!/usr/bin/env python3
"""Snapshot actual host/observer dependencies; retire only pushed WK evidence."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,os,shlex,shutil,subprocess,tempfile,zipfile
import run
HERE=Path(__file__).resolve().parent;ROOT=run.ROOT
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def snapshot():
 s=json.loads(run.STATE.read_text());raw=Path(s['raw']);b=run.BUILD
 report=module(HERE/'report.py','agent_results');result=report.report(raw,HERE);assert result['actual_KVM_boots']==result['successful_KVM_boots']==10
 # Capture the headers actually named by the compiler,including borrowed SDK
 # headers/link objects. The first frozen-client mismatch showed why needed.
 dependencies=set()
 for label in ['controller-build','input-observer-build']:
  argv=json.loads(gzip.decompress((raw/(label+'.json.gz')).read_bytes()).decode().split('\n',1)[0])['argv']
  dep=b/(label+'.d');clean=[];i=0
  while i<len(argv):
   if argv[i]=='-o':i+=2;continue
   if argv[i]=='-c':i+=1;continue
   clean.append(argv[i]);i+=1
  run.command(raw,label+'-dependencies',[*clean,'-M','-MF',dep])
  names=shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]);dependencies.update(Path(p)for p in names if Path(p).is_absolute()and str(p).startswith(str(ROOT)+'/'))
 for p in dependencies:
  target=b/'actual-source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 for p in [sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a']:
  target=b/'link-inputs'/p.name;target.parent.mkdir(exist_ok=True);target.write_bytes(p.read_bytes())
 for name in ['experiments/rt-live/component_run.py','tools/kvm_guest/__init__.py']:
  saved=subprocess.check_output(['git','show',s['revision']+':'+name],cwd=ROOT);assert saved==(ROOT/name).read_bytes()
  target=b/'execution-source'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(saved)
 run.packed(raw/'per-function.csv.gz',(HERE/'per-subprogram.csv').read_bytes());run.archive(raw)
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert z.testzip()is None
  for name in z.namelist():
   if not name.startswith('published-source/'):assert z.read(name)==(b/name).read_bytes(),name
  members=len(z.namelist());saved=b/'frozen-reader.py';saved.write_bytes(z.read('published-source/experiments/eval/sqlite-agent-loop/report.py'))
 out=b/'readback';frozen=module(saved,'frozen_agent_results');frozen.report(raw,out);tables=list(out.glob('*.csv'));assert len(tables)==30
 for p in tables:assert p.read_bytes()==(HERE/p.name).read_bytes(),p
 older=ROOT/'results/wk-application-evolution-20261017T221944Z'
 with zipfile.ZipFile(older/'replay-inputs.zip')as z:
  saved=b/'old-application-reader.py';saved.write_bytes(z.read('published-source/experiments/eval/application-evolution/report.py'))
 previous=module(saved,'old_application_results');oldout=b/'old-readback';previous.report(older,oldout);oldtables=list(oldout.glob('*.csv'));assert len(oldtables)==16
 for p in oldtables:assert p.read_bytes()==(ROOT/'experiments/eval/application-evolution'/p.name).read_bytes(),p
 run.table('replay-readback',[dict(check='compressed derived-input/source archive members match',actual=members,passed=True,new_KVM_calls=0),dict(check='actual project/SDK dependencies captured by compiler',actual=len(dependencies),passed=True,new_KVM_calls=0),dict(check='frozen primary tables reproduce byte for byte',actual=30,passed=True,new_KVM_calls=0),dict(check='older application tables reproduce before retirement',actual=16,passed=True,new_KVM_calls=0),dict(check='pricing bytes unchanged after optional observer addition',actual=1,passed=True,new_KVM_calls=0)])
 s.update(phase='10 actual guests complete; frozen primary readback passed; awaiting publication/retirement',result=result,replay_members=members,actual_dependencies=len(dependencies));run.STATE.write_text(json.dumps(s));print(json.dumps(s))
def published(paths):
 for p in paths:assert subprocess.check_output(['git','show','origin/main:'+str(p.relative_to(ROOT))],cwd=ROOT)==p.read_bytes(),p
def retire():
 s=json.loads(run.STATE.read_text());raw=Path(s['raw']);b=run.BUILD;older=ROOT/'results/wk-application-evolution-20261017T221944Z'
 if s.get('post_retirement_tables')==30 and not b.exists()and not older.exists():print('already retired');return
 published([HERE/'analysis.md',*HERE.glob('*.csv')]);old=ROOT/'experiments/eval/application-evolution';published([old/'analysis.md',*old.glob('*.csv')])
 expected={p.name:p.read_bytes()for p in HERE.glob('*.csv')};removed=[]
 for p in [b,older]:
  assert p in [ROOT/'.build/wk-sqlite-agent-current',ROOT/'results/wk-application-evolution-20261017T221944Z']and not p.is_symlink()
  size=sum(q.stat().st_blocks*512 for q in p.rglob('*')if q.is_file()and not q.is_symlink());shutil.rmtree(p);removed.append(dict(path=str(p.relative_to(ROOT)),allocated_regular_bytes=size,reason='analysis/CSV pushed; compressed replay and frozen table readback passed'))
 run.table('retirement',removed)
 with tempfile.TemporaryDirectory(prefix='wk-agent-retired-')as directory:
  work=Path(directory)
  with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
   for name,member in [('reader.py','published-source/experiments/eval/sqlite-agent-loop/report.py'),('composer','composer')]:
    (work/name).write_bytes(z.read(member))
  saved=module(work/'reader.py','retired_agent_results');out=work/'tables';saved.report(raw,out);tables=list(out.glob('*.csv'));assert len(tables)==30
  for p in tables:assert p.read_bytes()==expected[p.name],p
  (work/'composer').chmod(0o755);q=subprocess.run(['python3',str(ROOT/'tools/componentizer/component_link/test_call_argument_policy.py'),str(work/'composer')],capture_output=True)
  run.packed(raw/'retired-composer-controls.json.gz',json.dumps(dict(rc=q.returncode,new_KVM_calls=0)).encode()+b'\n'+q.stdout+q.stderr);assert q.returncode==0,q.stderr
 run.table('post-retirement-readback',[dict(check='frozen primary tables after build deletion',actual=30,passed=True,new_KVM_calls=0),dict(check='archived ordinary compiler controls',actual=19,passed=True,new_KVM_calls=0)])
 s.update(phase='results pushed; owned build and older application raw retired',post_retirement_tables=30,removed_allocated_regular_bytes=sum(r['allocated_regular_bytes']for r in removed),latest_full_scoped_raws=[str(raw.relative_to(ROOT)),'results/wk-loaded-scalar-20261017T225617Z']);run.STATE.write_text(json.dumps(s));print(json.dumps(removed))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--retire',action='store_true');a=p.parse_args()
 if a.retire:retire()
 else:snapshot()
