#!/usr/bin/env python3
"""Separate source admission, callable entries and matched-image execution."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-cpu-state-batch-process-benefit-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'}
for phase,selected,compiled,emitted in [('explicit-btf-pipeline',5,4,4),('source-pipeline',7,6,4),('matched-source-pipeline',7,7,7)]:
 summary=value(r/phase/'summary.json.gz');assert summary==dict(selected=selected,compiled=compiled,admitted=compiled)
 prepared=value(r/phase/'prepared.json.gz');assert len(prepared)==selected and sum(v['status']=='emitted'for v in prepared)==emitted
 verified=value(r/phase/'verified.json.gz');assert len(verified)==selected
 for v in verified:
  verdict=v['verdict'];admitted=v['ready']
  if admitted:assert verdict['rc']==0 and verdict['global_root_verified']and verdict['admitted']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'
  else:assert v['function']=='__x64_sys_getcpu'and v['stage']=='native-boundary'and verdict['own_body_verdict']=='not_compiled'and not verdict.get('stock_verifier_attempted',False)and 'image is missing declared parameter DECL_TAG'in v['diagnostic']
  add(kind='source admission',run=phase,function=v['function'],metric='own_body_admitted',value=int(admitted),detail='actual verifier attempt='+str(verdict.get('stock_verifier_attempted',False))+'; stage='+v['stage']+'; evidence='+str(r/phase/'verified.json.gz'))
  if admitted:
   for key in ['load_instructions','global_functions']:add(kind='source admission',run=phase,function=v['function'],metric=key,value=verdict[key])
 for v in prepared:
  add(kind='source publication preparation',run=phase,function=v['function'],metric='callable_entry_emitted',value=int(v['status']=='emitted'),detail='status='+v['status']+'; stage='+str(v.get('stage',''))+'; reason='+str(v.get('reason','')).split('\n')[0])
  if phase=='source-pipeline'and v['function']in ['__x64_sys_getgid','__x64_sys_getegid']:assert v['status']=='native'and v['stage']=='emit'and v['reason']=='emit: missing_source_or_native_entry'
 serials=list((r/phase/'verify/kvm').glob('*.serial.gz'));assert len(serials)==1
 command=value(r/(phase+'-command.json.gz'))['argv'];add(kind='source image',run=phase,metric='image',value=command[command.index('--image')+1],detail='actual source-run argument; assets referenced in place')
 add(kind='source admission',run=phase,metric='selected',value=selected);add(kind='source admission',run=phase,metric='admitted',value=compiled)
raw=r/'matched';plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==5
replies=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(replies)==14 and all(v['errno']==0 for v in replies)
before,first,execution,second,replacement_execution,shared_execution,race_execution,held,rollback,restored_execution,restored,empty,retired,final=replies
assert before['bindings']==[]and before['history_depth']==0
for version,reply in [(1,first),(2,second)]:
 assert reply['op']=='link'and not reply['partial']and reply['history_depth']==version and {v['function']for v in reply['bindings']}==functions and all(v['version']==version for v in reply['bindings'])
 assert all(v['applied']and v['stage']=='current_image_verified'and v['errno']==0 for v in reply['functions'])
for reply in [execution,replacement_execution,shared_execution,race_execution,restored_execution]:assert reply['op']=='exec'and reply['children_drained']and reply['wait_status']==0 and reply['differential']['equal']
assert held['bindings']==second['bindings']and held['history_depth']==2
assert rollback['bindings']==restored['bindings']==first['bindings']and rollback['history_depth']==restored['history_depth']==1
assert empty['bindings']==[]and empty['history_depth']==0
assert retired['op']=='retire'and {v['candidate']for v in retired['retired']}==set(range(14))
assert len(final['programs'])==14 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
assert len(held['programs'])==14 and all(v['resident']and v['lookup_errno']==0 for v in held['programs'])
for reply in [shared_execution,race_execution]:assert reply['inherited_views']==[dict(history=1,bindings=first['bindings']),dict(history=2,bindings=second['bindings'])]
native_priority=table(raw/'native/priority.csv.gz');assert len(native_priority)==64
for name in ['priority','priority-replacement','priority-restored']:assert table(raw/'compiled'/(name+'.csv.gz'))==native_priority
native_shared=table(raw/'native/shared-fs.csv.gz');assert table(raw/'compiled/shared-fs.csv.gz')==native_shared and len(native_shared)==2
native_race=table(raw/'native/shared-race.csv.gz');assert table(raw/'compiled/shared-race.csv.gz')==native_race and len(native_race)==2
for group,v in enumerate(native_race):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']=='512'and v['cpu_queries']=='1039'and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 ids=table(raw/arm/'shared-race-ids.csv.gz');assert len(ids)==2 and [v['group']for v in ids]==['0','1']and len({v['pid']for v in ids})==2
 assert all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in ids)
 histories=table(raw/arm/'shared-race-history.csv.gz');assert len(histories)==512;orders=[0,0];overlap=0
 for index,v in enumerate(histories):
  h={k:int(x)for k,x in v.items()};initial=(3*index)&511;written=[(initial+1)&511,(initial+2)&511];assert h['round']==index and h['initial']==initial and [h['written_0'],h['written_1']]==written
  zero=h['previous_0']==initial and h['previous_1']==written[0];one=h['previous_1']==initial and h['previous_0']==written[1];assert zero!=one and h['final_mask']==written[1 if zero else 0];orders[0 if zero else 1]+=1
  assert h['begin_0']<=h['end_0']and h['begin_1']<=h['end_1'];overlap+=min(h['end_0'],h['end_1'])>max(h['begin_0'],h['begin_1'])
 assert overlap>0 and all(orders)
 for group,count in enumerate(orders):add(kind='shared fs and private credentials',arm=arm,group=group,metric='first_exchange_histories',value=count,detail='two process groups on CPU0/1; high mask bits clipped; returned values permit one atomic exchange order')
 for key,num in [('checked_exchange_pairs',512),('final_file_modes_and_group_owners',1024),('cpu_output_queries',2078),('state_checks',sum(int(v['state_checks'])for v in native_race)),('overlapping_call_intervals',overlap)]:add(kind='shared fs and private credentials',arm=arm,metric=key,value=num,detail='private real/effective GIDs 1001/2001 and 1002/2002 changed and restored; personality remains private; shared umask consumed through real files; CPU output includes NULL, aliases, ignored cache, read-only, unmapped and crossing-page faults; syscall brackets do not prove simultaneous BPF instructions')
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions and {v['version']for v in counts}=={'1','2'}
for function in sorted(functions):
 for version in ['1','2']:
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);assert calls>0;add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed; observed run only; no per-call price')
ids=table(raw/'compiled/shared-race-ids.csv.gz');per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for group in [0,1]:
 for function,expected in [('__x64_sys_getcpu',1039),('__x64_sys_getgid',2052),('__x64_sys_getegid',2052),('__x64_sys_personality',1027),('__x64_sys_umask',1025 if group==0 else 512)]:
  selected=[v for v in per_pid if v['function']==function and v['tgid']==ids[group]['pid']];assert {v['version']for v in selected}=={str(group+1)};calls=sum(int(v['calls'])for v in selected);assert calls==expected
  add(kind='process version entries',group=group,function=function,version=group+1,metric='calls',value=calls,detail='TGID='+ids[group]['pid']+'; only assigned compiled version reached; private GID and CPU values and shared fs effects checked inside callers')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=table(path);names={v['function']for v in exports}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='named publication load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; evidence='+str(log))
assert len(named)==14 and all(named.count(v)==2 for v in functions)
previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for row in old:
 if row['kind']=='current per-process benefit'and row['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',run=row['run'],metric=row['metric'],value=row['value'],low=row['low'],high=row['high'],detail='previous L1#7 result; faster uniform compiled baseline; 32 matched blocks; not rerun or combined with this L1#6 batch; evidence='+str(previous))
for key,num in [('KVM_boots',5),('source_verification_boots',3),('native_comparisons',5),('matched_source_entries_admitted_and_published',7),('named_publication_loads',14),('tracked_program_ids_reclaimed',14)]:add(kind='summary',metric=key,value=num,detail='two L1#7 source attempts retained; matching L1#6 source boot and separate native/compiled pair; no whole-image or new function-name coverage claim')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(boots=5,native_comparisons=5,source_entries=7,all_program_ids_reclaimed=14,compiled_entries=sum(int(v['calls'])for v in counts))))
