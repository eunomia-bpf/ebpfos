#!/usr/bin/env python3
"""Data-only named runtime plan for two COW snapshot/hash process groups."""
import argparse,json
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['image','controller','manager','task-manager','application','demand','eager','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--observer',type=Path);p.add_argument('--jobs',nargs=2,type=int,default=[16,256]);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 files={'controller':str(a.controller.resolve()),'manager.o':str(a.manager.resolve()),'task-manager.o':str(a.task_manager.resolve()),'cow-app':str(a.application.resolve())}
 name='__x64_sys_mlock2';commands=[dict(op='link',functions=[name],catalog=str(a.demand.resolve()),require_all=True),dict(op='link',functions=[name],catalog=str(a.eager.resolve()),require_all=True),dict(op='exec',argv=['/cow-app',*map(str,a.jobs)],inherit_views=[0,1,2],stdout='/output/workload.csv'),dict(op='rollback'),dict(op='rollback')]
 path=a.out/'commands.jsonl';path.write_text(''.join(json.dumps(c)+'\n'for c in commands));session=dict(scope='task',catalog=str(a.demand.resolve()),commands=str(path.resolve()))
 if a.observer:
  sample=a.out/'sample.json';sample.write_text(json.dumps([dict(function=name,slot=0,result_bits=64,scalar_differential=False)]));files.update({'sample.json':str(sample.resolve()),'observer.o':str(a.observer.resolve())});session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
 plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[session],native='/cow-app '+' '.join(map(str,a.jobs))+' > /output/workload.csv\n',compare=[dict(native='workload.csv',compiled='workload.csv')],memory_mib=4096,timeout_seconds=600,table_checks=[dict(arm=arm,file=f'process-{g}.csv',equals=dict(errors=0,jobs=a.jobs[g]))for arm in ['native','compiled']for g in range(2)],compare_tables=[dict(file=f'jobs-{g}.csv',columns=['phase','job','digest','errors'])for g in range(2)],policy_oracle='Native Linux flags0/1 choose eager/deferred; compiled eager overrides deferred hint. Helper-mediated residency policies, not independent compiled allocation algorithms or unchanged-flag resource equivalence.')
 (a.out/'plan.json').write_text(json.dumps(plan,indent=2));print(a.out/'plan.json')
if __name__=='__main__':main()
