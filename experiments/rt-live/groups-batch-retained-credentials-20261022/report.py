#!/usr/bin/env python3
"""Check mixed supplementary-group addition and credential replacement beside active versions."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-groups-batch-retained-credentials-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'matched'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
base_functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid'};fresh={'__x64_sys_getgroups','__x64_sys_getresuid'};functions=base_functions|fresh
source=value(r/'source-input.json.gz');assert source['new_entries']==2 and source['borrowed_entries']==10 and source['added_exports']==source['refreshed_exports']==1
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
phase=r/'matched-source-pipeline';assert value(phase/'summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
verified=value(phase/'verified.json.gz');assert len(verified)==2 and {v['function']for v in verified}==fresh and len(list((phase/'verify/kvm').glob('*.serial.gz')))==1
for v in verified:
 verdict=v['verdict'];assert v['ready']and verdict['rc']==0 and verdict['global_root_verified']and verdict['admitted']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'and verdict['global_functions']==(4 if v['function']=='__x64_sys_getgroups'else 2)
 for key in ['load_instructions','global_functions']:add(kind='fresh source admission',function=v['function'],metric=key,value=verdict[key],detail='two selected Linux source roots; own body admitted; unchanged verifier instruction limit; evidence='+str(phase/'verified.json.gz'))
assert {v['function']for v in value(r/'fresh-functions.json.gz')if v['status']=='emitted'}==fresh
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==9
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];position=value(r/'positions.json.gz');assert len(reply)==len(position)==35 and set(position.values())==set(range(len(reply)))and all(v['errno']==0 for v in reply)
def at(label):return reply[position[label]]
assert at('empty')['bindings']==[]and at('empty')['history_depth']==0
for version,label in [(1,'first'),(2,'second')]:
 v=at(label);assert v['op']=='link'and not v['partial']and v['history_depth']==version and {t['function']for t in v['bindings']}==base_functions and all(t['version']==version for t in v['bindings'])
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])
for history,label in [(3,'added'),(4,'replaced'),(5,'new-base')]:
 v=at(label);assert v['op']=='link'and v['history_depth']==history and {t['function']for t in v['bindings']}==functions and not v['partial']
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])and {t['function']for t in v['functions']}==(base_functions if history==5 else fresh)
 for t in v['bindings']:assert t['version']==(5 if history==5 and t['function']=='__x64_sys_getresuid'else 3 if history==5 and t['function']in base_functions else history if t['function']=='__x64_sys_getresuid'else 2 if t['function']in base_functions else 1 if history==3 else 2)
spawn=at('background');assert spawn['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=2,bindings=at('second')['bindings'])]
assert at('foreground')['inherited_views']==[dict(history=3,bindings=at('added')['bindings']),dict(history=4,bindings=at('replaced')['bindings'])]
assert at('foreground-after')['inherited_views']==[dict(history=0,bindings=at('new-base')['bindings'])]*2
for label in ['foreground','foreground-after']:
 v=at(label);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
tags=['before','published','retained','unobserved','fresh-called','all-retired']
for tag in tags:
 v=at('snapshot-'+tag);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
 v=at('running-'+tag);assert v['running']and v['pid']==spawn['pid']
assert at('accept')['op']=='commit'and at('accept')['bindings']==at('new-base')['bindings']and at('accept')['history_depth']==0
for label,start in [('retire-first',0),('retire-second',11)]:
 v=at(label);assert {t['candidate']for t in v['retired']}==set(range(start,start+11))and v['detached_observers']==0
for label in ['detach-first','detach-second']:assert at(label)['retired']==[]and at(label)['detached_observers']==11
for label in ['retained-before','retained-after','unobserved']:
 v=at(label);assert v['history_depth']==0 and len(v['programs'])==37 and v['bindings']==at('new-base')['bindings']
 for t in v['programs']:assert t['resident']==(t['candidate']>=22)and t['lookup_errno']==0
 add(kind='retained program lifetime',metric=label+'_IDs_without_loader_descriptor',value=22,detail='original UID groups remain alive with owned selected views; undo history absent; observers '+('detached'if label=='unobserved'else 'still attached for bounded call check'))
before={(v['function'],int(v['version'])):int(v['calls'])for v in at('retained-before')['counts']};after={(v['function'],int(v['version'])):int(v['calls'])for v in at('retained-after')['counts']}
for function in sorted(base_functions-{'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'}):
 for version in [1,2]:
  delta=after[(function,version)]-before[(function,version)];assert delta>0
  add(kind='calls after loader retirement',function=function,version=version,metric='entry_delta',value=delta,detail='both snapshots follow loader retirement and history removal; live task groups checked independently; observers detached afterward')
assert at('discard')['bindings']==[]and at('discard')['history_depth']==0
assert {v['candidate']for v in at('retire-newer')['retired']}==set(range(22,37))and at('retire-newer')['detached_observers']==15
held=at('newer-gone');assert held['bindings']==[]and held['history_depth']==0 and len(held['programs'])==37
for t in held['programs']:assert not t['resident']and t['lookup_errno']==(0 if t['candidate']<22 else -2)
add(kind='targeted reclamation',metric='newer_batch_lifetime_polls',value=held['lifetime_polls'],detail='all fifteen newer IDs absent while twenty-two older task-retained IDs remain available; all IDs returned; diagnostic polling is not a release barrier')
assert at('joined')['children_drained']and at('joined')['wait_status']==0 and at('joined')['pid']==spawn['pid']
final=at('final');assert len(final['programs'])==37 and len({v['program_id']for v in final['programs']})==37 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
assert {v['program_id']for v in held['programs']if v['candidate']<22}=={v['program_id']for v in final['programs']if v['candidate']<22}
for mode in ['live','foreground','foreground-after']:assert table(raw/'compiled'/(mode+'.csv.gz'))==table(raw/'native'/(mode+'.csv.gz'))
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','groups-race',512,['output history 3','output history 4']),('foreground-after','retained-race',512,['current accepted view','current accepted view'])]:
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
  for group,count in enumerate(orders):add(kind=mode+' shared state',arm=arm,group=group,version=versions[group],metric='first_exchange_histories',value=count,detail='actual group identity retained; private GIDs/personality and shared fs mask checked; added views also check nonzero real UIDs and restored credentials; file mode and group owner agree with separate native Linux')
  for key,num in [('checked_exchange_pairs',rounds),('final_file_modes_and_group_owners',2*rounds),('cpu_output_queries',sum(int(v['cpu_queries'])for v in output)),('state_checks',sum(int(v['state_checks'])for v in output)),('overlapping_call_intervals',overlap)]:add(kind=mode+' shared state',arm=arm,metric=key,value=num,detail='syscall brackets show opportunities for interleaving; no instruction-level switch-overlap proof or ordinary-call price')
 previous=0;previous_time=0
 for tag in tags:
  status=table(raw/arm/('snapshot-'+tag+'.csv.gz'));assert status==[dict(stage=tag,groups='2',progress='1',errors='0')]
  records=table(raw/arm/('live-'+tag+'-progress.csv.gz'));assert len(records)==1;v=records[0];before,after=int(v['rounds_before']),int(v['rounds_after']);begin,end=int(v['begin_ns']),int(v['end_ns'])
  assert v['stage']==tag and v['errors']=='0'and [v['pid_0'],v['pid_1']]==[t['pid']for t in ids_by[(arm,'live')]]and previous<=before and before+16<=after<8192 and previous_time<=begin<end
  previous,previous_time=after,end
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket output-batch publication, loader retirement, observer detachment, fresh callers and removal of every newer batch; original groups continue without being parked')
assert total_pairs==18432
for arm in ['native','compiled']:
 for mode,prefix in [('live','live-race'),('foreground','groups-race'),('foreground-after','retained-race')]:
  records=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
   add(kind=mode+' user state',arm=arm,group=group,metric='real_uid',value=v['real_uid'],detail='effective UID stays zero; real/effective IDs restored to zero; owned file UID checked separately; actual live task credentials')
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions
for function in sorted(functions):
 for version in sorted({v['version']for v in counts if v['function']==function}):
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zero shards; original version counters stop at explicit observer detach before live workloads finish')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds,base_versions in [('live',8192,[1,2]),('foreground',512,[2,2]),('foreground-after',512,[3,3])]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  if mode=='live':assert not any(v['function']=='__x64_sys_getgroups'and v['tgid']==tgid and int(v['calls'])for v in per_pid)
  expected_counts=[('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds),('__x64_sys_getuid',4*rounds+6),('__x64_sys_geteuid',4*rounds+6),('__x64_sys_getresuid',2*rounds+12),('__x64_sys_getresgid',2*rounds+12)]
  if mode!='live':expected_counts.append(('__x64_sys_getgroups',6*(2*rounds+2)+9))
  for function,expected in expected_counts:
   version=base_versions[group]
   if function=='__x64_sys_getgroups':version=group+1 if mode=='foreground'else 2
   if function=='__x64_sys_getresuid'and mode!='live':version=3+group if mode=='foreground'else 5
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert (0<calls<expected if mode=='live'else calls==expected),(mode,group,function,calls,expected)
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; exact assigned version for observed entries; original counters stop before completion; getgroups adds one export while getresuid is replaced in the same publication')
for arm in ['native','compiled']:
 for prefix in ['groups-race','retained-race']:
  records=table(raw/arm/(prefix+'-groups.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   expected=[4001,4001,4003,4294967295]if group==0 else [5001,5002,5002,5004]
   assert v['group']==str(group)and v['count']==str(3+group)and [int(v['gid_'+str(i)])for i in range(4)]==expected and v['errors']=='0'
   add(kind=prefix+' supplementary groups',arm=arm,group=group,metric='checked_group_count',value=v['count'],detail='actual sorted output='+','.join(str(x)for x in expected[:3+group])+'; duplicate groups preserved; original list restored and checked; restored count='+v['restored_count'])
  assert records==table(raw/('compiled'if arm=='native'else'native')/(prefix+'-groups.csv.gz'))
add(kind='group output differential',function='__x64_sys_getgroups',metric='fault_cases_per_foreground_group',value=5,detail='NULL, inaccessible, readonly and invalid output; cross-page output preserves first two writes; page-end success, oversized tails, zero-sized ignored pointers, negative/short buffers, sorted duplicates and restored private lists checked')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='named publication load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; evidence='+str(log))
assert len(named)==37 and all(named.count(n)==3 for n in base_functions-{'__x64_sys_getresuid'})and named.count('__x64_sys_getresuid')==5 and named.count('__x64_sys_getgroups')==2
previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 source batch; evidence='+str(previous))
for key,num in [('KVM_boots',3),('native_comparisons',9),('fresh_source_entries_admitted',2),('borrowed_source_entries',10),('added_exports',1),('refreshed_exports',1),('named_publication_loads',37),('original_ids_retained_without_loader_history_observer',22),('newer_ids_reclaimed_while_original_groups_run',15),('tracked_program_ids_reclaimed',37),('checked_exchange_pairs',total_pairs),('overlapping_call_intervals',total_overlap),('observed_compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='one two-root source verification boot and matching L1#6 native/compiled pair; no new function-name or whole-image coverage claim; original counters detach mid-workload')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=3,native_comparisons=9,fresh_source_entries=2,exchange_pairs=total_pairs,observed_compiled_entries=sum(int(v['calls'])for v in counts),original_ids_retained=22,newer_ids_reclaimed_while_original_groups_run=15,all_program_ids_reclaimed=37)))
