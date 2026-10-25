#!/usr/bin/env python3
"""Read shared-runner evidence for packaged SQLite writers and view rollback."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(root,arm,name):return list(csv.DictReader(gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 run=a.raw/'final';plan=read(run/'plan.json.gz');check_plan(plan,run)
 _,metrics=collect(run,a.out/'live');checks=[];objects=[];locks=[];arms=[];waits=[]
 for arm in ['native','compiled']:
  controls=[];identities=[]
  for group in range(2):
   values=table(run,arm,f'mutable-{group}.csv');assert len(values)==43
   assert all(r['errors']=='0'and r['group']==str(group)and r['pid']==r['pgrp']for r in values)
   assert len({(r['pid'],r['child_pid'])for r in values})==1
   assert {r['version']for r in values}=={str(group+1)if arm=='compiled'else'0'}
   for label,n in [('writer-pending',2),('writer-held',2),('trial-while-writers-live',4),('rollback-while-writers-live',4),('aborted-writes-absent',4),('committed-shared-state',4),('selected-child-after-owner-close',1)]:
    assert sum(r['check']==label for r in values)==n
   controls.extend(dict(arm=arm,**r)for r in values)
   wait=table(run,arm,f'waits-{group}.csv');assert len(wait)==2 and all(r['syscall']in ['35','230']and r['child_pid']==values[0]['child_pid']for r in wait)
   waits.extend(dict(arm=arm,**r)for r in wait)
   identity=table(run,arm,f'object-{group}.csv');assert len(identity)==1 and identity[0]['aliases']=='2'and identity[0]['errors']=='0'
   identities.extend(identity);objects.extend(dict(arm=arm,**r)for r in identity)
  assert len({(r['device'],r['inode'])for r in identities})==1
  assert identities[0]['bytes']==identities[1]['bytes']=='8409088'
  local=table(run,arm,'locks.csv');assert len(local)==4 and all(r['errors']=='0'and r['lock_owner']==r['expected_owner']for r in local)
  for index,r in enumerate(local):assert int(r['holder'])==index%2 and int(r['waiter'])==1-index%2
  checks.extend(controls);locks.extend(dict(arm=arm,**r)for r in local)
  command=read(run/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
  arms.append(dict(arm=arm,image_sha256=command['image_sha256'],checks=len(controls),held_lock_conflicts=len(local),commits=8,aborted_transactions=8,final_counter_sum=16))
 parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')}
 attribution=[];children={r['child_pid']:(r['group'],r['pid'])for r in checks if r['arm']=='compiled'}
 for r in rows(a.out/'live/task-counts.csv'):
  if r['tgid']in children:
   group,owner=children[r['tgid']];assert parents[r['tgid']]==owner and int(r['version'])==int(group)+1
   attribution.append(dict(group=group,kind='packaged CLI including loader',**r))
  else:attribution.append(dict(group='',kind='owner or root setup',**r))
 cli=[r for r in attribution if r['kind'].startswith('packaged')]
 assert len(cli)==2 and {r['version']for r in cli}=={'1','2'}and all(int(r['calls'])>0 for r in cli)
 assert sum(int(r['calls'])for r in attribution)==metrics['positive_compiled_calls']
 write(a.out/'checks.csv',checks);write(a.out/'objects.csv',objects);write(a.out/'locks.csv',locks)
 write(a.out/'waits.csv',waits);write(a.out/'arms.csv',arms);write(a.out/'entry-attribution.csv',attribution)
 write(a.out/'differentials.csv',read(run/'differential.json.gz'))
 source=[]
 for version in ['original','eager']:
  values=read(a.raw/(version+'-fresh/verified.json.gz'));assert len(values)==1
  assert values[0]['verdict']['load_verification']=='admitted'
  serials=list((a.raw/(version+'-fresh/verify')).rglob('*.serial.gz'));assert len(serials)==1
  assert b'-enable-kvm'in gzip.decompress(serials[0].read_bytes())
  source.append(dict(version=version,function=values[0]['function'],compiled=values[0]['ready'],
   current_image_admission=values[0]['verdict']['load_verification']))
 write(a.out/'source-admissions.csv',source)
 attempts=[]
 for phase,purpose in [('run','failed prerequisite: FILE_LOCKING absent'),('native-control','failed wchan observation; partial native transactions only'),('native-control-syscall','successful native-only workload control; no compiled selection'),('final','accepted bounded per-process workload')]:
  for arm in ['native','compiled']:
   command=read(a.raw/phase/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   rc=gzip.decompress((a.raw/phase/arm/'launch.rc.gz').read_bytes()).decode().strip()
   attempts.append(dict(phase=phase,arm=arm,purpose=purpose,launch_rc=rc,image_sha256=command['image_sha256']))
 write(a.out/'attempts.csv',attempts)
 write(a.out/'inputs.csv',read(a.raw/'final-inputs.json.gz'))
 config=read(a.raw/'configuration.json.gz')
 assert config['removed']==['# CONFIG_FILE_LOCKING is not set']and config['added']==['CONFIG_FILE_LOCKING=y']
 write(a.out/'configuration.csv',[{**config,'removed':';'.join(config['removed']),'added':';'.join(config['added'])}])
 summary=dict(successful_KVM_boots=2,source_admission_KVM_boots=2,total_KVM_boots=10,failed_prerequisite_KVM_boots=2,failed_wait_observation_KVM_boots=2,native_only_control_boots=2,checks=len(checks),lock_conflicts=len(locks),
  compiled_owner_rollbacks=8,commits_across_successful_boots=16,aborts_across_successful_boots=16,
  compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),
  existing_entry_names=1,versions=2,new_entry_names=0,per_call_cost='unmeasured',
  independent_compiled_mutable_algorithms='unaccepted',joint_runtime_effect_undo='unaccepted')
 write(a.out/'summary.csv',[summary])
 obligations=[
  ('representation','fresh current-image admissions and live prototype checks; same inode in both groups','same native layouts; no independent compiled allocator'),
  ('synchronization and lock order','8 reserved-byte lock-owner checks; pending sleep syscalls; no deadlock in the bounded schedule','Linux and SQLite retain their original locking algorithms'),
  ('ownership and lifetimes','2 aliases per owner agree with pread; inode identity retained; children progress after owner close','producer journals retain graphs; no physical reclamation'),
  ('callbacks','synchronous syscall wrapper and checked native helper','queued compiled callbacks not exercised'),
  ('in-flight work','live held writer and retrying CLI during 8 owner trials/rollbacks; both child versions witnessed','no artificially suspended compiled mmap kernel frame'),
  ('migration','unchanged layouts','migration not exercised'),
  ('rollback','8 owner rollbacks in compiled boot; 8 SQL aborts per final boot; committed counters persist','SQL performs its own transaction undo; no generic joint runtime effect inverse')]
 write(a.out/'compatibility.csv',[dict(obligation=k,checked=e,limit=l)for k,e,l in obligations])
 print(json.dumps(summary))

if __name__=='__main__':main()
