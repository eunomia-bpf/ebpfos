#!/usr/bin/env python3
"""Check compiled directory callbacks, retained state and per-process task views."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-limit-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(p):return json.loads(gzip.decompress(Path(p).read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(Path(p).read_bytes()).decode().splitlines()))
def replies(p):return [json.loads(v)for v in gzip.decompress(p.read_bytes()).splitlines()]
callbacks={'proc_uint_k2u_conv','bpffs_obj_open','offset_dir_llseek','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
expected={'pipeline':(2,1,1,1),'composed':(1,0,0,0),'provider':(2,1,0,0),'closed':(3,1,1,1)}
for phase,(selected,compiled,admitted,boots)in expected.items():
 summary=value(r/phase/'summary.json.gz');assert(summary['selected'],summary['compiled'],summary['admitted'])==(selected,compiled,admitted)
 assert len(list((r/phase/'verify/kvm').glob('*.serial.gz')))==boots
 add(kind='source cut',run=phase,metric='actual_KVM_boots',value=boots,detail='compilation and pre-load refusals do not imply a verifier guest')
 for row in value(r/phase/'verified.json.gz'):
  v=row.get('verdict',{});name=row['function']
  if v.get('rc')==0:
   assert name=='proc_uint_k2u_conv'and row['ready']and row['component_closure']and v['global_root_verified']and v['stock_verifier_attempted']and v['own_body_verdict']=='admitted'
   processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',v['verifier_log']);assert processed
   for metric,num in [('emitted_instructions',v['load_instructions']),('verifier_processed_instructions',processed[-1]),('direct_global_functions',v['global_functions'])]:add(kind='source admission',run=phase,function=name,metric=metric,value=num,detail='original configured Linux C; unsigned 32-bit READ_ONCE and 64-bit output; actual public leaf admission')
  else:
   add(kind='retained source boundary',run=phase,function=name,metric='stage',value=row.get('stage',''),detail=str(v.get('verifier_message')or row.get('diagnostic')or row.get('reason')or row.get('error')or row))
first=value(r/'pipeline/prepared.json.gz');reverse=next(v for v in first if v['function']=='proc_uint_u2k_conv');assert reverse['status']=='native'and reverse['reason']=='no native archive definition'
caller=value(r/'native-callers-command.json.gz');assert caller['rc']==0;body=caller['stdout'].split('<do_proc_uint_conv_pipe_maxsz>:',1)[1];assert 'movl\t(%rsi), %eax'in body and 'movq\t%rax, (%rdi)'in body and '<proc_uint_k2u_conv>'not in body
add(kind='native caller readback',function='proc_uint_k2u_conv',metric='out_of_line_read_calls',value=0,detail='native pipe callback contains the read/conversion stores itself; source callback spelling does not prove leaf execution; composed callback stays outside the published batch')
seeks=reads=queries=checks=0
for run in ['final']:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==7
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==15 and all(v['errno']==0 for v in commands)
 assert commands[0]['bindings']==[]
 for i in [1,2]:
  v=commands[i];assert v['history_depth']==i and {t['function']for t in v['bindings']}==tasks and all(t['version']==i for t in v['bindings'])
  assert all(t['applied']and t['stage']=='current_image_verified'for t in v['functions'])
  add(kind='task batch',run=run,version=i,metric='members',value=3,detail='already linked three/four-group-query C versions plus shared-mask and private-personality entries; actual BTF/type and admission checks run before publication')
 assert commands[3]['ready']and commands[3]['inherited_views']==[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]
 assert commands[6]['running']and commands[6]['pid']==commands[3]['pid']
 for i in [4,5,11,12,13]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
 assert commands[7]['bindings']==commands[8]['bindings']==[]and commands[8]['history_depth']==0
 assert len(commands[9]['retired'])==commands[9]['detached_observers']==6
 assert len(commands[10]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[10]['programs'])
 final=commands[14]['programs'];assert len(final)==6 and len({v['program_id']for v in final})==6 and all(not v['resident']and v['lookup_errno']==-2 for v in final)
 add(kind='task code lifetime',run=run,metric='retained_then_reclaimed_IDs',value=6,detail='loader descriptors and all six observers close before stage 5; selected task views keep code valid through further checked directory/group operations; IDs disappear after workers/server exit')
 obj=replies(raw/'compiled/object-session.jsonl.gz');assert len(obj)==10 and all(v['errno']==0 for v in obj)
 for i,version in [(1,1),(3,2)]:
  v=obj[i];assert {t['function']for t in v['bindings']}==callbacks and all(t['candidate']==t['physical']==version for t in v['bindings'])
  assert all(t['applied']and t['stage']=='current_image_verified'for t in v['functions'])
  add(kind='directory batch',run=run,version=version,metric='members',value=4,detail='newly verified uint read converter with three retained object/directory callbacks; global callback replacement is distinct from the task-specific versions')
 assert obj[5]['bindings']==obj[1]['bindings']and obj[7]['bindings']==obj[9]['bindings']==[]
 for i in [2,4,6,8]:assert obj[i]['children_drained']and obj[i]['wait_status']==0
 all_records={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  previous=[0,0];identities=None;inode=None
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='5',errors='0')]
  for stage,label in enumerate(['published','replaced','restored','unlinked','task-retired'],1):
   assert table(raw/arm/('stage-'+label+'.csv.gz'))==[dict(stage=label,groups='2',rounds='32',shared_directory='1',shared_fs='1',private_groups='1',shared_queue='1',shared_pipe_limit='1',errors='0')]
   records=table(raw/arm/('directory-'+str(stage)+'.csv.gz'));assert len(records)==2;all_records[arm,stage]=records
   current=[v['pid']for v in records];assert len(set(current))==2
   if identities is None:identities=current
   assert current==identities
   for g,v in enumerate(records):
    expected_seeks=385;assert v['group']==str(g)and v['pid']==v['pgrp']and v['version']==str(g+1)and v['errors']=='0'
    assert int(v['checks'])==(3297 if g==0 else 3265)and int(v['seeks'])==expected_seeks and v['reads']=='96'and v['queries']=='32'
    begin,end=int(v['begin_ns']),int(v['end_ns']);assert previous[g]<begin<end;previous[g]=end
    if inode is None:inode=v['inode']
    assert v['inode']==inode
    assert v['limit_reads']=='225'and v['limit_writes']=='160'and v['pipe_pairs']=='32'and v['original_limit']=='1048576'
    assert v['pinned_opens']=='128'and v['queue_checks']=='160'and int(v['map_id'])>0 and int(v['pinned_inode'])>0
    for metric in ['checks','seeks','reads','queries','pinned_opens','queue_checks','limit_reads','limit_writes','pipe_pairs']:
     add(kind='retained directory state',run=run,arm=arm,group=g,version=g+1,metric=metric,value=v[metric],detail='stage='+label+'; same PID/PGRP and shared open directory inode '+inode+'; inherited shared group list then private 3/4-group lists; shared mask race; full and resumed directory listings; invalid/overflow seeks and guarded directory reads; '+'shared pipe limit restored to 1048576 before each boundary; both groups read rounded 8192/16384; 4-GiB input narrows then rounds to 4096; unprivileged pipes obey limit and reject growth; position checked before stage resets it; pinned queue map ID='+v['map_id']+'; pinned inode='+v['pinned_inode']+'; four failed ordinary opens per turn preserve the shared queue head before one pop/push; queue operations are caller controls, not compiled queue-body execution')
    seeks+=int(v['seeks']);reads+=int(v['reads']);queries+=int(v['queries']);checks+=int(v['checks'])
   assert max(int(v['begin_ns'])for v in records)<min(int(v['end_ns'])for v in records)
 for arm in ['native','compiled']:
  for key in ['map_id','pinned_inode']:assert len({v[key]for (who,stage),records in all_records.items()if who==arm for v in records})==1
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');object_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(all_records['compiled',1]):
  pid=v['pid'];version=g+1
  for function,expected in [('__x64_sys_getgroups',129),('__x64_sys_personality',129),('__x64_sys_umask',384 if g==0 else 128)]:
   selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={version};calls=sum(int(t['calls'])for t in selected);assert calls==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=calls,detail='PID/PGRP='+pid+'; exact engagement through first four stages; observers detached before fifth stage; no process reselection on the call path')
  for function,perstage in [('proc_uint_k2u_conv',0),('bpffs_obj_open',128),('offset_dir_llseek',385),('generic_read_dir',96)]:
   for ver,mult in [(1,2),(2,1)]:
    selected=[t for t in object_counts if t['tgid']==pid and t['function']==function and int(t['version'])==ver];calls=sum(int(t['calls'])for t in selected);assert calls==perstage*mult
    add(kind='observed directory callback',run=run,group=g,function=function,version=ver,metric='calls',value=calls,detail='PID/PGRP='+pid+'; first/restored global version 1 and replacement global version 2; whence 311 is rejected before callback and excluded from expected count; actual callers are the two retained process groups')
 aggregate=table(raw/'compiled/objects/call-counts.csv.gz');assert sum(int(v['calls'])for v in aggregate if v['function']=='proc_uint_k2u_conv')==0
 add(kind='publication only',run=run,function='proc_uint_k2u_conv',metric='compiled_entries',value=0,detail='both loaded versions have observers attached successfully; actual native caller inlines conversion, so state controls and 4500 reads establish no new leaf-body execution')
 attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==8 and all(v['rc']=='0'for v in attachments)
 for scope,expected in [('session-0',6),('objects',8)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='runtime verifier load',run=run,metric='processed_instructions',value=processed[-1],detail=str(log))
initial=value(r/'matched-command.json.gz');assert initial['rc']==-2
serial=gzip.decompress((r/'initial-failure-serial.log.gz').read_bytes());assert b'directory line=70 errno=0'in serial
assert (r/'matched/native-command.json.gz').exists()and not(r/'matched/compiled-command.json.gz').exists()
add(kind='retained native counterexample',run='matched',arm='native',metric='host_run_rc',value=-2,detail='wrong expected ERANGE for 4-GiB write; native accepts narrowing to uint then page rounding; failed worker left stage waiting, so only the known failed owned run/guest were interrupted; original C and serial retained')
replay=value(r/'counterexample-command.json.gz');assert replay['rc']==1 and 'native oracle launch failed'in replay['stderr']
assert gzip.decompress((r/'counterexample/native/launch.rc.gz').read_bytes()).strip()==b'1'and not(r/'counterexample/compiled-command.json.gz').exists()
throughput=value(r/'counterexample/guest-throughput.json.gz');assert throughput['wall_seconds']<60
add(kind='failure replay',run='counterexample',arm='native',metric='guest_round_trip_seconds',value=throughput['wall_seconds'],detail='recorded bad expectation replayed in test mode; pidfd detects server exit instead of leaving stage blocked; launch failure exported with no compiled guest; includes boot and output transport, not component call latency')
# Reuse the prior timing conclusion explicitly; the new run is a state/admission test.
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for item in csv.DictReader(prior.open()):
 if item['arm']=='compiled'and item['metric']=='aggregate_loop_ns_gain_percent'and item['kind']in ['current per-process benefit','earlier choice set comparison']:
  add(kind='prior timing only',run=item['run'],metric=item['kind'],value=item['value'],low=item['low'],high=item['high'],detail=str(prior)+'; percentages from prior observer-free common-compiler runs; no new timing benefit measured here; smaller choice-set gain does not beat combined uniform version')
for metric,num in [('KVM_boots',6),('failed_native_fixtures',2),('successful_native_pairs',1),('native_comparisons',7),('new_published_export_names',1),('new_executed_export_names',0),('runtime_verified_task_loads',6),('runtime_verified_callback_loads',8),('tracked_task_IDs_reclaimed',6),('directory_seek_checks_both_guests',seeks),('directory_read_checks_both_guests',reads),('private_group_queries_both_guests',queries),('counted_checks_both_guests',checks),('pipe_limit_reads_both_guests',4500),('pipe_limit_write_attempts_both_guests',3200),('unprivileged_pipe_pairs_both_guests',640),('pipe_payload_bytes_each_direction_both_guests',10880)]:add(kind='summary',metric=metric,value=num,detail='two source-verification guests, two failed native fixtures and a successful separate native/compiled pair; new read-converter body cold, other callbacks execute; shared-limit/pipe operations are controls; per-process task versions and global callback versions distinct; no new performance claim')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']=='summary']))
