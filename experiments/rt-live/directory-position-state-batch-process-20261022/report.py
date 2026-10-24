#!/usr/bin/env python3
"""Check directory position through mixed verified callback batches."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-directory-position-state-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'matched'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};changed={'__x64_sys_getresuid','__x64_sys_getgroups'}
source=value(r/'source-input.json.gz');assert source['borrowed_entries']==12 and source['new_entries']==10 and source['added_exports']==1 and source['refreshed_exports']==9
assert len(value(r/'fresh-functions.json.gz'))==10
summary=value(r/'matched-source-pipeline/summary.json.gz');assert summary['selected']==10 and summary['compiled']==10 and summary['admitted']==10
verified=value(r/'matched-source-pipeline/verified.json.gz');assert len(verified)==10 and len(list((r/'matched-source-pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in verified:
 assert item['ready'] and item['component_closure'] and item['verdict']['rc']==0
 assert item['verdict']['own_body_verdict']=='admitted' and item['verdict']['global_root_verified'] and item['verdict']['stock_verifier_attempted']
 for metric in ['load_instructions','global_functions']:add(kind='fresh source admission',function=item['function'],metric=metric,value=item['verdict'][metric],detail='ten file/device callbacks freshly compiled from Linux source and verified in KVM; common object operations, not task entries')
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',item['verdict']['verifier_log']);assert processed
 add(kind='fresh source admission',function=item['function'],metric='verifier_processed_instructions',value=processed[-1],detail='actual final verifier summary; emitted load_instructions is recorded separately; unchanged limit 1000000')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions|{'read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync','simple_statfs','generic_llseek_cookie'}
actor_fields=list(csv.DictReader(gzip.decompress((r/'pipe-to-null-fields.tsv.gz').read_bytes()).decode().splitlines(),delimiter='\t'))
add(kind='splice descriptor access',function='pipe_to_null',metric='write_field_declarations',value=len(actor_fields),detail='callback reads the typed splice descriptor; no field stores or write authority declarations; actual source admission and runtime binding checked')
for entry in actor_fields:add(kind='declared splice descriptor access',function='pipe_to_null',metric='byte_span',value=entry['offset'],detail='size='+entry['size']+'; BTF type ID='+entry['btf_id']+'; actual runtime load uses these scoped field declarations')
seek_fields=list(csv.DictReader(gzip.decompress((r/'null-lseek-fields.tsv.gz').read_bytes()).decode().splitlines(),delimiter='\t'))
assert seek_fields and {v['function']for v in seek_fields}=={'null_lseek'}
for entry in seek_fields:add(kind='declared file-position access',function='null_lseek',metric='byte_span',value=entry['offset'],detail='size='+entry['size']+'; BTF type ID='+entry['btf_id']+'; scoped field authority declarations supplied to actual runtime load')

stats_fields=list(csv.DictReader(gzip.decompress((r/'pipe-statistics-fields.tsv.gz').read_bytes()).decode().splitlines(),delimiter='\t'))
assert stats_fields and {v['function']for v in stats_fields}=={'simple_statfs'}
for entry in stats_fields:add(kind='declared statistics output access',function='simple_statfs',metric='byte_span',value=entry['offset'],detail='size='+entry['size']+'; BTF type ID='+entry['btf_id']+'; actual callback output fields supplied to verifier authority')
position_fields=list(csv.DictReader(gzip.decompress((r/'directory-position-fields.tsv.gz').read_bytes()).decode().splitlines(),delimiter='\t'))
assert position_fields and {v['function']for v in position_fields}=={'generic_llseek_cookie'}
for entry in position_fields:add(kind='declared directory position access',function='generic_llseek_cookie',metric='byte_span',value=entry['offset'],detail='size='+entry['size']+'; BTF type ID='+entry['btf_id']+'; scoped scalar file-position stores admitted and used by actual directory callback')
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==28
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
ids_by={};total_pairs=0;total_overlap=0;null_operations=0;vector_operations=0;splice_operations=0;random_seeks=0;full_writes=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','groups-race',512,['original history 1','replacement history 3']),('foreground-after','retained-race',512,['new current history 1','new current history 1']),('object-first','object-first',256,['common callback copies: first']*2),('object-preloaded','object-preloaded',256,['common callback copies: preloaded']*2),('object-restored','object-restored',256,['common callback copies: restored']*2),('object-refused-write','object-refused-write',256,['common callback copies: refused-write']*2),('object-mixed-write','object-mixed-write',256,['common callback copies: mixed-write']*2),('object-refused-read','object-refused-read',256,['common callback copies: refused-read']*2),('object-mixed-read','object-mixed-read',256,['common callback copies: mixed-read']*2),('object-restored-write','object-restored-write',256,['common callback copies: restored-write']*2),('object-restored-final','object-restored-final',256,['common callback copies: restored-final']*2)]:
  ids=table(raw/arm/(prefix+'-ids.csv.gz'));ids_by[(arm,mode)]=ids
  assert len(ids)==2 and [v['group']for v in ids]==['0','1']and len({v['pid']for v in ids})==2 and all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in ids)
  output=table(raw/arm/(mode+'.csv.gz'));assert len(output)==2
  for group,v in enumerate(output):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']==str(rounds)and v['cpu_queries']==str(2*rounds+15)and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'
  nulls=table(raw/arm/(prefix+'-null.csv.gz'));assert len(nulls)==2
  assert len({(v['shared_fd'],v['device'],v['inode'],v['pipe_inode'],v['random_fd'],v['random_inode'],v['full_fd'],v['full_inode'])for v in nulls})==1
  assert table(raw/arm/(prefix+'-pipe.csv.gz'))==[dict(groups='2',pipe_empty='1',errors='0')]
  for group,v in enumerate(nulls):
   assert v['group']==str(group)and v['reads']==v['writes']==v['vector_reads']==str(6*rounds+6)and v['errors']=='0'and v['splices']==str(2*rounds+2)and v['random_seeks']==v['full_writes']==str(4*rounds+4)
   null_operations+=int(v['reads'])+int(v['writes']);vector_operations+=int(v['vector_reads']);splice_operations+=int(v['splices']);random_seeks+=int(v['random_seeks']);full_writes+=int(v['full_writes'])
   add(kind=mode+' shared full descriptor',arm=arm,group=group,metric='ENOSPC_writes',value=v['full_writes'],detail='valid and protected nonempty buffers both fail with ENOSPC; unchanged buffer bytes; fd='+v['full_fd']+'; inode='+v['full_inode'])
   add(kind=mode+' shared random descriptor',arm=arm,group=group,metric='seeks',value=v['random_seeks'],detail='both workers inherit the same random-device open description; seek set 123 and current 0 both return 0; fd='+v['random_fd']+'; inode='+v['random_inode'])
   add(kind=mode+' shared pipe discard',arm=arm,group=group,metric='splices',value=v['splices'],detail='17-byte write and splice per check; both groups share pipe inode '+v['pipe_inode']+'; pipe checked empty after both finish')
   add(kind=mode+' vectored null reads',arm=arm,group=group,metric='readv_calls',value=v['vector_reads'],detail='valid split buffers, protected split buffers and zero-length first element with protected nonempty tail; return zero with unchanged buffers on same shared open description')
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
assert total_pairs==23040
child_ids={}
for arm in ['native','compiled']:
 records=table(raw/arm/'live-forks.csv.gz');child_ids[arm]=records;assert len(records)==2 and len({v['pid']for v in records})==2
 forked=table(raw/arm/'live-forked-progress.csv.gz')[0];republished=table(raw/arm/'live-republished-progress.csv.gz')[0];done=table(raw/arm/'live-children-done-progress.csv.gz')[0]
 for group,v in enumerate(records):
  parent=ids_by[(arm,'live')][group]
  assert v['group']==str(group)and v['parent']==v['pgrp']==parent['pid']and v['pid']!=parent['pid']and v['rounds']=='512'and v['files']=='513'and v['cpu_queries']=='527'and v['wait_status']==v['errors']=='0'
  assert v['null_reads']==v['null_writes']==v['vector_reads']=='1539'and v['splices']=='513'and v['random_seeks']==v['full_writes']=='1026'
  null_operations+=int(v['null_reads'])+int(v['null_writes']);vector_operations+=int(v['vector_reads']);splice_operations+=int(v['splices']);random_seeks+=int(v['random_seeks']);full_writes+=int(v['full_writes'])
  closed,executed,ready,begin,end=[int(v[k])for k in ['descriptors_closed_ns','exec_ns','ready_ns','begin_ns','end_ns']]
  assert int(parent['begin_ns'])<closed<executed<ready<=int(forked['begin_ns'])and int(republished['end_ns'])<begin<end<=int(done['begin_ns'])<int(parent['end_ns'])
  for key in ['descriptors_closed_ns','exec_ns','ready_ns','begin_ns','end_ns']:add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='same PID and process group across exec; control mapping reopened and its descriptor closed before selected calls')
  add(kind='executed child boundary',arm=arm,group=group,version=group+1,metric='exec_to_control_mapping_ns',value=executed-closed,detail='elapsed after descriptor closure through exec, static program startup and control mapping; excludes later component calls')
  for key in ['checks','files','cpu_queries','rounds','null_reads','null_writes','vector_reads','splices','random_seeks','full_writes']:add(kind='executed child private state',arm=arm,group=group,version=group+1,metric=key,value=v[key],detail='child PID='+v['pid']+'; parent/PGRP='+parent['pid']+'; descriptors 3+ closed before exec; saved GID becomes effective GID across exec; inherited calls run without handoff environment; private UID/GID/groups/personality/umask and file effects checked after observers detach; selected owner record never reused')
 for mode,prefix in [('live','live-race'),('foreground','groups-race'),('foreground-after','retained-race')]:
  uids=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(uids)==2
  for group,v in enumerate(uids):assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
  records=table(raw/arm/(prefix+'-groups.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   expected=[4001,4001,4003,4294967295]if group==0 else [5001,5002,5002,5004]
   assert v['group']==str(group)and v['count']==str(3+group)and [int(v['gid_'+str(i)])for i in range(4)]==expected and v['errors']=='0'
  assert records==table(raw/('compiled'if arm=='native'else'native')/(prefix+'-groups.csv.gz'))
for group in [0,1]:
 for key in ['checks','files','cpu_queries','rounds','null_reads','null_writes','vector_reads','splices','random_seeks','full_writes','wait_status','errors']:assert child_ids['native'][group][key]==child_ids['compiled'][group][key]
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
assert null_operations==565848 and vector_operations==282924 and splice_operations==94308 and random_seeks==188616 and full_writes==188616
file_roundtrips=2*total_pairs+sum(int(v['files'])for children in child_ids.values()for v in children)+len(ids_by)
assert file_roundtrips==48156
for metric,count in [('checked_file_roundtrips_both_guests',file_roundtrips),('checked_sync_syscalls_both_guests',2*file_roundtrips),('checked_file_payload_bytes_both_guests',17*file_roundtrips)]:add(kind='summary',metric=metric,value=count,detail='each file: write 17 bytes, fsync and fdatasync, pread/compare bytes and fstat size 17; file mode, UID and GID still checked; includes worker files, executed children and one final file per parent; no crash durability claim')

add(kind='summary',metric='checked_full_device_ENOSPC_writes_both_guests',value=full_writes,detail='two nonempty writes per check; valid and protected user buffers; correct negative return/errno and unchanged bytes; shared descriptor within parent pairs')
add(kind='summary',metric='checked_random_seeks_both_guests',value=random_seeks,detail='two random-device seeks per check; shared descriptor within parent pairs; executed children open private descriptors')
add(kind='summary',metric='checked_splice_calls_both_guests',value=splice_operations,detail='17 bytes per call; one shared source pipe per parent worker pair; executed children use private pipes; all parent pipes empty after groups finish')
add(kind='summary',metric='checked_splice_bytes_both_guests',value=17*splice_operations)
add(kind='summary',metric='checked_vector_reads_both_guests',value=vector_operations,detail='three nonempty vectors per check; each total length 17, including protected memory and a zero-length first element; callback entry counters checked independently')
add(kind='summary',metric='checked_null_seeks_both_guests',value=null_operations//3,detail='two seek calls per six read/write calls; same shared open description for worker pairs; native and compiled results checked; only published windows use compiled seek callback')
add(kind='summary',metric='null_operations_both_guests',value=null_operations,detail='six calls per check; two checks per parent round plus start/end; child checks after exec and each private round; common callbacks execute only while published')
for label in ['object-directory','objects']:
 assert at(label)['children_drained']and at(label)['wait_status']==0
object_reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/object-session.jsonl.gz').read_bytes()).splitlines()]
assert len(object_reply)==34 and all(v['errno']==(-125 if i in [12,18]else 0)for i,v in enumerate(object_reply))
null_functions={'read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync','simple_statfs','generic_llseek_cookie'}
assert object_reply[0]['bindings']==object_reply[33]['bindings']==[]
for index,read,write,seek in [(1,1,1,1),(5,2,2,2),(8,1,1,1),(12,1,1,1),(15,1,2,1),(18,1,2,1),(22,2,1,2),(25,1,2,1),(28,1,1,1)]:
 entry=object_reply[index];assert set(entry['active'])==null_functions and not entry['partial']and not entry['recovery_pending']
 expected={'read_null':read,'write_null':write,'null_lseek':seek,'read_iter_null':read,'pipe_to_null':read,'noop_llseek':read,'write_full':write,'noop_fsync':write,'simple_statfs':write,'generic_llseek_cookie':write};assert {v['function']:v['candidate']for v in entry['bindings']}==expected
 for function,version in expected.items():add(kind='observed complete binding',function=function,version=version,metric='command_index',value=index,detail='exact complete pair after publication, refusal or rollback')
 if index in [1,5,15,22]:
  for member in entry['functions']:
   assert member['stage']==('resident'if index in [15,22]else'current_image_verified')and member['errno']==0
   assert member['applied']==(index!=15 or member['function']in ['write_null','write_full','noop_fsync','simple_statfs','generic_llseek_cookie'])
   if index==15 and member['function']=='read_null':assert member['reason']=='already_linked'
assert object_reply[32]['bindings']==[]
assert object_reply[8]['bindings']==object_reply[12]['bindings']==object_reply[28]['bindings']==object_reply[1]['bindings']
assert object_reply[15]['bindings']==object_reply[18]['bindings']==object_reply[25]['bindings']
for index,bad,selected_version in [(12,'write_null',1),(18,'read_null',2)]:
 refused=object_reply[index];assert all(not v['applied']for v in refused['functions'])
 for entry in refused['functions']:
  if entry['function']!=bad:assert entry['errno']==0 and entry['candidate']==(1 if entry['function']in ['null_lseek','read_iter_null','pipe_to_null','noop_llseek']else selected_version) and entry['reason']=='already_linked'and entry['stage']=='resident'
  else:assert entry['errno']==-22 and entry['stage']=='selection'and entry['reason']=='invalid_resident_candidate'
  add(kind='complete no-op resident batch refusal',function=entry['function'],metric='errno',value=entry['errno'],detail='unavailable copy refused beside already selected peer; complete current pair unchanged; both member orders tested')
assert all(v['children_drained']and v['wait_status']==0 for v in object_reply if v['op']=='exec')
load_counts=[]
for stage,expected in [('after-first',10),('before-refusal',20),('after-refusal',20),('after-resident',20)]:
 count=int(gzip.decompress((raw/'compiled'/('loads-'+stage+'.txt.gz')).read_bytes()));assert count==expected;load_counts.append(count)
 add(kind='load count boundary',metric=stage,value=count,detail='actual per-candidate load-attempt files; all twenty are Linux source objects')
for metric,num in [('fresh_catalog_publication_new_BPF_loads',load_counts[1]-load_counts[0]),('first_mixed_selection_and_refusals_new_BPF_loads',load_counts[2]-load_counts[1]),('second_mixed_selection_and_rollbacks_new_BPF_loads',load_counts[3]-load_counts[2]),('BPF_loads_avoided_per_resident_batch',10)]:add(kind='resident publication benefit',metric=metric,value=num,detail='same KVM run and compatible ten-member callback batch; actual fresh catalog control versus retained selection; load count only, no latency or ordinary-call cost claim')
for arm in ['native','compiled']:
 before=table(raw/arm/'live-before-progress.csv.gz')[0];later=table(raw/arm/'live-forked-progress.csv.gz')[0]
 previous_round=int(before['rounds_after']);previous_ns=int(before['end_ns'])
 for stage in ['first', 'preloaded', 'restored', 'refused-write', 'mixed-write', 'refused-read', 'mixed-read', 'restored-write', 'restored-final']:
  marker=table(raw/arm/('live-objects-'+stage+'-progress.csv.gz'))[0]
  assert marker['errors']=='0'and int(marker['rounds_before'])>=previous_round and int(marker['rounds_after'])>=int(marker['rounds_before'])+16
  assert previous_ns<int(marker['begin_ns'])<int(marker['end_ns'])<int(later['begin_ns'])
  previous_round=int(marker['rounds_after']);previous_ns=int(marker['end_ns'])
  for metric in ['rounds_before','rounds_after','begin_ns','end_ns']:add(kind='common object boundary '+stage,arm=arm,metric=metric,value=marker[metric],detail='original process groups continue during complete callback publication, refusal, resident selection and rollback')
object_counts=table(raw/'compiled/objects/call-counts.csv.gz');object_pids=table(raw/'compiled/objects/call-counts-pid.csv.gz')
attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==20 and all(v['rc']=='0'for v in attachments)
assert {(v['function'],v['version'])for v in attachments}=={(f,str(v))for f in null_functions for v in [1,2]}and len({v['slot']for v in attachments})==20
for entry in attachments:add(kind='common callback observer',function=entry['function'],version=entry['version'],metric='counter_index',value=entry['slot'],detail='distinct counters for original and retained copies')
for stage in ['first', 'preloaded', 'restored', 'refused-write', 'mixed-write', 'refused-read', 'mixed-read', 'restored-write', 'restored-final']:
 mode='object-'+stage
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  for function in sorted(null_functions):
   version=2 if stage=='preloaded'or stage in ['mixed-write','refused-read','restored-write']and function in ['write_null','write_full','noop_fsync','simple_statfs','generic_llseek_cookie']or stage=='mixed-read'and function in ['read_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek']else 1
   selected=[v for v in object_pids if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={str(version)}
   count=sum(int(v['calls'])for v in selected);assert count==(4626 if function=='generic_llseek_cookie'else 512 if function=='noop_fsync'else 1028 if function in ['null_lseek','noop_llseek','write_full']else 514 if function=='pipe_to_null'else 1542),(mode,group,function,count)
   add(kind=mode+' callback entries',group=group,function=function,version=version,metric='calls',value=count,detail='TGID='+tgid+'; actual shared device, pipe and file operations; exact independently selected member version, preserved pair on refusal and both preceding pairs on successive rollback observed')
for group in [0,1]:
 tgid=ids_by[('compiled','live')][group]['pid']
 for function in sorted(null_functions):
  selected=[v for v in object_pids if v['function']==function and v['tgid']==tgid];assert {v['version']for v in selected}=={'1','2'}
  for version in [1,2]:
   count=sum(int(v['calls'])for v in selected if v['version']==str(version));assert count>0
   add(kind='running group common callback entries',group=group,function=function,version=version,metric='calls',value=count,detail='TGID='+tgid+'; task-entry version '+str(group+1)+' retained while common object callbacks change')
for function in sorted(null_functions):
 for version in [1,2]:add(kind='common callback entries',function=function,version=version,metric='calls',value=sum(int(v['calls'])for v in object_counts if v['function']==function and v['version']==str(version)),detail='distinct counters confirm independent member selection and exact preceding pairs on rollback')
object_named=[]
for path in(raw/'compiled/objects').glob('candidate*.exports.csv.gz'):
 names={v['function']for v in table(path)}&null_functions;assert len(names)==1;function=next(iter(names));object_named.append(function)
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 attempts=table(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')));assert len(attempts)==1 and attempts[0]['load_rc']=='0'
 add(kind='verified common callback load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier limit; evidence='+str(log))
assert len(object_named)==20 and all(object_named.count(n)==2 for n in null_functions)
for metric,count in [('verified_Linux_source_callback_loads',20),('selected_callback_loads',20),('verified_Linux_source_loads',60),('observed_common_callback_entries',sum(int(v['calls'])for v in object_counts))]:add(kind='summary',metric=metric,value=count,detail='common object callbacks shared by both process views; task selection restricted to syscall exports; no diagnostic object loads; invalid requests rejected before loading')

for key,num in [('KVM_boots',3),('native_comparisons',28),('source_entries_reused',12),('freshly_compiled_existing_exports',9),('source_exports_added_to_current_batch',1),('new_source_guests',1),('verified_named_loads',40),('original_ids_retained_without_loader_history_observer',24),('newer_ids_reclaimed_while_original_groups_run',16),('tracked_program_ids_reclaimed',40),('checked_exchange_pairs',total_pairs),('forked_private_files_both_guests',2052),('overlapping_call_intervals',total_overlap),('observed_compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='matching L1#6 native/compiled pair; children close inherited descriptors and keep selected versions across exec; one additional callback in current state batch; no general inheritance proof; private work follows explicit observer detach')
add(kind='summary',metric='checked_pipe_statistics_calls_both_guests',value=3*splice_operations,detail='both ends return matching pipe filesystem type, block size, name limit, free counts and flags; protected output fails EFAULT after entering callback; shared pipe remains balanced')
add(kind='summary',metric='checked_directory_seek_calls_both_guests',value=10*splice_operations,detail='ten lseek syscalls per check; unknown whence is refused by ksys_lseek before callback, nine other requests reach it including negative-offset refusal; saved cookie, complete rewind listing, duplicate shared position and retained alias after close')
initial=value(r/'initial-report-counter-failure.json.gz');assert initial['rc']==1 and "generic_llseek_cookie', 4626"in initial['stderr']
add(kind='retained report correction',function='generic_llseek_cookie',metric='callback_requests_per_check',value=9,detail='initial report expected ten callback entries for ten syscalls; actual ksys_lseek filters whence 314 first; corrected report checks 4626 entries per 256-round group against the unchanged KVM pair')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=3,native_comparisons=28,exchange_pairs=total_pairs,observed_compiled_entries=sum(int(v['calls'])for v in counts),forked_private_files=2052,null_operations=null_operations,vector_reads=vector_operations,splice_calls=splice_operations,random_seeks=random_seeks,full_writes=full_writes,file_roundtrips=file_roundtrips,sync_syscalls=2*file_roundtrips,observed_callback_entries=sum(int(v['calls'])for v in object_counts),tracked_task_program_ids_reclaimed=40)))
