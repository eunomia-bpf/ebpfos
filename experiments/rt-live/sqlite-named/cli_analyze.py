#!/usr/bin/env python3
"""Check packaged CLI pairs, actual descendant entry counts and fixed policies."""
import argparse,gzip,json,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write,rows
from analyze import table,bootstrap

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--observed-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 runs=['observed']if a.observed_only else['observed','priced-1','priced-2'];pairs=[];applications=[];checks=[];objects=[];diffs=[];clocks=[];inputs=[];retirement=[]
 observed_plan=json.loads(gzip.decompress((a.raw/'observed/plan.json.gz').read_bytes()))
 retiring='--retire-views'in observed_plan['native'];delegating='--live-offers'in observed_plan['native'];delegations=[]
 for run in runs:
  root=a.raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
  assert ('observer.o'in plan['files'])==(run=='observed') and '--sqlite-cli'in plan['native']
  count=1 if run=='observed'else 32
  for arm in ['native','compiled']:
   local=table(root,arm,'pairs.csv');assert len(local)==count*5;groups=[];ids=set()
   for i,r in enumerate(local):
    assert r['sequence']==str(i+1)and r['block']==str(i//5)and r['errors']=='0'
    assert r['cell']==['native','unchanged','eager','per-process','reverse'][(i%5+i//5)%5]
    assert int(r['end_ns'])-int(r['begin_ns'])==int(r['makespan_ns'])>0
    pairs.append(dict(run=run,arm=arm,**r))
   for group in range(2):
    data=table(root,arm,f'applications-{group}.csv');groups.append(data);assert len(data)==len(local)
    assert len({r['pid']for r in data})==1
    for r,pair in zip(data,local):
     assert r['group']==str(group)and r['pid']==r['pgrp']and r['errors']=='0'
     assert int(r['units'])==int(r['queries'])==(100 if group else 8)
     assert r['sequence']==pair['sequence']and r['cell']==pair['cell']and r['block']==pair['block']
     assert int(r['cpu'])==1+((group+int(r['block']))%2)
     assert int(pair['begin_ns'])<=int(r['begin_ns'])<int(r['end_ns'])<=int(pair['end_ns'])
     version={'native':0,'unchanged':1,'eager':2,'per-process':1 if group else 2,'reverse':2 if group else 1}[r['cell']]
     assert int(r['version'])==(version if arm=='compiled'else 0)
     if delegating:assert int(r['view_slot'])==(version+2 if version else 0)
     applications.append(dict(run=run,arm=arm,**r))
    control=table(root,arm,f'checks-{group}.csv');assert len(control)==16 and all(r['errors']=='0'for r in control);checks.extend(dict(run=run,arm=arm,**r)for r in control)
    if delegating:
     offered=table(root,arm,f'offers-{group}.csv');assert len(offered)==2 and [r['policy']for r in offered]==['1','2']and [r['index']for r in offered]==['3','4']
     assert all(r['errors']=='0'and r['pid']==data[0]['pid']and r['group']==str(group)for r in offered)
     delegations.extend(dict(run=run,arm=arm,actual_transfer=arm=='compiled',**r)for r in offered)
    if retiring:
     controls=table(root,arm,f'retirement-{group}.csv');assert len(controls)==16
     assert len({r['check']for r in controls})==16
     for r in controls:
      wanted=-9 if arm=='compiled'and r['check']in ['retired-index-refuses','retired-incoming-refuses']else 0
      assert int(r['rc'])==int(r['expected'])==wanted and r['errors']=='0'and int(r['group'])==group
      assert int(r['version'])in ([0]if arm=='native'else[0,1,2])
      retirement.append(dict(run=run,arm=arm,**r))
    obj=table(root,arm,f'object-{group}.csv');assert len(obj)==1 and obj[0]['access']=='0'and obj[0]['bytes']=='67268608'
    ids.add((obj[0]['device'],obj[0]['inode']));objects.extend(dict(run=run,arm=arm,**r)for r in obj)
   assert len(ids)==1 and groups[0][0]['pid']!=groups[1][0]['pid']
   for left,right,pair in zip(*groups,local):assert min(int(left['end_ns']),int(right['end_ns']))-max(int(left['begin_ns']),int(right['begin_ns']))==int(pair['overlap_ns'])
   scalar=lambda name:gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().strip()
   assert scalar('clock-before')==scalar('clock-after')=='tsc'and scalar('database-before.sha256')==scalar('database-after.sha256')
   clocks.append(dict(run=run,arm=arm,clock='tsc',kernel=scalar('version'),sqlite_library=scalar('sqlite-version.txt'),database_sha256=scalar('database-after.sha256').split()[0]))
  diffs.extend(dict(run=run,**r)for r in json.loads(gzip.decompress((root/'differential.json.gz').read_bytes())))
  inputs.extend(dict(run=run,**r)for r in json.loads(gzip.decompress((a.raw/(run+'-inputs.json.gz')).read_bytes())))
 common=set.intersection(*({r['name']for r in inputs if r['run']==run}for run in runs))
 assert all(len({r['sha256']for r in inputs if r['name']==name})==1 for name in common)
 _,metrics=collect(a.raw/'observed',a.out/'live')
 workers={r['pid']:r['group']for r in applications if r['run']=='observed'and r['arm']=='compiled'}
 parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')};calls=[]
 for r in rows(a.out/'live/task-counts.csv'):
  group=workers.get(parents.get(r['tgid'],''))
  kind='CLI descendant including dynamic loader'if group is not None else'worker diagnostics'if r['tgid']in workers else'root setup'
  calls.append(dict(kind=kind,group=group if group is not None else workers.get(r['tgid'],''),**r))
 cli=[r for r in calls if r['kind'].startswith('CLI')]
 names={r['function']for r in rows(a.out/'live/functions.csv')}
 for name in names:
  function_calls=[r for r in cli if r['function']==name]
  assert len(function_calls)==(12 if retiring else 8)
  assert {(r['group'],r['version'])for r in function_calls}=={(g,v)for g in ['0','1']for v in (['3','4']if delegating else['1','2'])}
 assert {r['function']for r in cli}==names
 assert sum(int(r['calls'])for r in calls)==metrics['positive_compiled_calls']
 retired_children=[]
 if retiring:
  for group in ['0','1']:
   records={r['check']:r for r in retirement if r['arm']=='compiled'and r['group']==group}
   for prefix,version in [('old','1'),('new','2')]:
    pid=records[prefix+'-child-after-owner-close']['child_pid']
    assert records[prefix+'-child-drained']['child_pid']==pid
    observed=[r for r in cli if r['tgid']==pid]
    assert len(observed)==len(names)and {r['function']for r in observed}==names
    assert all(r['group']==group and r['version']==version and int(r['calls'])>0 for r in observed)
    retired_children.append(dict(group=group,role=prefix,version=version,pid=pid,calls=sum(int(r['calls'])for r in observed),scope='whole child lifetime,including loader;not phase-specific call counts'))
 comparisons=[];summaries=[];distributions=[]
 for run in runs:
  for arm in ['native','compiled']:
   for cell in ['native','unchanged','eager','per-process','reverse']:
    values=[int(r['makespan_ns'])for r in pairs if r['run']==run and r['arm']==arm and r['cell']==cell]
    summaries.append(dict(run=run,arm=arm,cell=cell,pairs=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),price_credit=run!='observed'))
  if run=='observed':continue
  for g in ['0','1']:
   for cell in ['native','unchanged','eager','per-process','reverse']:
    values=sorted(int(r['end_ns'])-int(r['begin_ns'])for r in applications if r['run']==run and r['arm']=='compiled'and r['group']==g and r['cell']==cell)
    distributions.append(dict(run=run,group=g,cell=cell,batches=len(values),median_ns=statistics.median(values),p95_ns=values[30],p99_ns=values[-1],max_ns=values[-1]))
  mixed=[r for r in pairs if r['run']==run and r['arm']=='compiled'and r['cell']=='per-process']
  for uniform in ['native','unchanged','eager']:
   baseline=[r for r in pairs if r['run']==run and r['arm']=='compiled'and r['cell']==uniform]
   assert [r['block']for r in mixed]==[r['block']for r in baseline]
   ratios=[int(x['makespan_ns'])/int(y['makespan_ns'])for x,y in zip(mixed,baseline)];low,high=bootstrap(ratios)
   m=statistics.median(int(r['makespan_ns'])for r in mixed);b=statistics.median(int(r['makespan_ns'])for r in baseline)
   comparisons.append(dict(run=run,uniform=uniform,matched_blocks=32,mixed_median_ns=m,uniform_median_ns=b,gain_percent=100*(1-m/b),paired_ratio_median=statistics.median(ratios),paired_bootstrap_low=low,paired_bootstrap_high=high,paired_wins=sum(v<1 for v in ratios),worst_paired_ratio=max(ratios),median_win=m<b,interval_below_parity=high<1))
 summary=dict(KVM_boots=2*len(runs),measured_CLI_batches=len(applications),checked_SQL_queries=sum(int(r['queries'])for r in applications),compatibility_checks=len(checks),stdout_hash_comparisons=len(diffs),nonoverlapping_pairs=sum(int(r['overlap_ns'])<=0 for r in pairs),compiled_calls=metrics['positive_compiled_calls'],CLI_descendant_calls=sum(int(r['calls'])for r in cli),new_linked_names=0,independent_mutable_algorithms='unaccepted',per_call_cost='unmeasured',all_uniform_medians_beaten=bool(comparisons)and all(r['median_win']for r in comparisons),all_paired_intervals_below_parity=bool(comparisons)and all(r['interval_below_parity']for r in comparisons))
 unmaps=[]
 for run in runs:
  for group in range(2):
   root=a.raw/run
   if not(root/'native'/f'unmap-{group}.csv.gz').exists():continue
   native=table(root,'native',f'unmap-{group}.csv');compiled=table(root,'compiled',f'unmap-{group}.csv')
   expected={(str(v),label)for v in range(3)for label in ['zero-length-unmap','unaligned-unmap','middle-unmap-retains-neighbors']}
   assert native==compiled and len(native)==9
   assert {(r['version'],r['check'])for r in native}==expected and all(r['group']==str(group)and r['errors']=='0'for r in native)
   unmaps.extend(dict(run=run,arm=arm,**r)for arm,data in [('native',native),('compiled',compiled)]for r in data)
 if unmaps:
  summary.update(unmap_state_checks=len(unmaps));write(a.out/'unmap-state.csv',unmaps)
 if '--open-retry'in observed_plan['native']:
  import csv,io
  opening=[]
  for run in runs:
   root=a.raw/run
   for group in range(2):
    native=table(root,'native',f'open-{group}.csv');compiled=table(root,'compiled',f'open-{group}.csv')
    assert native==compiled and len(native)==16
    expected={'trailing-slot':-22,'malformed-channel':-22,'missing-manager':-2,'wrong-manager-layout':-91}
    for arm,data in [('native',native),('compiled',compiled)]:
     assert len({(r['case'],r['check'])for r in data})==16
     for r in data:
      assert r['group']==str(group)and r['case']in expected and r['errors']=='0'
      wanted=expected[r['case']]if r['check']=='specific-refusal'else 1
      assert int(r['rc'])==int(r['expected'])==wanted
      opening.append(dict(run=run,arm=arm,**r))
  summary.update(failed_open_checks=len(opening),failed_open_errors=0)
  write(a.out/'open-retry.csv',opening)
  # Only the original repair experiment has a pre-fix host fixture. Later
  # KVM applications still check every real refusal/retry above without
  # depending on that historical host run or relabeling it current evidence.
  historical=a.raw/'before-host.json.gz'
  if historical.exists():
   before=json.loads(gzip.decompress(historical.read_bytes()));assert before['rc']==1
   initial=list(csv.DictReader(io.StringIO(before['stdout'])))
   assert len(initial)==16 and sum(int(r['errors'])for r in initial)==11
   summary.update(pre_fix_host_errors=11,priced_windows=False)
   write(a.out/'open-before-host.csv',initial)
 if delegating:
  summary.update(delegation_rows=len(delegations),actual_compiled_delegations=sum(r['actual_transfer']for r in delegations),native_protocol_rows=sum(not r['actual_transfer']for r in delegations),source='fresh versions linked after worker launch',worker_trial_rollbacks_per_compiled_guest=4,live_alias_checks_per_worker=5)
  write(a.out/'delegations.csv',delegations)
  conflicts=[]
  for run in runs:
   if run=='observed':continue
   for group,baseline,peer,winner in [('0','unchanged','original','eager'),('1','eager','eager','original')]:
    chosen=[r for r in applications if r['run']==run and r['arm']=='compiled'and r['group']==group and r['cell']=='per-process']
    other=[r for r in applications if r['run']==run and r['arm']=='compiled'and r['group']==group and r['cell']==baseline]
    assert [r['block']for r in chosen]==[r['block']for r in other]
    duration=lambda r:int(r['end_ns'])-int(r['begin_ns'])
    ratios=[duration(x)/duration(y)for x,y in zip(chosen,other)];low,high=bootstrap(ratios)
    selected=statistics.median(map(duration,chosen));uniform=statistics.median(map(duration,other))
    conflicts.append(dict(run=run,group=group,peer_policy_fixed=peer,chosen_policy=winner,baseline_cell=baseline,matched_blocks=len(ratios),chosen_median_ns=selected,baseline_median_ns=uniform,gain_percent=100*(1-selected/uniform),paired_low=low,paired_high=high,wins=sum(r<1 for r in ratios),worst_ratio=max(ratios)))
  if conflicts:write(a.out/'policy-conflict.csv',conflicts)
 if retiring:
  summary.update(retirement_checks=len(retirement),actual_retired_offers=4,rollbacks_after_retirement=2,live_CLI_tasks_after_owner_close=len(retired_children),extra_held_CLI_queries=20)
  write(a.out/'capability-retirement.csv',retirement);write(a.out/'retired-child-counts.csv',retired_children)
 for name,data in [('applications',applications),('pairs',pairs),('checks',checks),('objects',objects),('differentials',diffs),('clocks',clocks),('entry-attribution',calls),('summary',summaries),('acceptance',[summary]),('inputs',inputs)]:write(a.out/(name+'.csv'),data)
 if comparisons:write(a.out/'comparisons.csv',comparisons)
 if distributions:write(a.out/'application-distributions.csv',distributions)
 print(json.dumps(summary))
if __name__=='__main__':main()
