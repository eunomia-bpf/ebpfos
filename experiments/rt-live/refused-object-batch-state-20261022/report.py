#!/usr/bin/env python3
"""Check complete callback-batch refusal, preserved bindings, valid retry and rollback."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-refused-object-batch-state-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'retry'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};changed={'__x64_sys_getresuid','__x64_sys_getgroups'}
source=value(r/'source-input.json.gz');assert source['borrowed_entries']==12 and source['new_entries']==2 and source['added_exports']==0 and source['refreshed_exports']==2
assert len(value(r/'fresh-functions.json.gz'))==2
summary=value(r/'matched-source-pipeline/summary.json.gz');assert summary['selected']==2 and summary['compiled']==2 and summary['admitted']==2
verified=value(r/'matched-source-pipeline/verified.json.gz');assert len(verified)==2 and len(list((r/'matched-source-pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in verified:
 assert item['ready'] and item['component_closure'] and item['verdict']['rc']==0
 assert item['verdict']['own_body_verdict']=='admitted' and item['verdict']['global_root_verified'] and item['verdict']['stock_verifier_attempted']
 for metric in ['load_instructions','global_functions']:add(kind='fresh source admission',function=item['function'],metric=metric,value=item['verdict'][metric],detail='two null-device callbacks freshly compiled from Linux source and verified in KVM; common object operations, not task entries')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions|{'read_null','write_null'}
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==18
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];position=value(r/'positions.json.gz');assert len(reply)==len(position)==36 and set(position.values())==set(range(len(reply)))and all(v['errno']==0 for v in reply)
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
ids_by={};total_pairs=0;total_overlap=0;null_operations=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','groups-race',512,['original history 1','replacement history 3']),('foreground-after','retained-race',512,['new current history 1','new current history 1']),('object-first','object-first',256,['common object 1','common object 1']),('object-refused','object-refused',256,['common object 1 after refusal','common object 1 after refusal']),('object-retried','object-retried',256,['read version 3/write version 2','read version 3/write version 2']),('object-restored','object-restored',256,['common object 1','common object 1'])]:
  ids=table(raw/arm/(prefix+'-ids.csv.gz'));ids_by[(arm,mode)]=ids
  assert len(ids)==2 and [v['group']for v in ids]==['0','1']and len({v['pid']for v in ids})==2 and all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in ids)
  output=table(raw/arm/(mode+'.csv.gz'));assert len(output)==2
  for group,v in enumerate(output):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']==str(rounds)and v['cpu_queries']==str(2*rounds+15)and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'
  nulls=table(raw/arm/(prefix+'-null.csv.gz'));assert len(nulls)==2
  assert len({(v['shared_fd'],v['device'],v['inode'])for v in nulls})==1
  for group,v in enumerate(nulls):
   assert v['group']==str(group)and v['reads']==v['writes']==str(6*rounds+6)and v['errors']=='0'
   null_operations+=int(v['reads'])+int(v['writes'])
   add(kind=mode+' shared null descriptor',arm=arm,group=group,version=versions[group],metric='reads_and_writes',value=int(v['reads'])+int(v['writes']),detail='two workers inherit the same open file description; valid/protected buffers and zero lengths preserve buffer bytes and null-device seek results; fd='+v['shared_fd']+'; device='+v['device']+'; inode='+v['inode'])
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
assert total_pairs==20480
child_ids={}
for arm in ['native','compiled']:
 records=table(raw/arm/'live-forks.csv.gz');child_ids[arm]=records;assert len(records)==2 and len({v['pid']for v in records})==2
 forked=table(raw/arm/'live-forked-progress.csv.gz')[0];republished=table(raw/arm/'live-republished-progress.csv.gz')[0];done=table(raw/arm/'live-children-done-progress.csv.gz')[0]
 for group,v in enumerate(records):
  parent=ids_by[(arm,'live')][group]
  assert v['group']==str(group)and v['parent']==v['pgrp']==parent['pid']and v['pid']!=parent['pid']and v['rounds']=='512'and v['files']=='513'and v['cpu_queries']=='527'and v['wait_status']==v['errors']=='0'
  assert v['null_reads']==v['null_writes']=='1539'
  null_operations+=int(v['null_reads'])+int(v['null_writes'])
  closed,executed,ready,begin,end=[int(v[k])for k in ['descriptors_closed_ns','exec_ns','ready_ns','begin_ns','end_ns']]
  assert int(parent['begin_ns'])<closed<executed<ready<=int(forked['begin_ns'])and int(republished['end_ns'])<begin<end<=int(done['begin_ns'])<int(parent['end_ns'])
  for key in ['descriptors_closed_ns','exec_ns','ready_ns','begin_ns','end_ns']:add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='same PID and process group across exec; control mapping reopened and its descriptor closed before selected calls')
  add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric='exec_to_control_mapping_ns',value=executed-closed,detail='elapsed after descriptor closure through exec, static program startup and control mapping; excludes later component calls')
  for key in ['checks','files','cpu_queries','rounds','null_reads','null_writes']:add(kind='executed child private state',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='child PID='+v['pid']+'; parent/PGRP='+parent['pid']+'; descriptors 3+ closed before exec; saved GID becomes effective GID across exec; inherited calls run without handoff environment; private UID/GID/groups/personality/umask and file effects checked after observers detach; selected owner record never reused')
 for mode,prefix in [('live','live-race'),('foreground','groups-race'),('foreground-after','retained-race')]:
  uids=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(uids)==2
  for group,v in enumerate(uids):assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
  records=table(raw/arm/(prefix+'-groups.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   expected=[4001,4001,4003,4294967295]if group==0 else [5001,5002,5002,5004]
   assert v['group']==str(group)and v['count']==str(3+group)and [int(v['gid_'+str(i)])for i in range(4)]==expected and v['errors']=='0'
  assert records==table(raw/('compiled'if arm=='native'else'native')/(prefix+'-groups.csv.gz'))
for group in [0,1]:
 for key in ['checks','files','cpu_queries','rounds','null_reads','null_writes','wait_status','errors']:assert child_ids['native'][group][key]==child_ids['compiled'][group][key]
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
 for function,expected in [('__x64_sys_getcpu',15),('__x64_sys_getgid',2),('__x64_sys_getegid',2),('__x64_sys_getuid',2),('__x64_sys_geteuid',2),('__x64_sys_getresuid',1),('__x64_sys_getresgid',1),('__x64_sys_getgroups',6),('__x64_sys_personality',1),('__x64_sys_umask',1)]:
  selected=[v for v in per_pid if v['function']==function and v['tgid']==child['pid']];assert {v['version']for v in selected}=={str(group+1)};calls=sum(int(v['calls'])for v in selected);assert calls==expected,(group,function,calls,expected)
  add(kind='post-exec inherited entries',group=group,function=function,version=group+1,metric='calls',value=calls,detail='TGID='+child['pid']+'; inherited selected version used after exec without view handoff or reselecting; parent loader/history references already retired; no reselection by child; later private work intentionally unobserved')
named=[]
for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='verified named load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; Linux source objects verified again, from twelve existing process-state exports; evidence='+str(log))
assert len(named)==40 and all(named.count(n)==(5 if n in changed else 3)for n in functions)
assert null_operations==504168
add(kind='summary',metric='null_operations_both_guests',value=null_operations,detail='six calls per check; two checks per parent round plus start/end; child checks after exec and each private round; common callbacks execute only while published')
for label in ['object-directory','objects']:
 assert at(label)['children_drained']and at(label)['wait_status']==0
initial=[json.loads(v)for v in gzip.decompress((r/'matched/compiled/object-session.jsonl.gz').read_bytes()).splitlines()]
assert initial[4]['errno']==-125 and initial[4]['bindings']==initial[1]['bindings']
item=next(v for v in initial[4]['functions']if v['function']=='write_null');assert item['errno']==-22 and item['stage']=='program_load'
add(kind='retained initial diagnostic rejection',function='write_null',metric='errno',value=-22,detail='unused scalar arguments lost caller initialization in diagnostic code generation; stock verifier rejects R1 not scalar before publication; fixture now uses all four arguments; no initial fixture admission credit')
object_reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/object-session.jsonl.gz').read_bytes()).splitlines()]
assert len(object_reply)==15 and all(v['errno']==(-125 if i==4 else 0)for i,v in enumerate(object_reply))
null_functions={'read_null','write_null'}
assert object_reply[0]['bindings']==object_reply[14]['bindings']==[]
for index,versions in [(1,{'read_null':1,'write_null':1}),(4,{'read_null':1,'write_null':1}),(7,{'read_null':3,'write_null':2}),(10,{'read_null':1,'write_null':1})]:
 entry=object_reply[index];assert set(entry['active'])==null_functions and not entry['partial']and not entry['recovery_pending']
 assert {v['function']:v['candidate']for v in entry['bindings']}==versions
 if index in [1,7]:assert all(v['applied']and v['stage']=='current_image_verified'for v in entry['functions'])
assert object_reply[4]['bindings']==object_reply[10]['bindings']==object_reply[1]['bindings']and object_reply[13]['bindings']==[]
refused=object_reply[4];assert refused['errno']==-125 and all(not v['applied']for v in refused['functions'])
for entry in refused['functions']:
 if entry['function']=='read_null':assert entry['errno']==-125 and entry['candidate']==2 and entry['reason']=='component_incomplete'
 else:assert entry['function']=='write_null'and entry['errno']==-91 and entry['stage']=='cold_link'
 add(kind='complete callback batch refusal',function=entry['function'],metric='errno',value=entry['errno'],detail='one good cold member retained without publication; incompatible verified entry refused; all previously selected bindings and recovery state unchanged')
for label in ['native','correct','negative']:
 types=table(r/('type-'+label+'.csv.gz'));assert len(types)==1;entry=types[0]
 assert entry['function']=='write_null'and entry['parameters']=='4'and entry['return_bits']==('32'if label=='negative'else'64')and entry['return_signed']==('0'if label=='negative'else'1')
 for metric in ['return_bits','return_signed','parameters']:add(kind='callback entry BTF',function='write_null',version=label,metric=metric,value=entry[metric],detail='actual native/correct/diagnostic BTF; diagnostic scalar parameter types also differ; no claim of an isolated return-only refusal or Linux source admission for fixture')
assert all(v['children_drained']and v['wait_status']==0 for v in object_reply if v['op']=='exec')
for arm in ['native','compiled']:
 before=table(raw/arm/'live-before-progress.csv.gz')[0];later=table(raw/arm/'live-forked-progress.csv.gz')[0]
 previous_round=int(before['rounds_after']);previous_ns=int(before['end_ns'])
 for stage in ['first','refused','retried','restored']:
  marker=table(raw/arm/('live-objects-'+stage+'-progress.csv.gz'))[0]
  assert marker['errors']=='0'and int(marker['rounds_before'])>=previous_round and int(marker['rounds_after'])>=int(marker['rounds_before'])+16
  assert previous_ns<int(marker['begin_ns'])<int(marker['end_ns'])<int(later['begin_ns'])
  previous_round=int(marker['rounds_after']);previous_ns=int(marker['end_ns'])
  for metric in ['rounds_before','rounds_after','begin_ns','end_ns']:add(kind='common object boundary '+stage,arm=arm,metric=metric,value=marker[metric],detail='original process groups continue during common callback publication, replacement and rollback')
object_counts=table(raw/'compiled/objects/call-counts.csv.gz');object_pids=table(raw/'compiled/objects/call-counts-pid.csv.gz')
attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==5 and all(v['rc']=='0'for v in attachments)
assert {(v['function'],v['version'])for v in attachments}=={('read_null','1'),('read_null','2'),('read_null','3'),('write_null','1'),('write_null','2')}and len({v['slot']for v in attachments})==5
for entry in attachments:add(kind='common callback observer',function=entry['function'],version=entry['version'],metric='counter_index',value=entry['slot'],detail='five distinct counters include one unselected good cold callback; no change to ordinary call bindings')
for mode in ['object-first','object-refused','object-retried','object-restored']:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  for function in sorted(null_functions):
   version=(3 if function=='read_null'else 2)if mode=='object-retried'else 1
   selected=[v for v in object_pids if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)}
   count=sum(int(v['calls'])for v in selected);assert count==1542,(mode,group,function,count)
   add(kind=mode+' callback entries',group=group,function=function,version=version,metric='calls',value=count,detail='TGID='+tgid+'; actual null-device operations; restored stage uses original compiled callbacks, confirmed by distinct observer counters')
for group in [0,1]:
 tgid=ids_by[('compiled','live')][group]['pid']
 for function in sorted(null_functions):
  selected=[v for v in object_pids if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}==({'1','3'}if function=='read_null'else{'1','2'})
  for version in ([1,3]if function=='read_null'else[1,2]):
   count=sum(int(v['calls'])for v in selected if v['version']==str(version));assert count>0
   add(kind='running group common callback entries',group=group,function=function,version=version,metric='calls',value=count,detail='TGID='+tgid+'; group keeps task-entry version '+str(group+1)+' while both groups use the currently published common object operations')
for function in sorted(null_functions):
 for version in ([1,2,3]if function=='read_null'else[1,2]):add(kind='common callback entries',function=function,version=version,metric='calls',value=sum(int(v['calls'])for v in object_counts if v['function']==function and v['version']==str(version)),detail='distinct counters confirm preserved bindings after refusal, asymmetric copy numbers on valid retry and exact rollback')
object_named=[]
for path in(raw/'compiled/objects').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&null_functions;assert len(names)==1;function=next(iter(names));object_named.append(function)
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='verified common callback load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier limit; evidence='+str(log))
assert len(object_named)==6 and all(object_named.count(n)==3 for n in null_functions)
assert not any(v['function']=='read_null'and v['version']=='2'for v in object_pids)
assert sum(int(v['calls'])for v in object_counts if v['function']=='read_null'and v['version']=='2')==0
add(kind='unpublished good cold callback',function='read_null',version=2,metric='calls',value=0,detail='accepted during refused complete batch, retained cold, never selected; valid retry compiles/selects copy 3')
for metric,count in [('verified_callback_loads_including_negative',6),('verified_Linux_source_callback_loads',5),('verified_negative_fixture_loads',1),('selected_callback_loads',4),('verified_loads_including_negative',46),('observed_common_callback_entries',sum(int(v['calls'])for v in object_counts))]:add(kind='summary',metric=metric,value=count,detail='common operations shared by both process views; task-entry selection remains restricted to actual syscall exports')

previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 run; evidence='+str(previous))
for key,num in [('KVM_boots',5),('native_comparisons',18),('source_entries_reused',12),('freshly_compiled_existing_exports',2),('new_source_guests',1),('verified_named_loads',40),('original_ids_retained_without_loader_history_observer',24),('newer_ids_reclaimed_while_original_groups_run',16),('tracked_program_ids_reclaimed',40),('checked_exchange_pairs',total_pairs),('forked_private_files_both_guests',2052),('overlapping_call_intervals',total_overlap),('observed_compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='matching L1#6 native/compiled pair; children close inherited descriptors and keep selected versions across exec; no new Linux source coverage or general inheritance proof; private work follows explicit observer detach')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=5,native_comparisons=18,exchange_pairs=total_pairs,observed_compiled_entries=sum(int(v['calls'])for v in counts),forked_private_files=2052,null_operations=null_operations,observed_callback_entries=sum(int(v['calls'])for v in object_counts),all_program_ids_reclaimed=40)))
