#!/usr/bin/env python3
"""Read the real delayed-offer failure and fixed named-runtime SQLite runs."""
import argparse,csv,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect

def read(p):return gzip.decompress(p.read_bytes())
def obj(p):return json.loads(read(p))
def table(p):return list(csv.DictReader(read(p).decode().splitlines()))
def replies(d):return [json.loads(v)for v in read(d/'compiled/session-0/commands.jsonl.gz').splitlines()]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 boots=[];checks=[];lifetimes=[];offers=[];inputs=[];applications=[];pairs=[];late=[];diffs=[];totals=dict(CLI_batches=0,query_results=0,compatibility_checks=0,unmap_checks=0,failed_open_checks=0,worker_trial_rows=0)
 for run in ['fixture-attempt','before-observed','observed','bare']:
  d=a.raw/run;accepted=run in ['observed','bare']
  for arm in ['native','compiled']:
   command=obj(d/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   boots.append(dict(run=run,arm=arm,accepted=accepted,launch_rc=int(read(d/arm/'launch.rc.gz')),image_sha256=command['image_sha256']))
   late.extend(dict(run=run,arm=arm,**r)for r in table(d/arm/'late-offer.csv.gz'))
  assert obj(a.raw/(run+'-run-result.json.gz'))['rc']==(0 if accepted else 1)
  sequence=replies(d)
  assert sequence[4]['errno']==-110 and sequence[4]['delivered']and not sequence[4]['acknowledged']
  if not accepted:
   failed={r['check']:r for r in table(d/'compiled/late-offer.csv.gz')}
   assert failed['late-receipt-loses-ack-only']['rc']=='-9'and sequence[13]['errno']==-10
   native=table(d/'native/late-offer.csv.gz')
   assert sum(int(r['errors'])for r in native)==(1 if run=='fixture-attempt'else 0)
   continue
  check_plan(obj(d/'plan.json.gz'),d)
  assert len(sequence)==16 and [r['op']for r in sequence]==['link','link','spawn','link','offer_view','unlink','commit','retire','link','unlink','commit','retire','status','join','retire','status']
  assert sequence[4]['retained_offer_leases']==1
  assert sequence[13]['children_drained']and sequence[13]['released_offer_leases']==1 and sequence[13]['retained_offer_leases']==0
  assert all(r['errno']==(-110 if i==4 else 0)for i,r in enumerate(sequence))
  assert [set(v['candidate']for v in sequence[i]['retired'])for i in [7,11]]==[set(range(6)),{6,7}]
  assert sequence[14]['detached_observers']==(8 if run=='observed'else 0)
  for phase,index in [('after-producer-retirement',12),('after-task-drain',15)]:
   state=sequence[index];assert not state['bindings']and state['history_depth']==0 and len(state['programs'])==8
   assert len({r['program_id']for r in state['programs']})==8
   if index==15:assert all(r['lookup_errno']==-2 and not r['resident']for r in state['programs'])
   # Without probes the source pin alone retains the late view before receipt.
   if run=='bare'and index==12:assert all(r['lookup_errno']==0 for r in state['programs']if r['version']==3)
   lifetimes.extend(dict(run=run,phase=phase,polls=state['lifetime_polls'],**r)for r in state['programs'])
  offers.append(dict(run=run,pid=sequence[4]['pid'],delivered=True,acknowledged=False,offer_errno=-110,retained_until_drain=1,released_after_drain=sequence[13]['released_offer_leases']))
  inputs.extend(dict(run=run,**r)for r in obj(a.raw/(run+'-inputs.json.gz')))
  for arm in ['native','compiled']:
   assert all(r['errors']=='0'for r in table(d/arm/'late-offer.csv.gz'))
   local=table(d/arm/'pairs.csv.gz');assert len(local)==5 and all(int(r['overlap_ns'])>0 and r['errors']=='0'for r in local)
   pairs.extend(dict(run=run,arm=arm,**r)for r in local)
   identities=set();groups=[]
   for group in range(2):
    app=table(d/arm/f'applications-{group}.csv.gz');assert len(app)==5 and len({r['pid']for r in app})==1
    assert all(r['pid']==r['pgrp']and r['errors']=='0'for r in app)
    assert all(r['queries']==r['units']==('100'if group else'8')for r in app)
    groups.append(app);applications.extend(dict(run=run,arm=arm,**r)for r in app)
    totals['CLI_batches']+=len(app);totals['query_results']+=sum(int(r['queries'])for r in app)
    objrows=table(d/arm/f'object-{group}.csv.gz');assert len(objrows)==1 and objrows[0]['bytes']=='67268608'and objrows[0]['access']=='0'
    identities.add((objrows[0]['device'],objrows[0]['inode']))
    for category,key in [('checks','compatibility_checks'),('unmap','unmap_checks'),('open','failed_open_checks')]:
     records=table(d/arm/f'{category}-{group}.csv.gz');assert all(r['errors']=='0'for r in records)
     totals[key]+=len(records);checks.extend(dict(run=run,arm=arm,category=category,**r)for r in records)
    trials=table(d/arm/f'offers-{group}.csv.gz');assert len(trials)==2 and {r['pid']for r in trials}=={app[0]['pid']}
    assert {r['policy']for r in trials}=={'1','2'}and all(r['errors']=='0'for r in trials)
    assert {r['index']for r in trials}=={'3','4'}
    totals['worker_trial_rows']+=len(trials);checks.extend(dict(run=run,arm=arm,category='worker-trial-retained-alias',**r)for r in trials)
   assert len(identities)==1 and groups[0][0]['pid']!=groups[1][0]['pid']
   for left,right,pair in zip(*groups,local):assert min(int(left['end_ns']),int(right['end_ns']))-max(int(left['begin_ns']),int(right['begin_ns']))==int(pair['overlap_ns'])
   assert read(d/arm/'database-before.sha256.gz')==read(d/arm/'database-after.sha256.gz')
   assert read(d/arm/'clock-before.gz').strip()==read(d/arm/'clock-after.gz').strip()==b'tsc'
  diffs.extend(dict(run=run,**r)for r in obj(d/'differential.json.gz'))
 assert len({r['image_sha256']for r in boots})==1
 common=set.intersection(*({r['name']for r in inputs if r['run']==run}for run in ['observed','bare']))
 assert all(len({r['sha256']for r in inputs if r['name']==name})==1 for name in common)
 # The corrected application is identical across the failing and fixed runs.
 before=obj(a.raw/'before-observed-inputs.json.gz')
 for row in before:
  if row['name']in common and row['name']!='live-inputs/controller':assert {r['sha256']for r in inputs if r['name']==row['name']}=={row['sha256']}
 _,metrics=collect(a.raw/'observed',a.out/'live')
 workers={r['pid']:r['group']for r in applications if r['run']=='observed'and r['arm']=='compiled'}
 parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')};calls=[]
 for r in rows(a.out/'live/task-counts.csv'):
  group=workers.get(parents.get(r['tgid'],''));kind='CLI including loader'if group is not None else'worker'if r['tgid']in workers else'root'
  calls.append(dict(kind=kind,group=group if group is not None else workers.get(r['tgid'],''),**r))
 cli=[r for r in calls if r['kind'].startswith('CLI')]
 assert {(r['group'],r['version'],r['function'])for r in cli}=={(g,v,f)for g in ['0','1']for v in ['2','3']for f in ['__x64_sys_mmap','__x64_sys_munmap']}
 assert all(int(r['calls'])>0 for r in cli)
 root=replies(a.raw/'observed')[2]['pid'];root_late=[r for r in calls if r['tgid']==str(root)and r['version']=='3'];assert {r['function']for r in root_late}=={'__x64_sys_mmap','__x64_sys_munmap'}
 # Record the pre-existing headline explicitly as frozen, not a new image census.
 headline=rows(ROOT/'experiments/rt-live/live-delegation-20261019-01-data/headline.csv');write(a.out/'headline.csv',headline)
 tests=read(a.raw/'host-controls.log.gz').decode();assert 'Ran 95 tests'in tests and 'OK (skipped=1)'in tests
 write(a.out/'host-controls.csv',[dict(cases=95,passed=94,skipped=1,host_BPF_execution=False)])
 write(a.out/'summary.csv',[dict(KVM_boots=len(boots),accepted_boots=4,diagnostic_boots=4,**totals,compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),root_late_calls=sum(int(r['calls'])for r in root_late),late_source_leases_released=2,final_program_IDs_absent=16,source_policies=2,export_names=2,new_names=0,per_call_cost='unmeasured',new_benefit_measurement=False,full_PoCs_5_6='unaccepted')])
 for name,data in [('boots',boots),('late-receive',late),('lifetime',lifetimes),('offer-leases',offers),('applications',applications),('pairs',pairs),('checks',checks),('differentials',diffs),('entry-attribution',calls),('inputs',inputs)]:write(a.out/(name+'.csv'),data)
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(rows(a.out/'summary.csv')[0]))
if __name__=='__main__':main()
