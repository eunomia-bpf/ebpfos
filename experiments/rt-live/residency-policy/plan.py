#!/usr/bin/env python3
"""Data-only task sessions for the common RT runner and native policy oracle."""
import argparse,json
from pathlib import Path
PHASES=[('00-demand','demand'),('01-eager','eager'),('02-mixed','mixed'),('03-reverse','reverse'),('04-demand','demand'),('05-mixed','mixed'),('06-eager','eager'),('07-native','demand')]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['image','controller','manager','task-manager','application','demand','eager','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--observer',type=Path);p.add_argument('--jobs',nargs=2,type=int,default=[32,256]);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 files={n:str(getattr(a,k).resolve())for n,k in [('controller','controller'),('manager.o','manager'),('task-manager.o','task_manager'),('memory-app','application')]}
 function='__x64_sys_mlock2';catalogs=[str(a.demand.resolve()),str(a.eager.resolve())];sessions=[]
 if a.observer:
  sample=out/'sample.json';sample.write_text(json.dumps([dict(function=function,slot=0,result_bits=64,scalar_differential=False)]));files.update({'observer.o':str(a.observer.resolve()),'sample.json':str(sample)})
 native=[]
 for group in range(2):
  commands=[];history=[];selected=None;loaded=set()
  for stage,(phase,policy)in enumerate(PHASES):
   target=None if phase=='07-native'else 0 if policy=='demand'else 1 if policy=='eager'else 1-group if policy=='mixed'else group
   eager=int(policy=='eager'or(policy=='mixed'and group==0)or(policy=='reverse'and group==1))
   if target is None:command=dict(op='unlink',functions=[function],require_all=True)
   else:
    command=dict(op='link',functions=[function],require_all=True)
    if target not in loaded:command['catalog']=catalogs[target];loaded.add(target)
    else:command['candidates']={function:target}
   if target!=selected:history.append(selected);selected=target
   commands.append(command);commands.append(dict(op='exec',argv=['/memory-app',str(group),phase,str(stage),*map(str,a.jobs),str(eager),str(int(target is None))],stdout=f'/output/g{group}-{phase}.csv',native_stdout=f'g{group}-{phase}.csv'))
  while history:commands.append(dict(op='rollback'));selected=history.pop()
  assert selected is None
  path=out/f'commands-{group}.jsonl';path.write_text(''.join(json.dumps(c)+'\n'for c in commands));job=dict(scope='task',catalog=catalogs[0],commands=str(path))
  if a.observer:job['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
  sessions.append(job)
 for stage,(phase,policy)in enumerate(PHASES):
  for group in range(2):
   eager=int(policy=='eager'or(policy=='mixed'and group==0)or(policy=='reverse'and group==1))
   native.extend([f'/memory-app {group} {phase} {stage} {a.jobs[0]} {a.jobs[1]} {eager} 1 > /output/g{group}-{phase}.csv &',f'p{group}=$!'])
  native.extend(['wait "$p0" || exit 1','wait "$p1" || exit 1'])
 plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',launch_prefix=['/memory-app','launch'],files=files,sessions=sessions,native='\n'.join(native)+'\n',memory_mib=4096,timeout_seconds=600,
  compare=[dict(native=f'g{g}-{phase}.csv',compiled=f'g{g}-{phase}.csv')for phase,_ in PHASES for g in range(2)],
  table_checks=[dict(arm=arm,file=f'memory-{g}-{phase}-process.csv',equals=dict(errors=0,jobs=a.jobs[g]))for arm in ['native','compiled']for phase,_ in PHASES for g in range(2)],
  compare_tables=[dict(file=f'memory-{g}-{phase}-jobs.csv',columns=['job','digest','errors'])for phase,_ in PHASES for g in range(2)],policy_oracle='native uses Linux flags0/1; compiled always requests deferred flag1, with eager policy choosing population; not unchanged mlock2 resource semantics')
 (out/'plan.json').write_text(json.dumps(plan,indent=2));print(out/'plan.json')
if __name__=='__main__':main()
