#!/usr/bin/env python3
"""Check stateful process versions survive loader, history and observer retirement."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-retired-state-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'retry'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'}
source=value(r/'source-input.json.gz');assert source['prepared_here']is False and source['entries']==7
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==11
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(reply)==43
position=value(r/'positions.json.gz');assert len(position)==len(reply)and set(position.values())==set(range(len(reply)))
def at(label):return reply[position[label]]
assert all(v['errno']==(-22 if i==position['invalid-wait-target']else 0)for i,v in enumerate(reply))
invalid=at('invalid-wait-target');assert invalid['op']=='status'and invalid['bindings']==at('third')['bindings']and invalid['history_depth']==0 and 'programs'not in invalid
initial_run=r/'matched';initial_plan=value(initial_run/'plan.json.gz');check_plan(initial_plan,initial_run);assert len(initial_plan['compare'])==11
initial_positions=value(r/'initial-positions.json.gz');initial_reply=[json.loads(v)for v in gzip.decompress((initial_run/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
for label,start in [('unpublished',14),('fresh-retired',21)]:
 records=initial_reply[initial_positions[label]]['programs'];targets=[v for v in records if start<=v['candidate']<start+7];assert len(targets)==7 and all(not v['resident']for v in targets)
 remaining=sum(v['lookup_errno']==0 for v in targets);assert remaining>0
 add(kind='initial immediate lookup',metric=label+'_retired_IDs_still_visible',value=remaining,detail='initial reporter wrongly expected immediate reclamation; separate native comparisons passed; later final lookup reclaimed every ID; evidence='+str(initial_run/'compiled/session-0/commands.jsonl.gz'))
assert len(initial_reply[-1]['programs'])==28 and all(not v['resident']and v['lookup_errno']==-2 for v in initial_reply[-1]['programs'])
assert value(r/'initial-report-counterexample.json.gz')['rc']==1

assert at('empty')['bindings']==[]and at('empty')['history_depth']==0
for version,label,history in [(1,'first',1),(2,'second',2),(3,'third',3),(4,'fourth',1)]:
 v=at(label);assert v['op']=='link'and not v['partial']and v['history_depth']==history and {t['function']for t in v['bindings']}==functions and all(t['version']==version for t in v['bindings'])
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])
spawn=at('background');assert spawn['op']=='spawn'and spawn['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=2,bindings=at('second')['bindings'])]
tags=['before','published','retained','unobserved','unpublished','relinked','fresh-retired']
for tag in tags:
 v=at('snapshot-'+tag);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
 v=at('running-'+tag);assert v['op']=='job_status'and v['running']and v['pid']==spawn['pid']
for label in ['foreground','priority-third','priority-fourth']:
 v=at(label);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
assert at('foreground')['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=3,bindings=at('third')['bindings'])]
for label,binding in [('accept-third','third'),('accept-fourth','fourth')]:assert at(label)['op']=='commit'and at(label)['history_depth']==0 and at(label)['bindings']==at(binding)['bindings']
for label in ['discard-third','discard-fourth']:assert at(label)['op']=='commit'and at(label)['history_depth']==0 and at(label)['bindings']==[]
for label,start in [('retire-first',0),('retire-second',7),('retire-third',14),('retire-fourth',21)]:
 v=at(label);assert v['op']=='retire'and {t['candidate']for t in v['retired']}==set(range(start,start+7))and v['detached_observers']==(0 if start<14 else 7)
for label in ['detach-first','detach-second']:
 v=at(label);assert v['retired']==[]and v['detached_observers']==7
# Retired loader descriptors are independent from the selected task views.
for label,total,selected,observed in [('retained-before',21,'third',True),('retained-after',21,'third',True),('unobserved',21,'third',False),('unpublished',21,None,False),('fresh-retired',28,None,False)]:
 v=at(label);assert v['history_depth']==0 and len(v['programs'])==total and v['bindings']==(at(selected)['bindings']if selected else [])
 for t in v['programs']:
  if t['candidate']<14:assert not t['resident']and t['lookup_errno']==0
  elif selected:assert t['resident']and t['lookup_errno']==0
  else:assert not t['resident']and t['lookup_errno']==-2
 add(kind='retained program lifetime',metric=label+'_IDs_without_loader_descriptor',value=14,detail='original process groups still alive; undo history empty; observers '+('retained for counter check'if observed else 'detached before this status'))
for label,targets in [('unpublished',list(range(14,21))),('fresh-retired',list(range(21,28)))]:
 add(kind='targeted reclamation',metric=label+'_lifetime_polls',value=at(label)['lifetime_polls'],detail='wait only for retired candidates '+str(targets)+'; still report all programs; fourteen unrelated task-retained IDs remain available; no release barrier inferred')
before={(v['function'],int(v['version'])):int(v['calls'])for v in at('retained-before')['counts']};after={(v['function'],int(v['version'])):int(v['calls'])for v in at('retained-after')['counts']}
stateful=functions-{'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'}
for function in sorted(stateful):
 for version in [1,2]:
  delta=after[(function,version)]-before[(function,version)];assert delta>0
  add(kind='calls after loader retirement',function=function,version=version,metric='entry_delta',value=delta,detail='both counter snapshots follow loader descriptor retirement and undo history removal; original groups still checked and running; observers detached afterward')
assert at('joined')['op']=='join'and at('joined')['pid']==spawn['pid']and at('joined')['children_drained']and at('joined')['wait_status']==0
final=at('final');assert final['bindings']==[]and final['history_depth']==0 and len(final['programs'])==28
assert len({v['program_id']for v in final['programs']})==28 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
assert {v['program_id']for v in at('fresh-retired')['programs']if v['candidate']<14}=={v['program_id']for v in final['programs']if v['candidate']<14}
native_priority=table(raw/'native/priority.csv.gz');assert len(native_priority)==64
for name in ['priority-third','priority-fourth']:assert table(raw/'compiled'/(name+'.csv.gz'))==native_priority
for name in ['live','foreground']:assert table(raw/'compiled'/(name+'.csv.gz'))==table(raw/'native'/(name+'.csv.gz'))
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','shared-race',512,[1,3])]:
  ids=table(raw/arm/(prefix+'-ids.csv.gz'));ids_by[(arm,mode)]=ids
  assert len(ids)==2 and [v['group']for v in ids]==['0','1']and len({v['pid']for v in ids})==2 and all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in ids)
  output=table(raw/arm/(mode+'.csv.gz'));assert len(output)==2
  for group,v in enumerate(output):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']==str(rounds)and v['cpu_queries']==str(2*rounds+15)and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'
  histories=table(raw/arm/(prefix+'-history.csv.gz'));assert len(histories)==rounds;orders=[0,0];overlap=0
  for index,v in enumerate(histories):
   h={k:int(x)for k,x in v.items()};initial=(3*index)&511;written=[(initial+1)&511,(initial+2)&511];assert h['round']==index and h['initial']==initial and [h['written_0'],h['written_1']]==written
   zero=h['previous_0']==initial and h['previous_1']==written[0];one=h['previous_1']==initial and h['previous_0']==written[1];assert zero!=one and h['final_mask']==written[1 if zero else 0];orders[0 if zero else 1]+=1
   assert h['begin_0']<=h['end_0']and h['begin_1']<=h['end_1'];overlap+=min(h['end_0'],h['end_1'])>max(h['begin_0'],h['begin_1'])
  assert all(orders)and overlap>0;total_pairs+=rounds;total_overlap+=overlap
  for group,count in enumerate(orders):add(kind=mode+' shared state',arm=arm,group=group,version=versions[group],metric='first_exchange_histories',value=count,detail='actual group identity retained; private GIDs/personality and shared fs mask checked; file mode and group owner agree with separate native Linux')
  for key,num in [('checked_exchange_pairs',rounds),('final_file_modes_and_group_owners',2*rounds),('cpu_output_queries',sum(int(v['cpu_queries'])for v in output)),('state_checks',sum(int(v['state_checks'])for v in output)),('overlapping_call_intervals',overlap)]:add(kind=mode+' shared state',arm=arm,metric=key,value=num,detail='syscall brackets show opportunities for interleaving; no instruction-level switch-overlap proof or ordinary-call price')
 previous=0;previous_time=0
 for tag in tags:
  status=table(raw/arm/('snapshot-'+tag+'.csv.gz'));assert status==[dict(stage=tag,groups='2',progress='1',errors='0')]
  records=table(raw/arm/('live-'+tag+'-progress.csv.gz'));assert len(records)==1;v=records[0];before,after=int(v['rounds_before']),int(v['rounds_after']);begin,end=int(v['begin_ns']),int(v['end_ns'])
  assert v['stage']==tag and v['errors']=='0'and [v['pid_0'],v['pid_1']]==[t['pid']for t in ids_by[(arm,'live')]]and previous<=before and before+16<=after<8192 and previous_time<=begin<end
  previous,previous_time=after,end
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket history removal, loader retirement, observer detach and a fresh publication/retirement; original groups continue without being parked')
assert total_pairs==17408
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions and {v['version']for v in counts}=={'1','2','3','4'}
for function in sorted(functions):
 for version in ['1','2','3','4']:
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zero shards; old-version counters stop at explicit observer detach before the background workload finishes')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds,versions in [('live',8192,[1,2]),('foreground',512,[1,3])]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid'];version=versions[group]
  for function,expected in [('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds)]:
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert (0<calls<expected if mode=='live'else calls==expected)
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; exact assigned version for every observed call; background counters stop at explicit detach, while histories and file effects continue to completion')
for label,version in [('priority-third',3),('priority-fourth',4)]:
 tgid=str(at(label)['pid'])
 for function,expected in [('__x64_sys_sched_get_priority_max',2688),('__x64_sys_sched_get_priority_min',2688),('__x64_sys_umask',448),('__x64_sys_personality',576)]:
  selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)}and sum(int(v['calls'])for v in selected)==expected
  add(kind='fresh batch entries',function=function,version=version,metric='calls',value=expected,detail='TGID='+tgid+'; exact native output; fresh batch callable while original retired versions remain live')
named=[]
for path in sorted([* (raw/'compiled/session-0').glob('candidate*.exports.csv.gz'),* (initial_run/'compiled/session-0').glob('candidate*.exports.csv.gz')]):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='named publication load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; evidence='+str(log))
assert len(named)==56 and all(named.count(f)==8 for f in functions)
previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 batch; evidence='+str(previous))
for key,num in [('KVM_boots',4),('native_comparisons',22),('named_publication_loads_including_initial',56),('corrected_tracked_program_ids_reclaimed',28),('source_entries_reused',7),('new_source_guests',0),('tracked_program_ids_reclaimed',28),('original_ids_retained_without_history_loader_or_observer',14),('newer_ids_reclaimed_while_old_groups_run',14),('checked_exchange_pairs',total_pairs),('overlapping_call_intervals',total_overlap),('observed_compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='initial and corrected L1#6 native/compiled pairs; state and call totals below describe corrected pair; source admission belongs to the preceding run; no new function-name or whole-image coverage claim')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=4,native_comparisons=22,exchange_pairs=total_pairs,observed_compiled_entries=sum(int(v['calls'])for v in counts),original_ids_retained_without_loader_history_observer=14,all_program_ids_reclaimed=28)))
