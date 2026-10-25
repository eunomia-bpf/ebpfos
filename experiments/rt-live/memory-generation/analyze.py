#!/usr/bin/env python3
"""Extract accepted-generation history, exact retirement and independent leases."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.pipeline import check_plan
from runtime.link.named_cohort import rows,write

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['raw','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),'--raw',str(a.raw/'observed-final'),'--out',str(a.out/'observed'),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 boots=[];lifetimes=[];barriers=[];commits=[];refusals=[];retired=[];checks=[];deltas=[];constants=[]
 for phase in ['diagnostic-dynamic','bare','observed-final']:
  run=a.raw/phase/'final';accepted=phase!='diagnostic-dynamic'
  for arm in ['native','compiled']:
   cmd=read(run/(arm+'-command.json.gz'));assert '-enable-kvm'in cmd['argv']
   rc=int(gzip.decompress((run/arm/'launch.rc.gz').read_bytes()))
   boots.append(dict(phase=phase,arm=arm,accepted=accepted,launch_rc=rc,image_sha256=cmd['image_sha256']))
  if not accepted:
   assert read(a.raw/phase/'run-result.json.gz')['rc']!=0
   continue
  assert read(a.raw/phase/'run-result.json.gz')['rc']==0;plan=read(run/'plan.json.gz');check_plan(plan,run)
  observed=phase=='observed-final';assert bool(plan['sessions'][0]['environment'])==observed
  sequence=[json.loads(v)for v in gzip.decompress((run/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((run/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  def binding(row):return {v['function']:v['candidate']for v in row['bindings']}
  selected={'__x64_sys_mmap':4,'__x64_sys_munmap':5}
  for i,(request,reply)in enumerate(zip(requests,sequence)):
   if reply['op']=='commit':
    commits.append(dict(phase=phase,command=i,errno=reply['errno'],history_depth=reply['history_depth'],pending=reply['recovery_pending'],bindings=json.dumps(binding(reply))))
    if reply['errno']==-130:
     assert reply['recovery_pending']and reply['history_depth']==1
     assert set(binding(reply).values())=={6,7}
    else:assert reply['errno']==0 and reply['history_depth']==0
   if reply['op']=='retire':
    retired.extend(dict(phase=phase,command=i,**v)for v in reply['retired'])
    if reply['errno']:
     assert not reply['retired']and not reply['detached_observers']
     refusals.append(dict(phase=phase,command=i,errno=reply['errno'],request=json.dumps(request),functions=json.dumps(reply['functions'])))
  commit=[r for r in sequence if r['op']=='commit'];assert len(commit)==4
  assert [r['errno']for r in commit]==[0,0,-130,0]
  assert binding(commit[0])==binding(commit[1])==selected and binding(commit[-1])=={}
  pending=next(i for i,r in enumerate(sequence)if r['op']=='commit'and r['errno']==-130)
  assert sequence[pending-1]['op']=='rollback'and sequence[pending-1]['errno']==-1
  assert sequence[pending+1]['recovered_pending']and sequence[pending+1]['history_depth']==1
  assert binding(sequence[pending+2])==selected and sequence[pending+2]['history_depth']==0
  states=[(i,r)for i,r in enumerate(sequence)if'programs'in r];assert len(states)==5
  before,unchanged,live,drained,final=[r for _,r in states]
  assert before['programs']==unchanged['programs'] # all selector refusals preserve every root
  assert all(len(r['programs'])==8 for _,r in states)
  assert all(v['resident']and not v['lookup_errno']for v in before['programs'])
  assert binding(live)==binding(drained)==selected
  assert all(v['resident']==(v['candidate']in [4,5])for v in live['programs'])
  assert all(v['lookup_errno']==0 for v in live['programs']if v['candidate']<6)
  # Unused trial roots may remain through probes, or already exhaust their
  # references. Their immediate destruction is not an acceptance prerequisite.
  assert all(not v['lookup_errno']or(v['candidate']in [6,7]and v['lookup_errno']==-2)for v in live['programs'])
  assert all(v['resident']==(v['candidate']in [4,5])and v['lookup_errno']==(0 if v['resident']else-2)for v in drained['programs'])
  assert all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
  assert sequence[-1]['bindings']==[]and sequence[-1]['history_depth']==0
  for (i,r),point in zip(states,['before_refusals','after_refusals','live_workers','workers_drained_current_accepted','all_released']):
   lifetimes.extend(dict(phase=phase,command=i,point=point,polls=r['lifetime_polls'],**v)for v in r['programs'])
  released=[v['candidate']for r in sequence if r['op']=='retire'for v in r['retired']];assert sorted(released)==list(range(8))and len(released)==8
  stale=[r for q,r in zip(requests,sequence)if q['op']=='link'and'candidates'in q];assert len(stale)==1 and stale[0]['errno']==-125 and binding(stale[0])==selected
  rollback=[r for r in sequence if r['op']=='rollback'and r['errno']==-2];assert len(rollback)==2 and all(binding(r)==selected for r in rollback)
  offer=next(r for r in sequence if r['op']=='offer_view');assert offer['view_index']==3
  assert {r['function']:r['candidate']for r in offer['offered_view']['bindings']}==selected
  assert all(r['version']==3 for r in offer['offered_view']['bindings'])
  for arm in ['native','compiled']:
   values=table(run/arm/'controller-unlink.csv.gz');assert len(values)==11 and all(r['errors']=='0'for r in values)
   assert all(r['exercised']==('1'if arm=='compiled'else'0')for r in values)
   barriers.extend(dict(phase=phase,arm=arm,**v)for v in values)
   for file in ['mutable-0','mutable-1','unmap-0','unmap-1','locks','crash','inverse-0','inverse-1','effects-0','effects-1']:
    values=table(run/arm/(file+'.csv.gz'));assert all(r['errors']=='0'for r in values)
    checks.append(dict(phase=phase,arm=arm,file=file,checks=len(values),errors=0))
  if observed:
   counts=[r['counts']for r in sequence if'counts'in r];assert len(counts)==2
   for prior,later in zip(counts[0],counts[1]):
    assert(prior['function'],prior['version'])==(later['function'],later['version'])
    delta=later['calls']-prior['calls'];assert delta>=0
    deltas.append(dict(function=later['function'],version=later['version'],after_retirement_calls=delta))
   assert sum(r['after_retirement_calls']for r in deltas if r['version']in [1,2])>0
   assert all(r['after_retirement_calls']>0 for r in deltas if r['version']==3)
  else:assert not any('counts'in r for r in sequence)and not(run/'compiled/session-0/sample-attachments.csv.gz').exists()
  constants.extend(dict(phase=phase,**v)for v in read(a.raw/phase/'inputs.json.gz'))
 observed=rows(a.out/'observed/summary.csv')[0]
 calls=rows(a.out/'observed/entry-attribution.csv');root=next(json.loads(r['reply'])['pid']for r in rows(a.out/'observed/live/named-commands.csv')if json.loads(r['request'])['op']=='spawn')
 fresh=[r for r in calls if r['version']=='3'];assert {r['function']for r in fresh}=={'__x64_sys_mmap','__x64_sys_munmap'}and all(int(r['tgid'])==root and int(r['calls'])>0 for r in fresh)
 assert all(int(r['calls'])==0 for r in calls if r['version']=='4') # no workload credit for trial-only generation
 for name,values in [('boots',boots),('lifetimes',lifetimes),('barriers',barriers),('commits',commits),('refusals',refusals),('retired',retired),('checks',checks),('post-retirement-calls',deltas),('inputs',constants)]:write(a.out/(name+'.csv'),values)
 controls=gzip.decompress((a.raw/'host-controls.log.gz').read_bytes()).decode();assert 'Ran 86 tests'in controls and 'OK (skipped=1)'in controls
 write(a.out/'host-controls.csv',[dict(cases=86,passed=85,skipped=1)])
 write(a.out/'summary.csv',[dict(KVM_boots=6,accepted_boots=4,diagnostic_boots=2,old_worker_roots=4,accepted_current_roots=2,total_released_root_IDs_per_compiled_guest=8,compiled_workload_calls=observed['compiled_calls'],CLI_calls=observed['CLI_calls'],fresh_root_workload_calls=sum(int(r['calls'])for r in fresh),post_retirement_old_version_calls=sum(r['after_retirement_calls']for r in deltas if r['version']in [1,2]),exports=2,new_names=0,per_call_cost='unmeasured',full_PoCs_5_6='unaccepted')])
 write(a.out/'headline.csv',[read(a.raw/'headline-before.json.gz')])
 write(a.out/'compatibility.csv',[
  dict(obligation='representation',checked='same current-image admitted original/eager source graphs;unchanged shared inode/native layouts',limit='not independent compiled mutable VM algorithms'),
  dict(obligation='synchronization and lock order',checked='held writer/waiter boundary persists across controller acceptance and exact retirement;separate-native checks pass',limit='native VM and SQLite locks;bounded interleaving'),
  dict(obligation='ownership and lifetimes',checked='current/history candidate refusals atomic;four roots survive through groups;old IDs exhaust while accepted current remains selected;all eight later exhaust',limit='program-ID exhaustion,not direct physical-page measurement'),
  dict(obligation='callbacks',checked='observer detach separate from task-only leases',limit='queued callback replacement untested'),
  dict(obligation='in-flight work',checked='groups continue unchanged versions;workload root separately executes accepted version after explicit handoff',limit='no remote retargeting or deliberately suspended compiled kernel frame'),
  dict(obligation='migration',checked='no layout change',limit='migration unexercised'),
  dict(obligation='rollback',checked='later rollback restores accepted generation;commit refuses during uncertain restoration;partial resource inverse/recovery regressions pass',limit='acceptance intentionally drops old controller undo points;shared SQL-write undo native')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(rows(a.out/'summary.csv')[0]))
if __name__=='__main__':main()
