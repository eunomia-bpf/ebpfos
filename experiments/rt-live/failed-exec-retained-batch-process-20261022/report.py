#!/usr/bin/env python3
"""Check retained versions and unchanged credentials after failed exec, then successful exec."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-failed-exec-retained-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'matched'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};changed={'__x64_sys_getresgid','__x64_sys_getgroups'}
source=value(r/'source-input.json.gz');assert source['borrowed_entries']==10 and source['new_entries']==2 and source['added_exports']==0 and source['refreshed_exports']==2
assert len(value(r/'fresh-functions.json.gz'))==2
summary=value(r/'matched-source-pipeline/summary.json.gz');assert summary['selected']==2 and summary['compiled']==2 and summary['admitted']==2
verified=value(r/'matched-source-pipeline/verified.json.gz');assert len(verified)==2 and len(list((r/'matched-source-pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in verified:
 assert item['ready'] and item['component_closure'] and item['verdict']['rc']==0
 assert item['verdict']['own_body_verdict']=='admitted' and item['verdict']['global_root_verified'] and item['verdict']['stock_verifier_attempted']
 for metric in ['load_instructions','global_functions']:add(kind='fresh source admission',function=item['function'],metric=metric,value=item['verdict'][metric],detail='two existing credential exports recompiled from Linux source, verified in KVM and republished in complete batches; no new function-name coverage')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==10
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];position=value(r/'positions.json.gz');assert len(reply)==len(position)==34 and set(position.values())==set(range(len(reply)))and all(v['errno']==0 for v in reply)
def at(label):return reply[position[label]]
assert at('empty')['bindings']==[]and at('empty')['history_depth']==0
for version,label in [(1,'first'),(2,'second')]:
 v=at(label);assert v['op']=='link'and not v['partial']and v['history_depth']==version and {t['function']for t in v['bindings']}==functions and all(t['version']==version for t in v['bindings'])
for label,history in [('replacement-before',3),('new-base',4),('replacement-after',1)]:
 v=at(label);assert v['op']=='link'and v['history_depth']==history and {t['function']for t in v['bindings']}==functions and not v['partial']
 assert {t['function']for t in v['functions']}==(functions if label=='new-base'else changed)
 for t in v['bindings']:assert t['version']==(3 if label=='replacement-before'and t['function']in changed else 2 if label=='replacement-before'else 4 if label=='new-base'and t['function']in changed else 5 if label=='replacement-after'and t['function']in changed else 3)
for label in ['first','second','replacement-before','new-base','replacement-after']:assert all(t['applied']and t['errno']==0 and t['stage']=='current_image_verified'for t in at(label)['functions'])
spawn=at('background');assert spawn['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=2,bindings=at('second')['bindings'])]
assert at('foreground')['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=3,bindings=at('replacement-before')['bindings'])]
assert at('foreground-after')['inherited_views']==[dict(history=1,bindings=at('replacement-after')['bindings'])]*2
for label in ['foreground','foreground-after','fork-start','fork-release']:
 v=at(label);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
tags=['before','forked','republished','children-done','all-retired']
for tag in tags:
 v=at('snapshot-'+tag);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
 v=at('running-'+tag);assert v['running']and v['pid']==spawn['pid']
assert at('accept')['op']=='commit'and at('accept')['bindings']==at('new-base')['bindings']and at('accept')['history_depth']==0
for label,start in [('retire-first',0),('retire-second',12)]:assert {t['candidate']for t in at(label)['retired']}==set(range(start,start+12))and at(label)['detached_observers']==0
for label in ['detach-first','detach-second']:assert at(label)['retired']==[]and at(label)['detached_observers']==12
for label,selected,history,total in [('forked','new-base',0,38),('unobserved','replacement-after',1,40)]:
 v=at(label);assert v['history_depth']==history and len(v['programs'])==total and v['bindings']==at(selected)['bindings']
 for t in v['programs']:assert t['resident']==(t['candidate']>=24)and t['lookup_errno']==0
 add(kind='retained program lifetime',metric=label+'_IDs_without_loader_descriptor',value=24,detail='parent groups and forked callers retain selected views; forked callers close descriptors 3 and above; observers '+('still attached for initial inherited-call check'if label=='forked'else 'detached before private child work'))
assert at('discard')['bindings']==[]and at('discard')['history_depth']==0
assert {t['candidate']for t in at('retire-newer')['retired']}==set(range(24,40))and at('retire-newer')['detached_observers']==16
held=at('newer-gone');assert held['bindings']==[]and held['history_depth']==0 and len(held['programs'])==40
for t in held['programs']:assert not t['resident']and t['lookup_errno']==(0 if t['candidate']<24 else -2)
assert at('joined')['children_drained']and at('joined')['wait_status']==0 and at('joined')['pid']==spawn['pid']
final=at('final');assert len(final['programs'])==40 and len({t['program_id']for t in final['programs']})==40 and all(not t['resident']and t['lookup_errno']==-2 for t in final['programs'])
for mode in ['live','foreground','foreground-after','fork-start','fork-release']:assert table(raw/'compiled'/(mode+'.csv.gz'))==table(raw/'native'/(mode+'.csv.gz'))
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','groups-race',512,['original history 1','replacement history 3']),('foreground-after','retained-race',512,['new current history 1','new current history 1'])]:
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
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket forked caller readiness, a later replacement, private child work after observer detach and newer batch reclamation; original groups continue without being parked')
assert total_pairs==18432
child_ids={}
for arm in ['native','compiled']:
 records=table(raw/arm/'live-forks.csv.gz');child_ids[arm]=records;assert len(records)==2 and len({v['pid']for v in records})==2
 forked=table(raw/arm/'live-forked-progress.csv.gz')[0];republished=table(raw/arm/'live-republished-progress.csv.gz')[0];done=table(raw/arm/'live-children-done-progress.csv.gz')[0]
 for group,v in enumerate(records):
  parent=ids_by[(arm,'live')][group]
  assert v['group']==str(group)and v['parent']==v['pgrp']==parent['pid']and v['pid']!=parent['pid']and v['rounds']=='512'and v['files']=='516'and v['cpu_queries']=='530'and v['wait_status']==v['errors']=='0'
  closed,failed_begin,failed_end,executed,ready,begin,end=[int(v[k])for k in ['descriptors_closed_ns','failed_begin_ns','failed_end_ns','exec_ns','ready_ns','begin_ns','end_ns']]
  assert v['failed_execs']=='3' and [v[k]for k in ['missing_errno','bad_address_errno','format_errno']]==['2','14','8']
  assert int(parent['begin_ns'])<closed<failed_begin<failed_end<executed<ready<=int(forked['begin_ns'])and int(republished['end_ns'])<begin<end<=int(done['begin_ns'])<int(parent['end_ns'])
  for key in ['failed_execs','missing_errno','bad_address_errno','format_errno','descriptors_closed_ns','failed_begin_ns','failed_end_ns','exec_ns','ready_ns','begin_ns','end_ns']:add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='three exec failures preserve saved GID 0; successful exec changes saved GID to effective GID; same PID and process group; control mapping reopened and its descriptor closed before selected calls')
  add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric='exec_to_control_mapping_ns',value=executed-failed_end,detail='elapsed after failed-exec checks through successful exec, static program startup and control mapping; excludes later component calls')
  for key in ['checks','files','cpu_queries','rounds']:add(kind='executed child private state',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='child PID='+v['pid']+'; parent/PGRP='+parent['pid']+'; descriptors 3+ closed before exec; saved GID becomes effective GID across exec; inherited calls run without handoff environment; private UID/GID/groups/personality/umask and file effects checked after observers detach; selected owner record never reused')
 for mode,prefix in [('live','live-race'),('foreground','groups-race'),('foreground-after','retained-race')]:
  uids=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(uids)==2
  for group,v in enumerate(uids):assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
  records=table(raw/arm/(prefix+'-groups.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   expected=[4001,4001,4003,4294967295]if group==0 else [5001,5002,5002,5004]
   assert v['group']==str(group)and v['count']==str(3+group)and [int(v['gid_'+str(i)])for i in range(4)]==expected and v['errors']=='0'
  assert records==table(raw/('compiled'if arm=='native'else'native')/(prefix+'-groups.csv.gz'))
for group in [0,1]:
 for key in ['checks','files','cpu_queries','rounds','wait_status','failed_execs','missing_errno','bad_address_errno','format_errno','errors']:assert child_ids['native'][group][key]==child_ids['compiled'][group][key]
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions
for function in sorted(functions):
 for version in sorted({v['version']for v in counts if v['function']==function}):
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zero shards; original observers detach before private child work and parent completion')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds in [('live',8192),('foreground',512),('foreground-after',512)]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  expected_counts=[('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds),('__x64_sys_getuid',4*rounds+6),('__x64_sys_geteuid',4*rounds+6),('__x64_sys_getresuid',2*rounds+12),('__x64_sys_getresgid',2*rounds+12),('__x64_sys_getgroups',6*(2*rounds+2)+9)]
  for function,expected in expected_counts:
   version=group+1 if mode=='live'else 1 if mode=='foreground'and group==0 else 3 if mode=='foreground'and function in changed else 2 if mode=='foreground'else 5 if function in changed else 3
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert (0<calls<expected if mode=='live'else calls==expected),(mode,group,function,calls,expected)
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; assigned version for all observed calls; original counters stop at explicit detach')
for group,child in enumerate(child_ids['compiled']):
 for function,expected in [('__x64_sys_getcpu',18),('__x64_sys_getgid',8),('__x64_sys_getegid',8),('__x64_sys_getuid',8),('__x64_sys_geteuid',8),('__x64_sys_getresuid',4),('__x64_sys_getresgid',4),('__x64_sys_getgroups',24),('__x64_sys_personality',4),('__x64_sys_umask',5)]:
  selected=[v for v in per_pid if v['function']==function and v['tgid']==child['pid']];assert {v['version']for v in selected}=={str(group+1)};calls=sum(int(v['calls'])for v in selected);assert calls==expected,(group,function,calls,expected)
  add(kind='failed and successful exec inherited entries',group=group,function=function,version=group+1,metric='calls',value=calls,detail='TGID='+child['pid']+'; inherited selected version used after each failed exec and successful exec without view handoff or reselecting; parent loader/history references already retired; no reselection by child; later private work intentionally unobserved')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='verified named load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; Linux source objects verified again, including two freshly recompiled credential exports; evidence='+str(log))
assert len(named)==40 and all(named.count(n)==(5 if n in changed else 3)for n in functions)
previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 run; evidence='+str(previous))
for key,num in [('KVM_boots',3),('native_comparisons',10),('source_entries_reused',10),('freshly_compiled_existing_exports',2),('new_source_guests',1),('verified_named_loads',40),('original_ids_retained_without_loader_history_observer',24),('newer_ids_reclaimed_while_original_groups_run',16),('tracked_program_ids_reclaimed',40),('checked_exchange_pairs',total_pairs),('failed_execs_both_guests',12),('forked_private_files_both_guests',2064),('overlapping_call_intervals',total_overlap),('observed_compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='matching L1#6 native/compiled pair; children close inherited descriptors and keep selected versions across exec; no new Linux source coverage or general inheritance proof; private work follows explicit observer detach')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=3,native_comparisons=10,exchange_pairs=total_pairs,observed_compiled_entries=sum(int(v['calls'])for v in counts),failed_execs=12,forked_private_files=2064,all_program_ids_reclaimed=40)))
