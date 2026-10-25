#!/usr/bin/env python3
"""Check verified incompatible return types cannot replace active shared-state versions."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-rejected-return-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'matched'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};changed={'__x64_sys_getresuid','__x64_sys_getgroups'}
source=value(r/'source-input.json.gz');assert source['prepared_here']is False and source['entries']==12
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
build=value(r/'negative-build.json.gz');assert len(build)==3 and all(v['rc']==0 for v in build)and any('-passes=ebpfos-component-elf,verify'in v['argv']for v in build)
for label,bits,signed in [('native',64,1),('negative',32,0),('correct',64,1)]:
 records=table(r/('type-'+label+'.csv.gz'));assert records==[dict(object=label,function='__x64_sys_getgroups',return_bits=str(bits),return_signed=str(signed),parameters='1')]
 add(kind='BTF entry contract',function='__x64_sys_getgroups',metric=label+'_return_bits',value=bits,detail='signed='+str(signed)+'; one parameter; actual ELF/native BTF via libbpf; negative fixture only, never selected through a native entry')
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==8
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];position=value(r/'positions.json.gz');assert len(reply)==len(position)==29 and set(position.values())==set(range(len(reply)))
def at(label):return reply[position[label]]
assert all(v['errno']==(-125 if i==position['refused']else 0)for i,v in enumerate(reply))
assert at('empty')['bindings']==[]and at('empty')['history_depth']==0
for version,label in [(1,'first'),(2,'second')]:
 v=at(label);assert v['op']=='link'and not v['partial']and v['history_depth']==version and {t['function']for t in v['bindings']}==functions and all(t['version']==version for t in v['bindings'])
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])
refused=at('refused');assert refused['bindings']==at('second')['bindings']and refused['history_depth']==2 and refused['partial']is False
assert {v['function']for v in refused['functions']}==changed and all(v['applied']is False for v in refused['functions'])
for receipt in refused['functions']:
 wrong=receipt['function']=='__x64_sys_getgroups';assert receipt['errno']==(-91 if wrong else -125)and receipt['stage']==('cold_link'if wrong else 'current_image_verified')and receipt['reason']==('entry_check'if wrong else 'component_incomplete')
 add(kind='rejected return batch',function=receipt['function'],metric='errno',value=receipt['errno'],detail='correct symbol present; stock load completed; stage='+receipt['stage']+'; reason='+receipt['reason']+'; complete transaction keeps bindings and history')
assert at('preserved')['bindings']==at('second')['bindings']and at('preserved')['history_depth']==2 and len(at('preserved')['programs'])==25
assert {v['candidate']for v in at('retire-cold')['retired']}=={24}
assert at('cold-gone')['bindings']==at('second')['bindings']and at('cold-gone')['history_depth']==2 and next(v for v in at('cold-gone')['programs']if v['candidate']==24)['lookup_errno']==-2
v=at('replaced');assert v['op']=='link'and v['history_depth']==3 and {t['function']for t in v['bindings']}==functions and not v['partial']
assert {t['function']for t in v['functions']}==changed and all(t['applied']and t['errno']==0 for t in v['functions'])
for t in v['bindings']:assert t['version']==(4 if t['function']=='__x64_sys_getresuid'else 3 if t['function']=='__x64_sys_getgroups'else 2)
replacement={v['function']:v['version']for v in at('replaced')['bindings']}
spawn=at('background');assert spawn['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=2,bindings=at('second')['bindings'])]
assert at('foreground')['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=3,bindings=at('replaced')['bindings'])]
assert at('foreground-after')['inherited_views']==[dict(history=2,bindings=at('second')['bindings'])]*2
for label in ['foreground','foreground-after']:
 v=at(label);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
tags=['before','refused','cold-retired','published','restored']
for tag in tags:
 v=at('snapshot-'+tag);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
 v=at('running-'+tag);assert v['running']and v['pid']==spawn['pid']
assert at('restore')['bindings']==at('second')['bindings']and at('restore')['history_depth']==2
assert {v['candidate']for v in at('retire-replacement')['retired']}=={25,26}
held=at('replacement-gone');assert held['bindings']==at('second')['bindings']and held['history_depth']==2 and len(held['programs'])==27
for t in held['programs']:assert t['resident']==(t['candidate']<24)and t['lookup_errno']==(0 if t['candidate']<24 else -2)
assert at('joined')['children_drained']and at('joined')['wait_status']==0 and at('joined')['pid']==spawn['pid']
assert at('restore-first')['bindings']==at('first')['bindings']and at('restore-first')['history_depth']==1
assert at('restore-empty')['bindings']==[]and at('restore-empty')['history_depth']==0
assert {v['candidate']for v in at('retire-all')['retired']}==set(range(24))
final=at('final');assert len(final['programs'])==27 and len({v['program_id']for v in final['programs']})==27 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
for mode in ['live','foreground','foreground-after']:assert table(raw/'compiled'/(mode+'.csv.gz'))==table(raw/'native'/(mode+'.csv.gz'))
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','groups-race',512,['original history 1','replacement history 3']),('foreground-after','retained-race',512,['restored history 2','restored history 2'])]:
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
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket incompatible-return refusal, unpublished candidate reclamation, correct retry and rollback; original groups continue without being parked')
assert total_pairs==18432
for arm in ['native','compiled']:
 for mode,prefix in [('live','live-race'),('foreground','groups-race'),('foreground-after','retained-race')]:
  uids=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(uids)==2
  for group,v in enumerate(uids):assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
  records=table(raw/arm/(prefix+'-groups.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   expected=[4001,4001,4003,4294967295]if group==0 else [5001,5002,5002,5004]
   assert v['group']==str(group)and v['count']==str(3+group)and [int(v['gid_'+str(i)])for i in range(4)]==expected and v['errors']=='0'
   add(kind=mode+' supplementary groups',arm=arm,group=group,metric='checked_group_count',value=v['count'],detail='actual sorted duplicates preserved; UIDs 3001/3002; original groups and credentials restored; source identity retained through refused publication')
  assert records==table(raw/('compiled'if arm=='native'else'native')/(prefix+'-groups.csv.gz'))
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions
for function in sorted(functions):
 for version in sorted({v['version']for v in counts if v['function']==function}):
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zeros; complete twelve-function versions remain observed until final reclamation')
cold=[v for v in counts if v['function']=='__x64_sys_getresuid'and v['version']=='3'];assert cold and sum(int(v['calls'])for v in cold)==0
add(kind='unpublished member',function='__x64_sys_getresuid',version=3,metric='calls',value=0,detail='verified before the incompatible return member; no entry selected; reclaimed before correct retry')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds,versions in [('live',8192,[{n:1 for n in functions},{n:2 for n in functions}]),('foreground',512,[{n:1 for n in functions},replacement]),('foreground-after',512,[{n:2 for n in functions},{n:2 for n in functions}])]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  expected_counts=[('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds),('__x64_sys_getuid',4*rounds+6),('__x64_sys_geteuid',4*rounds+6),('__x64_sys_getresuid',2*rounds+12),('__x64_sys_getresgid',2*rounds+12),('__x64_sys_getgroups',6*(2*rounds+2)+9)]
  for function,expected in expected_counts:
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];version=versions[group][function];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert calls==expected,(mode,group,function,calls,expected)
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; exact full-workload entry count and assigned version; original groups never reach retry or unpublished versions')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 loads=table(log.with_name(log.name.replace('.verifier.gz','.load-attempts.csv.gz')));assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0
 add(kind='verified named load',function=function,metric='verified_instructions',value=m[1],detail='includes one synthetic wrong-return diagnostic; every symbol exists and every object loads; unchanged verifier limit; evidence='+str(log))
assert len(named)==28 and all(named.count(n)==2 for n in functions-changed)and all(named.count(n)==4 for n in changed)
original={v['function']:v for v in value(r/'functions.json.gz')};bad={v['function']:v for v in value(r/'incompatible-functions.json.gz')};assert set(bad)==changed and bad['__x64_sys_getresuid']==original['__x64_sys_getresuid']and bad['__x64_sys_getgroups']['object'].endswith('/wrong.o')
previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 run; evidence='+str(previous))
for key,num in [('KVM_boots',2),('native_comparisons',8),('source_entries_reused',12),('new_source_guests',0),('verified_named_loads_including_negative_fixture',28),('tracked_program_ids_reclaimed',27),('checked_exchange_pairs',total_pairs),('overlapping_call_intervals',total_overlap),('compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='matching L1#6 native/compiled pair; one negative synthetic return-type fixture never selected; no new Linux source coverage or general layout-compatibility proof')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=2,native_comparisons=8,exchange_pairs=total_pairs,compiled_entries=sum(int(v['calls'])for v in counts),all_tracked_program_ids_reclaimed=27,verified_loads_including_negative=28)))
