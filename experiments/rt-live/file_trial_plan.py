#!/usr/bin/env python3
"""Plan data for mutable file trials on tools/rt.py run; no guest runner."""
import argparse,gzip,json
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['image','controller','manager','task-manager','application','catalog','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--rollback-transport',choices=['frozen','write-only']);p.add_argument('--native-oracle',choices=['matched','mismatch']);p.add_argument('--observer',type=Path);p.add_argument('--jobs',type=int,default=512)
 a=p.parse_args()
 if a.rollback_transport and a.native_oracle!='mismatch':p.error('rollback transport control requires the mismatch oracle')
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 catalog=json.loads(gzip.decompress(a.catalog.read_bytes()));names=[r['function']for r in catalog]
 files={'controller':str(a.controller.resolve()),'manager.o':str(a.manager.resolve()),'task-manager.o':str(a.task_manager.resolve()),'file-trial':str(a.application.resolve())}
 if a.observer:
  sample=out/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(names)]));files.update({'observer.o':str(a.observer.resolve()),'sample.json':str(sample)})
 phases=['00-before','01-trial','02-after','03-native'];sessions=[]
 for group in range(2):
  commands=[]
  def link():commands.append(dict(op='link',functions=names,catalog=str(a.catalog.resolve()),require_all=True))
  def workload(stage):
   fail=int(not a.native_oracle and group==0 and stage==1)
   mismatch=a.native_oracle=='mismatch'and group==0 and stage==1
   commands.append(dict(op='exec',argv=['/file-trial',str(group),phases[stage],str(stage),str(a.jobs),str(fail)],stdout=f'/output/g{group}-{phases[stage]}.csv',**(dict(rollback_on_failure=True,expect_errno=-74 if mismatch else -10 if fail else 0)if stage==1 else{}),**(dict(native_stdout=f'g{group}-{phases[0]if mismatch else phases[stage]}.csv')if a.native_oracle else{}),**(dict(selection_transport=a.rollback_transport,expect_failure_rollback_errno=-1,expect_recovery_pending=True)if mismatch and a.rollback_transport else{})))
  link()
  if group:link()
  workload(0)
  if not group:link()
  workload(1)
  if not group and a.rollback_transport:
   commands.extend([dict(op='status',expect_recovery_pending=True),dict(op='exec',argv=['/bin/false'],rollback_on_failure=True,expect_errno=-130),dict(op='rollback'),dict(op='status'),dict(op='rollback')])
  workload(2);commands.append(dict(op='unlink',functions=names,require_all=True));workload(3)
  commands.extend(dict(op='rollback')for _ in range(3 if a.native_oracle=='matched'else 2+group))
  path=out/f'commands-{group}.jsonl';path.write_text(''.join(json.dumps(c)+'\n'for c in commands))
  session=dict(scope='task',catalog=str(a.catalog.resolve()),commands=str(path))
  if a.observer:session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
  sessions.append(session)
 native=[]
 for stage,phase in enumerate(phases):
  for group in range(2):native.extend([f'/file-trial {group} {phase} {stage} {a.jobs} {int(not a.native_oracle and group==0 and stage==1)} > /output/g{group}-{phase}.csv &',f'p{group}=$!'])
  for group in range(2):native.append(f'wait "$p{group}"; rc=$?; [ "$rc" -eq {7 if not a.native_oracle and group==0 and stage==1 else 0} ] || exit 1')
 plan=dict(image=str(a.image.resolve()),controller='controller',manager='manager.o',task_manager='task-manager.o',launch_prefix=['/file-trial','launch'],files=files,sessions=sessions,memory_mib=4096,timeout_seconds=300,native='\n'.join(native)+'\n',
  compare=[dict(native=f'g{g}-{phase}.csv',compiled=f'g{g}-{phase}.csv')for phase in phases for g in range(2)],
  table_checks=[dict(arm=arm,file=f'file-{g}-{phase}-process.csv',equals=dict(errors=0,jobs=a.jobs,sequence=2*(stage+1)*a.jobs,own_count=(stage+1)*a.jobs))for arm in ['native','compiled']for stage,phase in enumerate(phases)for g in range(2)])
 (out/'plan.json').write_text(json.dumps(plan,indent=2));print(out/'plan.json')
if __name__=='__main__':main()
