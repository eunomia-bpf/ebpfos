#!/usr/bin/env python3
"""Check compiled directory callbacks, retained state and per-process task views."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-proc-options-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(p):return json.loads(gzip.decompress(Path(p).read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(Path(p).read_bytes()).decode().splitlines()))
def replies(p):return [json.loads(v)for v in gzip.decompress(p.read_bytes()).splitlines()]
callbacks={'bpffs_obj_open','offset_dir_llseek','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
for phase,selected,admitted in [('pipeline',1,0),('batch',5,4)]:
 summary=value(r/phase/'summary.json.gz');assert summary['selected']==summary['compiled']==selected and summary['admitted']==admitted
 assert len(list((r/phase/'verify/kvm').glob('*.serial.gz')))==1
 for item in value(r/phase/'verified.json.gz'):
  v=item['verdict'];name=item['function'];assert item['ready']and item['component_closure']and v['stock_verifier_attempted']
  processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',v['verifier_log']);assert processed
  if name=='proc_apply_options':
   assert v['rc']==-13 and v['own_body_verdict']=='rejected'and not v['global_root_verified']and v['verifier_message']=='pointer store: stored value is not a BTF pointer'
   add(kind='retained admission refusal',run=phase,function=name,metric='errno',value=-13,detail='opaque 64-bit read returns scalar before store into proc_fs_info.pid_ns; original pointer-store checks preserved; no published procfs body')
  else:assert v['rc']==0 and v['own_body_verdict']=='admitted'and v['global_root_verified']
  for metric,num in [('emitted_instructions',v['load_instructions']),('verifier_processed_instructions',processed[-1])]:add(kind='source verdict',run=phase,function=name,metric=metric,value=num,detail='configured original Linux C; procfs member refused; three callback exports and their vfs_setpos provider freshly verified')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==callbacks|{'vfs_setpos'}
caller=value(r/'native-callers-command.json.gz');assert caller['rc']==0 and caller['stdout'].count('<proc_apply_options>')>=3
add(kind='native caller readback',function='proc_apply_options',metric='out_of_line_callers',value=2,detail='proc_reconfigure and proc_fill_super call the actual symbol; caller availability does not establish compiled admission')
seeks=reads=queries=checks=0
for run in ['matched','final']:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==8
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
 add(kind='task code lifetime',run=run,metric='retained_then_reclaimed_IDs',value=6,detail='loader descriptors and all six observers close before stage 6; selected task views keep code valid through further checked directory/group operations; IDs disappear after workers/server exit')
 obj=replies(raw/'compiled/object-session.jsonl.gz');assert len(obj)==13 and all(v['errno']==(-125 if i==3 else 0)for i,v in enumerate(obj))
 assert obj[3]['bindings']==obj[5]['bindings']==obj[1]['bindings']
 failures={v['function']:v for v in obj[3]['functions']};assert set(failures)==callbacks|{'proc_apply_options'}
 for function in callbacks:
  v=failures[function];assert not v['applied']and v['candidate']==2 and v['stage']=='current_image_verified'and v['errno']==-125
 denied=failures['proc_apply_options'];assert not denied['applied']and denied['errno']==-2 and denied['stage']=='catalog'and denied['preparation_stage']=='admission'and denied['preparation_reason']=='pointer store: stored value is not a BTF pointer'
 add(kind='complete batch refusal',run=run,function='proc_apply_options',metric='unchanged_live_bindings',value=3,detail='four-member offer returns ECANCELED; all three verified version-2 programs remain unpublished; actual source admission failure carried into framework refusal')
 counts={(v['function'],v['version']):v['calls']for v in obj[5]['counts']};assert len(counts)==6
 for function,expected in [('bpffs_obj_open',512),('offset_dir_llseek',1540),('generic_read_dir',384)]:
  assert counts[function,1]==expected and counts[function,2]==0
  add(kind='after refusal engagement',run=run,function=function,version=1,metric='calls',value=expected,detail='first two stages still use old version; verified candidate 2 has zero entries before retry')
 for i,version in [(1,1),(6,2)]:
  v=obj[i];assert {t['function']for t in v['bindings']}==callbacks and all(t['candidate']==t['physical']==version for t in v['bindings'])
  assert all(t['applied']and t['stage']==('current_image_verified'if i==1 else'resident')for t in v['functions'])
  add(kind='directory batch',run=run,version=version,metric='members',value=3,detail='first three freshly verified C callbacks; retry reuses verified candidate 2 without another program load; global callbacks separate from per-process task versions')
 assert obj[8]['bindings']==obj[1]['bindings']and obj[10]['bindings']==obj[12]['bindings']==[]
 for i in [2,4,7,9,11]:assert obj[i]['children_drained']and obj[i]['wait_status']==0
 all_records={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  previous=[0,0];identities=None;inode=None
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='5'if run=='matched'else'6',errors='0')]
  for stage,label in enumerate(['published','refused','retried','restored','unlinked','task-retired'],1):
   assert table(raw/arm/('stage-'+label+'.csv.gz'))==[dict(stage=label,groups='2',rounds='32',shared_directory='1',shared_fs='1',private_groups='1',shared_queue='1',errors='0')]
   records=table(raw/arm/('directory-'+str(stage)+'.csv.gz'));assert len(records)==2;all_records[arm,stage]=records
   current=[v['pid']for v in records];assert len(set(current))==2
   if identities is None:identities=current
   assert current==identities
   for g,v in enumerate(records):
    expected_seeks=385;assert v['group']==str(g)and v['pid']==v['pgrp']and v['version']==str(g+1)and v['errors']=='0'
    assert int(v['checks'])==(2624 if g==0 else 2592)and int(v['seeks'])==expected_seeks and v['reads']=='96'and v['queries']=='32'
    begin,end=int(v['begin_ns']),int(v['end_ns']);assert previous[g]<begin<end;previous[g]=end
    if inode is None:inode=v['inode']
    assert v['inode']==inode
    assert v['pinned_opens']=='128'and v['queue_checks']=='160'and int(v['map_id'])>0 and int(v['pinned_inode'])>0
    for metric in ['checks','seeks','reads','queries','pinned_opens','queue_checks']:
     add(kind='retained directory state',run=run,arm=arm,group=g,version=g+1,metric=metric,value=v[metric],detail='stage='+label+'; same PID/PGRP and shared open directory inode '+inode+'; inherited shared group list then private 3/4-group lists; shared mask race; full and resumed directory listings; invalid/overflow seeks and guarded directory reads; '+'position checked before stage resets it; pinned queue map ID='+v['map_id']+'; pinned inode='+v['pinned_inode']+'; four failed ordinary opens per turn preserve the shared queue head before one pop/push; queue operations are caller controls, not compiled queue-body execution')
    seeks+=int(v['seeks']);reads+=int(v['reads']);queries+=int(v['queries']);checks+=int(v['checks'])
   assert max(int(v['begin_ns'])for v in records)<min(int(v['end_ns'])for v in records)
 for arm in ['native','compiled']:
  for key in ['map_id','pinned_inode']:assert len({v[key]for (who,stage),records in all_records.items()if who==arm for v in records})==1
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');object_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(all_records['compiled',1]):
  pid=v['pid'];version=g+1
  for function,expected in [('__x64_sys_getgroups',161),('__x64_sys_personality',161),('__x64_sys_umask',480 if g==0 else 160)]:
   selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={version};calls=sum(int(t['calls'])for t in selected);assert calls==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=calls,detail='PID/PGRP='+pid+'; exact engagement through first five stages; observers detached before sixth stage; no process reselection on the call path')
  for function,perstage in [('bpffs_obj_open',128),('offset_dir_llseek',385),('generic_read_dir',96)]:
   for ver,mult in [(1,3),(2,1)]:
    selected=[t for t in object_counts if t['tgid']==pid and t['function']==function and int(t['version'])==ver];calls=sum(int(t['calls'])for t in selected);assert calls==perstage*mult
    add(kind='observed directory callback',run=run,group=g,function=function,version=ver,metric='calls',value=calls,detail='PID/PGRP='+pid+'; first/refused/restored global version 1 and retried global version 2; whence 311 is rejected before callback and excluded from expected count; actual callers are the two retained process groups')
 attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==6 and all(v['rc']=='0'for v in attachments)
 for scope,expected in [('session-0',6),('objects',6)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='runtime verifier load',run=run,metric='processed_instructions',value=processed[-1],detail=str(log))
initial=value(r/'initial-report-command.json.gz');assert initial['rc']==1 and 'AssertionError'in initial['stderr']
add(kind='retained summary correction',metric='initial_report_rc',value=1,detail='initial native/compiled summaries printed five although six per-stage records and requests completed; caller now prints STAGES; final pair reports six')
# Reuse the prior timing conclusion explicitly; the new run is a state/admission test.
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for item in csv.DictReader(prior.open()):
 if item['arm']=='compiled'and item['metric']=='aggregate_loop_ns_gain_percent'and item['kind']in ['current per-process benefit','earlier choice set comparison']:
  add(kind='prior timing only',run=item['run'],metric=item['kind'],value=item['value'],low=item['low'],high=item['high'],detail=str(prior)+'; percentages from prior observer-free common-compiler runs; no new timing benefit measured here; smaller choice-set gain does not beat combined uniform version')
for metric,num in [('KVM_boots',6),('native_pairs',2),('native_comparisons',16),('fresh_source_callback_exports',3),('fresh_source_provider_members',1),('refused_source_exports',1),('new_published_export_names',0),('runtime_verified_task_loads',12),('runtime_verified_callback_loads',12),('tracked_task_IDs_reclaimed',12),('directory_seek_checks_both_guests',seeks),('directory_read_checks_both_guests',reads),('private_group_queries_both_guests',queries),('assertions_both_guests',checks),('failed_pinned_opens_both_guests',6144),('queue_control_operations_both_guests',7680),('observed_bpffs_callback_calls',2048)]:add(kind='summary',metric=metric,value=num,detail='two source-admission guests and two separate native/compiled pairs; procfs cut remains refused; three verified callbacks are published in batches with complete-offer refusal and reuse; callback versions global, task versions per process; no new timing or general compatibility claim')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']=='summary']))
