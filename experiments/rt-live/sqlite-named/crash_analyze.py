#!/usr/bin/env python3
"""Extract the bounded hot-journal recovery extension of the shared workload."""
import argparse,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import rows,write
from mutable_analyze import read,table

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--effect-trials',action='store_true',help='extract the additional public trial-owned resource journal controls')
 p.add_argument('--inverse-failures',action='store_true',help='extract partial inverse failures and retries under the guest VMA resource limit')
 p.add_argument('--memory-unmap',action='store_true',help='extract state checks while a whole memory component trial is selected')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.raw/'final'
 check_plan(read(run/'plan.json.gz'),run);_,metrics=collect(run,a.out/'live')
 checks=[];objects=[];locks=[];waits=[];crashes=[];arms=[];effects=[];inverse=[];unmap=[]
 for arm in ['native','compiled']:
  identities=[]
  for group in range(2):
   values=table(run,arm,f'mutable-{group}.csv');assert len(values)==[54,51][group]+(5 if a.effect_trials else 0)+(1 if a.inverse_failures else 0)+(5 if a.memory_unmap else 0)
   assert all(r['errors']=='0'and r['group']==str(group)and r['pid']==r['pgrp']for r in values)
   assert len({r['pid']for r in values})==1
   assert {r['version']for r in values}=={str(group+1)if arm=='compiled'else'0'}
   assert len({r['child_pid']for r in values})==[2,1][group]
   for label,count in [('trial-while-writers-live',5),('rollback-while-writers-live',5),('aborted-writes-absent',4),('crash-recovered-shared-state',1),('crash-recovered-aliases',1),('selected-child-after-owner-close',1),('child-drain',1)]:
    assert sum(r['check']==label for r in values)==count
   if group==0:
    labels=[r['check']for r in values]
    assert labels.index('kill-held-writer')<labels.index('replacement-child-start')<labels.index('replacement-child-recovered-state')
    assert next(r['child_pid']for r in values if r['check']=='kill-held-writer')!=next(r['child_pid']for r in values if r['check']=='replacement-child-start')
   checks.extend(dict(arm=arm,**r)for r in values)
   if a.memory_unmap:
    assert sum(r['check']=='trial-unmap-state'for r in values)==5
    local=table(run,arm,f'unmap-{group}.csv')
    assert [r['check']for r in local]==['zero-length-unmap','unaligned-unmap','middle-unmap-retains-neighbors']*5
    assert all(r['group']==str(group)and r['version']==(str(2-group)if arm=='compiled'else'0')and r['errors']=='0'for r in local)
    unmap.extend(dict(arm=arm,**r)for r in local)
   if a.effect_trials:
    assert sum(r['check']=='resource-journal-trial'for r in values)==5
    resources=table(run,arm,f'effects-{group}.csv')
    assert all(r['group']==str(group)and r['errors']=='0'and r['rc']==r['expected']for r in resources)
    for label,count in [('begin',5),('owned-duplicate',5),('first-alias',5),('second-alias',5),('capacity-refuses-before-effect',5),('abort',5),('private-effects-reversed',5),('prior-view-restored',5),('fresh-recovery',1),('completed-inverse-not-repeated',1),('commit-transfers-resource-ownership',1)]:
     assert sum(r['check']==label for r in resources)==count
    for label,rc in [('abort','-1'),('pending-commit-refused','-130'),('missing-recovery-keeps-leases','-2'),('fixed-replacement-refused','-22'),('capacity-refuses-before-effect','-28')]:
     selected=[r for r in resources if r['check']==label]
     if label=='abort':selected=[r for r in selected if r['round']=='1']
     assert all(r['rc']==(rc if arm=='compiled'else'0')for r in selected)
    assert all(r['exercised']=='1'for r in resources if arm=='compiled')
    effects.extend(dict(arm=arm,**r)for r in resources)
   if a.inverse_failures:
    assert sum(r['check']=='resource-inverse-refusal'for r in values)==1
    local=table(run,arm,f'inverse-{group}.csv')
    labels=['left-native-alias','right-native-alias','middle-gap','begin','owned-duplicate','middle-journaled-alias','merged-vma-observed','last-journaled-alias','real-unmap-refusal','partial-inverse-keeps-live-graph','pending-commit-refused','pending-resource-refused','transport-recovery-too-early','completed-inverse-address-reused','retry-inverse-and-view-restore','retry-preserves-external-aliases-and-reused-address','external-owner-drains']
    assert [r['check']for r in local]==labels
    assert all(r['group']==str(group)and r['errors']=='0'and r['rc']==r['expected']for r in local)
    by_name={r['check']:r for r in local}
    assert by_name['real-unmap-refusal']['rc']=='-12'
    if arm=='compiled':
     assert all(r['exercised']=='1'for r in local)
     for label,rc in [('pending-commit-refused','-130'),('pending-resource-refused','-130'),('transport-recovery-too-early','-16')]:assert by_name[label]['rc']==rc
     for label in ['real-unmap-refusal','partial-inverse-keeps-live-graph','transport-recovery-too-early']:
      assert all(by_name[label][key]==value for key,value in [('remaining','2'),('active','1'),('published','1')])
     assert all(by_name['retry-inverse-and-view-restore'][key]=='0'for key in ['remaining','active','published'])
    inverse.extend(dict(arm=arm,**r)for r in local)
   local=table(run,arm,f'waits-{group}.csv');assert len(local)==[2,3][group]
   assert all(r['syscall']in ['35','230']and r['child_pid']==values[0]['child_pid']for r in local)
   waits.extend(dict(arm=arm,**r)for r in local)
   identity=table(run,arm,f'object-{group}.csv');assert len(identity)==1 and identity[0]['aliases']=='2'and identity[0]['errors']=='0'
   identities.extend(identity);objects.extend(dict(arm=arm,**r)for r in identity)
  assert len({(r['device'],r['inode'])for r in identities})==1 and all(r['bytes']=='8409088'for r in identities)
  local=table(run,arm,'locks.csv');assert len(local)==4
  assert all(r['errors']=='0'and r['lock_owner']==r['expected_owner']and int(r['holder'])==i%2 for i,r in enumerate(local))
  locks.extend(dict(arm=arm,**r)for r in local)
  local=table(run,arm,'crash.csv');assert [r['check']for r in local]==['journal-exists-and-has-pages','synced-journal-header','uncommitted-database-page-differs','hot-journal-removed']
  assert all(r['errors']=='0'for r in local);crashes.extend(dict(arm=arm,**r)for r in local)
  command=read(run/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
  arms.append(dict(arm=arm,image_sha256=command['image_sha256'],worker_checks=105+(10 if a.effect_trials else 0)+(2 if a.inverse_failures else 0)+(10 if a.memory_unmap else 0),crash_checks=4,commits=9,SQL_aborts=8,killed_writers=1,final_counter_sum=18))
 assert len({r['image_sha256']for r in arms})==1
 parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')}
 children={r['child_pid']:(r['group'],r['pid'])for r in checks if r['arm']=='compiled'}
 attribution=[]
 for r in rows(a.out/'live/task-counts.csv'):
  group='';kind='owner or workload-root setup'
  if r['tgid']in children:
   group,owner=children[r['tgid']];assert parents[r['tgid']]==owner and int(r['version'])==int(group)+1
   kind='packaged CLI including loader'
  attribution.append(dict(group=group,kind=kind,**r))
 names={r['function']for r in rows(a.out/'live/functions.csv')}
 cli=[r for r in attribution if r['kind'].startswith('packaged')]
 assert len(cli)==3*len(names) and all(int(r['calls'])>0 for r in cli)
 assert {(r['tgid'],r['function'])for r in cli}=={(pid,name)for pid in children for name in names}
 assert sum(int(r['calls'])for r in attribution)==metrics['positive_compiled_calls']
 attempts=[]
 for phase in (['final']if a.effect_trials or a.inverse_failures else['failed-journal-observation','detail','final']):
  for arm in ['native','compiled']:
   command=read(a.raw/phase/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   attempts.append(dict(phase=phase,arm=arm,launch_rc=gzip.decompress((a.raw/phase/arm/'launch.rc.gz').read_bytes()).decode().strip(),accepted=phase=='final',observation_errors=sum(int(r['errors'])for r in table(a.raw/phase,arm,'crash.csv'))))
 for name,values in [('checks',checks),('objects',objects),('locks',locks),('waits',waits),('crashes',crashes),('arms',arms),('entry-attribution',attribution),('attempts',attempts),('inputs',read(a.raw/'inputs.json.gz')),('differentials',read(run/'differential.json.gz'))]:write(a.out/(name+'.csv'),values)
 if a.effect_trials:write(a.out/'effects.csv',effects)
 obligations=[
  ('representation','same current-image admitted objects and native layouts; both groups retain one inode','no layout migration'),
  ('synchronization and lock order','8 lock-owner checks and10 pending sleep snapshots; pending writer progresses after SIGKILL','native Linux/SQLite locks; bounded schedule'),
  ('ownership and lifetimes','killed CLI reaped with SIGKILL status; replacement inherits group0 version; aliases/fds and survivors drain','no physical code reclamation'),
  ('callbacks','unchanged synchronous mmap wrapper and checked native helper','queued compiled callbacks untested'),
  ('in-flight work','10 compiled owner trials/rollbacks while held/pending writers live, including spilled journal case','no held compiled kernel frame'),
  ('migration','unchanged layouts','unexercised'),
  ('rollback','actual uncommitted database bytes, valid journal header, SIGKILL, restored full zero blob and counters4/5/9; journal removed','SQLite performs native hot-journal undo; code rollback is not a generic effect inverse')]
 write(a.out/'compatibility.csv',[dict(obligation=k,checked=e,limit=l)for k,e,l in obligations])
 summary=dict(KVM_boots=6,accepted_boots=2,failed_observation_boots=4,worker_checks=len(checks),crash_checks=len(crashes),lock_checks=len(locks),killed_writers=2,compiled_owner_rollbacks=10,compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),CLI_processes=3,existing_entry_names=len(names),versions=2,new_entry_names=0,per_call_cost='unmeasured',independent_compiled_mutable_algorithms='unaccepted',joint_runtime_effect_undo='unaccepted')
 if a.effect_trials:
  compiled=[r for r in effects if r['arm']=='compiled']
  inverses=sum(r['check']=='private-effects-reversed'for r in compiled);assert inverses==10
  coverage=[dict(arm=arm,exercised=exercised,rows=sum(r['arm']==arm and r['exercised']==str(exercised)for r in effects))for arm in ['native','compiled']for exercised in [0,1]]
  write(a.out/'resource-check-coverage.csv',coverage)
  summary.update(KVM_boots=2,failed_observation_boots=0,compiled_owner_rollbacks=20,resource_rows=len(effects),resource_checks_exercised=sum(r['exercised']=='1'for r in effects),compiled_resource_rollbacks=inverses,compiled_maps_reversed=2*inverses,compiled_fds_reversed=inverses,compiled_commit_transfers=sum(r['check']=='commit-transfers-resource-ownership'for r in compiled),compiled_restoration_refusals=sum(r['check']=='abort'and r['rc']=='-1'for r in compiled))
  resources=[('representation','caller-supplied typed journal and unchanged view record; same inode/aliases','native bootstrap journal, not an admitted runtime body'),('synchronization and lock order','single-owner cold boundary while SQL children hold/wait on native locks','does not quiesce arbitrary compiled frames'),('ownership and lifetimes','trial duplicates and two mappings unwind in reverse; native pre-existing aliases survive; commit transfers resources','does not undo shared object writes'),('callbacks','typed fd/map inverses only','no arbitrary callback undo'),('in-flight work','children retain distinct code views while owners clean their private resource graphs','children are not retargeted'),('migration','no existing record layout change','no migration'),('rollback','20 mappings and10 fds reversed;2 failed restorations retain graph leases;reused-fd guards survive recovery','generic shared-state/effect inversion and code reclamation unaccepted')]
  write(a.out/'resource-compatibility.csv',[dict(obligation=k,checked=e,limit=l)for k,e,l in resources])
 if a.inverse_failures:
  write(a.out/'inverse.csv',inverse)
  write(a.out/'inverse-check-coverage.csv',[dict(arm=arm,exercised=exercised,rows=sum(r['arm']==arm and r['exercised']==str(exercised)for r in inverse))for arm in ['native','compiled']for exercised in [0,1]])
  summary.update(KVM_boots=2,failed_observation_boots=0,compiled_owner_rollbacks=10+(10 if a.effect_trials else 0)+2,compiled_resource_rollbacks=2+(10 if a.effect_trials else 0),inverse_rows=len(inverse),real_inverse_refusals=sum(r['check']=='real-unmap-refusal'for r in inverse),compiled_partial_inverse_refusals=2,compiled_retries=2,compiled_maps_reversed=4+(20 if a.effect_trials else 0),compiled_fds_reversed=2+(10 if a.effect_trials else 0))
  obligations=[('representation','unchanged native layouts and existing resource/view records; one live inode','native bootstrap journal, no new admitted runtime body'),('synchronization and lock order','serial owner boundary; brief guest VMA-limit pressure while SQL writers are held/waiting','no arbitrary kernel-frame quiescence or shared-writer algorithm proof'),('ownership and lifetimes','failed middle unmaps keep remaining mapping/fd and both code leases; retry preserves neighboring aliases and reused addresses','producer journals retain graphs; no physical reclamation'),('callbacks','typed mapping/fd inverses only','queued compiled callbacks untested'),('in-flight work','children retain selected versions throughout owner trials and code restoration','no deliberately held compiled mmap kernel frame'),('migration','no data-layout change','migration unexercised'),('rollback',str(summary['compiled_maps_reversed'])+' mappings/'+str(summary['compiled_fds_reversed'])+' fds reversed;2 partial inverse refusals/retries;SQL undo remains native','generic shared-object effect inversion unaccepted')]
  write(a.out/'compatibility.csv',[dict(obligation=k,checked=e,limit=l)for k,e,l in obligations])
  if a.effect_trials:write(a.out/'resource-compatibility.csv',[dict(obligation=k,checked=e,limit=l)for k,e,l in obligations])
 if a.memory_unmap:
  write(a.out/'unmap-state.csv',unmap);summary['unmap_state_checks']=len(unmap)
 if len(names)>1:
  write(a.out/'function-calls.csv',[dict(function=name,calls=sum(int(r['calls'])for r in attribution if r['function']==name),CLI_calls=sum(int(r['calls'])for r in cli if r['function']==name),CLI_processes=len({r['tgid']for r in cli if r['function']==name}))for name in sorted(names)])
 write(a.out/'summary.csv',[summary]);print(json.dumps(summary))

if __name__=='__main__':main()
