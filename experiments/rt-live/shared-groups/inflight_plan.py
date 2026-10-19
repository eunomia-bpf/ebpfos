#!/usr/bin/env python3
"""Plan data for shared task spawn/join switching; tools/rt.py run owns guests."""
import argparse,gzip,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['image','controller','manager','task-manager','application','pairs','bulk','adaptive','incompatible','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--observer',type=Path);p.add_argument('--jobs',type=int,default=16384)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 prepared=json.loads(gzip.decompress(a.pairs.read_bytes()));function=prepared[0]['function']
 files={'controller':str(a.controller.resolve()),'manager.o':str(a.manager.resolve()),'task-manager.o':str(a.task_manager.resolve()),'group-app':str(a.application.resolve())}
 if a.observer:
  sample=out/'sample.json';sample.write_text(json.dumps([dict(function=function,slot=0,result_bits=64,scalar_differential=False)]))
  files.update({'observer.o':str(a.observer.resolve()),'sample.json':str(sample)})
 phases=[('01-pairs',32),('02-bulk',32),('03-adaptive',32),('12-inflight',a.jobs),('13-after',32),('14-adaptive',32),('15-restored',32)]
 sessions=[]
 for group in range(2):
  commands=[];expect=[];selected=None;history=[];offered=set()
  def add(row,**checks):
   commands.append(row);expect.append(checks)
  def choose(target):
   nonlocal selected
   row=dict(op='link'if target is not None else'unlink',functions=[function],require_all=True)
   if target is not None:
    if target not in offered:row['catalog']=str([a.pairs,a.bulk,a.adaptive][target].resolve());offered.add(target)
    else:row['candidates']={function:target}
   if target!=selected:history.append(selected);selected=target
   add(row)
  def rollback():
   nonlocal selected
   add(dict(op='rollback'));selected=history.pop()
  def workload(phase,jobs,background=False):
   add(dict(op='spawn'if background else'exec',argv=['/group-app',str(group),phase,'4097',str(jobs),'wire'],stdout=f'/output/g{group}-{phase}.csv',**(dict(ready=True)if background else{})))
  def alive():add(dict(op='job_status'),running=True)
  choose(0);workload(*phases[0]);choose(1);workload(*phases[1]);choose(2);workload(*phases[2]);choose(1-group)
  workload(*phases[3],background=True);alive()
  add(dict(op='exec',argv=['/bin/true'],expect_errno=-16))
  add(dict(op='spawn',argv=['/bin/true'],expect_errno=-16))
  choose(2);alive()
  add(dict(op='link',functions=[function],catalog=str(a.incompatible.resolve()),require_all=True,expect_errno=-125));alive()
  rollback();alive();choose(None);alive();rollback();alive()
  add(dict(op='join'),children_drained=True);add(dict(op='join',expect_errno=-2))
  workload(*phases[4]);choose(2);workload(*phases[5]);rollback();workload(*phases[6])
  while history:rollback()
  assert selected is None
  path=out/f'commands-{group}.jsonl';path.write_text(''.join(json.dumps(c)+'\n'for c in commands))
  session=dict(scope='task',catalog=str(a.pairs.resolve()),commands=str(path),expect=expect)
  if a.observer:session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
  sessions.append(session)
 native=[]
 for phase,jobs in phases:
  for group in range(2):native.extend([f'/group-app {group} {phase} 4097 {jobs} wire > /output/g{group}-{phase}.csv &',f'p{group}=$!'])
  native.extend(['wait "$p0" || exit 1','wait "$p1" || exit 1'])
 plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',launch_prefix=['/group-app','launch','4097'],memory_mib=4096,timeout_seconds=600,files=files,sessions=sessions,native='\n'.join(native)+'\n',
  compare=[dict(native=f'g{g}-{phase}.csv',compiled=f'g{g}-{phase}.csv')for phase,_ in phases for g in range(2)],
  compare_tables=[dict(file=f'app-{g}-{phase}-jobs.csv',columns=['job','bytes','digest','correct','allow','deny','input_gid','decision'])for phase,_ in phases for g in range(2)],
  table_checks=[dict(arm=arm,file=f'app-{g}-{phase}-process.csv',equals=dict(errors=0,jobs=jobs))for arm in ['native','compiled']for phase,jobs in phases for g in range(2)],
  mixed_phases=['12-inflight'],comparison_policies=['pairs','bulk','inflight','after','adaptive','restored'],algorithm_labels=['pairs','bulk','adaptive'])
 (out/'plan.json').write_text(json.dumps(plan,indent=2));print(out/'plan.json')
if __name__=='__main__':main()
