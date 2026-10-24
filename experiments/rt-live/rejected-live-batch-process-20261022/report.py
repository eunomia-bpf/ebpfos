#!/usr/bin/env python3
"""Check atomic refusal, cleanup and retry while retained process versions keep calling."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-rejected-live-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'matched'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'}
source=value(r/'source-input.json.gz');assert source['prepared_here']is False and source['entries']==7
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==11
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(reply)==34 and all(v['errno']==(-125 if i==6 else 0)for i,v in enumerate(reply))
assert reply[0]['bindings']==[]and reply[0]['history_depth']==0
for history,index in [(1,1),(2,2),(3,15)]:
 v=reply[index];assert v['op']=='link'and not v['partial']and v['history_depth']==history and {t['function']for t in v['bindings']}==functions
 assert all(t['version']==(history if history<3 else 3 if t['function']=='__x64_sys_getcpu'else 4)for t in v['bindings'])
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])
replacement={v['function']:v['version']for v in reply[15]['bindings']}
rejected=reply[6];assert rejected['op']=='link'and rejected['partial']is False and rejected['bindings']==reply[2]['bindings']and rejected['history_depth']==2
assert {v['function']for v in rejected['functions']}==functions and all(v['applied']is False for v in rejected['functions'])
for receipt in rejected['functions']:
 wrong=receipt['function']=='__x64_sys_getcpu'
 assert receipt['errno']==(-91 if wrong else -125)and receipt['stage']==('program_load'if wrong else 'current_image_verified')and receipt['reason']==('entry_check'if wrong else 'component_incomplete')
 add(kind='rejected batch',function=receipt['function'],metric='errno',value=receipt['errno'],detail='stage='+receipt['stage']+'; reason='+receipt['reason']+'; no bindings or history published')
assert reply[7]['bindings']==reply[2]['bindings']and reply[7]['history_depth']==2 and len(reply[7]['programs'])==20
assert {v['candidate']for v in reply[11]['retired']}==set(range(14,20))
assert reply[12]['bindings']==reply[2]['bindings']and reply[12]['history_depth']==2 and len(reply[12]['programs'])==20
for index in [7,12]:
 for v in reply[index]['programs']:
  gone=index==12 and v['candidate']>=14;assert v['resident']is not gone and v['lookup_errno']==(-2 if gone else 0)
for index in [4,8,10,13,16,18,19,21,25,27]:assert reply[index]['children_drained']and reply[index]['wait_status']==0 and reply[index]['differential']['equal']
spawn=reply[3];assert spawn['op']=='spawn'and spawn['inherited_views']==[dict(history=1,bindings=reply[1]['bindings']),dict(history=2,bindings=reply[2]['bindings'])]
for index in [5,9,14,17,22,26]:assert reply[index]['op']=='job_status'and reply[index]['running']and reply[index]['pid']==spawn['pid']
assert reply[18]['inherited_views']==[dict(history=1,bindings=reply[1]['bindings']),dict(history=3,bindings=reply[15]['bindings'])]
assert reply[20]['op']=='rollback'and reply[20]['bindings']==reply[2]['bindings']and reply[20]['history_depth']==2
assert {v['candidate']for v in reply[23]['retired']}==set(range(20,27))
for index in [24,29]:
 v=reply[index];assert len(v['programs'])==27 and v['bindings']==reply[2]['bindings']and v['history_depth']==2
 for program in v['programs']:
  if program['candidate']<14:assert program['resident']and program['lookup_errno']==0
  else:assert not program['resident']and program['lookup_errno']==-2
assert reply[28]['op']=='join'and reply[28]['pid']==spawn['pid']and reply[28]['children_drained']and reply[28]['wait_status']==0
assert reply[30]['bindings']==reply[1]['bindings']and reply[30]['history_depth']==1
assert reply[31]['bindings']==[]and reply[31]['history_depth']==0
assert {v['candidate']for v in reply[32]['retired']}==set(range(14))
assert len(reply[33]['programs'])==27 and all(not v['resident']and v['lookup_errno']==-2 for v in reply[33]['programs'])
assert len({v['program_id']for v in reply[33]['programs']})==27
native_priority=table(raw/'native/priority.csv.gz');assert len(native_priority)==64
for name in ['priority-preserved','priority-new','priority-restored']:assert table(raw/'compiled'/(name+'.csv.gz'))==native_priority
for name in ['live','foreground']:assert table(raw/'compiled'/(name+'.csv.gz'))==table(raw/'native'/(name+'.csv.gz'))
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','shared-race',512,[1,'history 3'])]:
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
 for tag in ['before','refused','cold-retired','published','restored','retired']:
  status=table(raw/arm/('snapshot-'+tag+'.csv.gz'));assert status==[dict(stage=tag,groups='2',progress='1',errors='0')]
  records=table(raw/arm/('live-'+tag+'-progress.csv.gz'));assert len(records)==1;v=records[0];before,after=int(v['rounds_before']),int(v['rounds_after']);begin,end=int(v['begin_ns']),int(v['end_ns'])
  assert v['stage']==tag and v['errors']=='0'and [v['pid_0'],v['pid_1']]==[t['pid']for t in ids_by[(arm,'live')]]and previous<=before and before+16<=after<8192 and previous_time<=begin<end
  previous,previous_time=after,end
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket batch refusal, cold-candidate reclamation, correct retry, rollback and replacement retirement; original groups continue without being parked')
assert total_pairs==17408
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions and {v['version']for v in counts}=={'1','2','3','4'}
for function in sorted(functions):
 for version in sorted({v['version']for v in counts if v['function']==function}):
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zero shards; third-version counters retained after observer detach')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds,versions in [('live',8192,[1,2]),('foreground',512,[1,None])]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  for function,expected in [('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds)]:
   version=versions[group]or replacement[function]
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert calls==expected
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; every observed call stays in its assigned version across publication/rollback; no third-version entries from original groups')
for function in sorted(functions-{'__x64_sys_getcpu'}):
 cold=[v for v in counts if v['function']==function and v['version']=='3'];assert cold and sum(int(v['calls'])for v in cold)==0
 add(kind='unpublished candidate',function=function,version=3,metric='calls',value=0,detail='all CPU shards read after observer detach; reclaimed before correct retry; original groups remained running')
for index,versions in [(10,{n:2 for n in functions}),(19,replacement),(27,{n:2 for n in functions})]:
 tgid=str(reply[index]['pid'])
 for function,expected in [('__x64_sys_sched_get_priority_max',2688),('__x64_sys_sched_get_priority_min',2688),('__x64_sys_umask',448),('__x64_sys_personality',576)]:
  selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(versions[function])}and sum(int(v['calls'])for v in selected)==expected
  add(kind='foreground entry after '+{10:'refusal',19:'retry',27:'rollback'}[index],function=function,version=versions[function],metric='calls',value=expected,detail='TGID='+tgid+'; exact native output; published version selected')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='named publication load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; evidence='+str(log))
assert len(named)==27 and all(named.count(f)==(3 if f=='__x64_sys_getcpu'else 4)for f in functions)
unmatched=[]
for log in(raw/'compiled/session-0').glob('candidate*.verifier.gz'):
 if log.with_name(log.name.replace('.verifier.gz','.exports.csv.gz')).exists():continue
 text=gzip.decompress(log.read_bytes()).decode()
 if "('__x64_sys_umask') is safe"not in text:continue
 loads=table(log.with_name(log.name.replace('.verifier.gz','.load-attempts.csv.gz')));assert len(loads)==1 and loads[0]['load_rc']=='0'and int(loads[0]['program_fd'])>=0
 m=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert m;unmatched.append(log)
 add(kind='wrong export object',function='__x64_sys_umask',metric='verified_instructions',value=m[1],detail='valid umask object verifies; requested getcpu export absent; EPROTOTYPE after load; evidence='+str(log))
assert len(unmatched)==1
bad=value(r/'incomplete-functions.json.gz');original={v['function']:v for v in value(r/'functions.json.gz')};offered={v['function']:v for v in bad};assert set(offered)==functions
for function in functions:
 expected=dict(original[function])
 if function=='__x64_sys_getcpu':expected.update({k:original['__x64_sys_umask'][k]for k in ['object','fields']})
 assert offered[function]==expected

previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 batch; evidence='+str(previous))
for key,num in [('KVM_boots',2),('native_comparisons',11),('named_publication_loads',27),('all_verified_object_loads',28),('unpublished_ids_reclaimed_while_old_groups_run',6),('source_entries_reused',7),('new_source_guests',0),('tracked_program_ids_reclaimed',27),('third_version_ids_reclaimed_while_old_groups_run',7),('checked_exchange_pairs',total_pairs),('overlapping_call_intervals',total_overlap),('compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='matching L1#6 native/compiled pair; source admission belongs to the preceding run; no new function-name or whole-image coverage claim')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=2,native_comparisons=11,exchange_pairs=total_pairs,compiled_entries=sum(int(v['calls'])for v in counts),third_version_reclaimed_before_old_groups_finish=7,tracked_program_ids_reclaimed=27,unpublished_reclaimed_before_retry=6)))
