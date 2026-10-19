#!/usr/bin/env python3
"""Data-only cooperative workload plan for the shared named runtime."""
import argparse,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['image','controller','manager','task-manager','application','pairs','bulk','observer','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--jobs',type=int,default=64);p.add_argument('--stale-rollback',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 files={'controller':str(a.controller.resolve()),'manager.o':str(a.manager.resolve()),'task-manager.o':str(a.task_manager.resolve()),'group-app':str(a.application.resolve()),'observer.o':str(a.observer.resolve())}
 function='__x64_sys_getgroups';sample=a.out/'sample.json';sample.write_text(json.dumps([dict(function=function,slot=0,result_bits=64,scalar_differential=False)]));files['sample.json']=str(sample.resolve())
 sessions=[]
 for group in range(2):
  first,second=(a.pairs,a.bulk)if group==0 else(a.bulk,a.pairs)
  commands=[dict(op='offer_view',history=0,expect_errno=-107),dict(op='spawn',argv=['/group-app',str(group),str(a.jobs)],inherit_views=[0],view_channel=True,ready=True,stdout=f'/output/g{group}.csv')]
  for catalog,position in [(first,1),(second,2)]:
   commands.append(dict(op='link',functions=[function],catalog=str(catalog.resolve()),require_all=True))
   commands.append(dict(op='offer_view',history=position))
  commands.extend([dict(op='rollback'),dict(op='rollback'),dict(op='offer_view',history=True,expect_errno=-22),dict(op='offer_view',history=1,expect_errno=-22),dict(op='offer_view',history=0),dict(op='join'),dict(op='offer_view',history=0,expect_errno=-107)])
  path=a.out/f'commands-{group}.jsonl';path.write_text(''.join(json.dumps(c)+'\n'for c in commands))
  environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
  if a.stale_rollback:environment+=' RT_STALE_CREDENTIAL_ROLLBACK=1'
  sessions.append(dict(scope='task',catalog=str(a.pairs.resolve()),commands=str(path.resolve()),environment=environment))
 native=f'/group-app 0 {a.jobs} > /output/g0.csv &\np0=$!\n/group-app 1 {a.jobs} > /output/g1.csv &\np1=$!\nwait "$p0" || exit 1\nwait "$p1" || exit 1\n'
 plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=sessions,native=native,launch_prefix=['/group-app','launch','4097'],memory_mib=4096,timeout_seconds=300,compare=[dict(native=f'g{g}.csv',compiled=f'g{g}.csv')for g in range(2)],table_checks=[dict(arm=arm,file=f'cooperative-{g}.csv',equals=dict(errors=0,requests=a.jobs,begin_errno=0,finish_errno=0))for arm in ['native','compiled']for g in range(2)],compare_tables=[dict(file=f'cooperative-{g}.csv',columns=['phase','requests','errors','digest','groups','base','credential_update','refused_update'])for g in range(2)])
 (a.out/'plan.json').write_text(json.dumps(plan,indent=2));print(a.out/'plan.json')
if __name__=='__main__':main()
