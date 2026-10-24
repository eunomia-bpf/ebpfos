#!/usr/bin/env python3
"""Check compiled directory callbacks, retained state and per-process task views."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-shared-table-child-exec-batch-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(p):return json.loads(gzip.decompress(Path(p).read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(Path(p).read_bytes()).decode().splitlines()))
def replies(p):return [json.loads(v)for v in gzip.decompress(p.read_bytes()).splitlines()]
callbacks={'empty_dir_setattr','empty_dir_listxattr','offset_dir_llseek','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
summary=value(r/'pipeline/summary.json.gz');assert summary['selected']==summary['compiled']==summary['admitted']==2
assert len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 v=item['verdict'];assert item['function']in {'empty_dir_setattr','empty_dir_listxattr'}and item['ready']and item['component_closure']and v['rc']==0 and v['global_root_verified']and v['stock_verifier_attempted']and v['own_body_verdict']=='admitted'
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',v['verifier_log']);assert processed
 for metric,num in [('emitted_instructions',v['load_instructions']),('verifier_processed_instructions',processed[-1]),('direct_global_functions',v['global_functions'])]:add(kind='fresh source admission',function=item['function'],metric=metric,value=num,detail='configured original Linux C; permanent empty-directory operations-table failures; original verifier semantics and limits retained')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}=={'empty_dir_setattr','empty_dir_listxattr'}
seeks=reads=queries=checks=exec_checks=0
child_receipts={}
for run in ['final']:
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
 add(kind='task code lifetime',run=run,metric='retained_then_reclaimed_IDs',value=6,detail='loader descriptors and all six observers close before stage 6; selected task views keep code valid through detached-mount and directory/group operations; IDs disappear after workers/server exit')
 obj=replies(raw/'compiled/object-session.jsonl.gz');assert len(obj)==16 and all(v['errno']==0 for v in obj)
 for i,version in [(1,1),(5,2),(7,1)]:
  v=obj[i];assert {t['function']for t in v['bindings']}==callbacks and all(t['candidate']==t['physical']==version for t in v['bindings'])
  assert all(t['applied']and t['stage']==('resident'if i==7 else'current_image_verified')for t in v['functions'])
  add(kind='directory batch',run=run,version=version,metric='members',value=4,detail='original-C empty-directory failure callbacks with two retained directory callbacks; '+('resident selection reuses four already loaded programs with no catalog offer'if i==7 else'four-member freshly loaded offer'))
 assert obj[11]['bindings']==obj[5]['bindings']and obj[13]['bindings']==obj[15]['bindings']==[]
 for i in [2,3,4,6,8,9,10,12,14]:assert obj[i]['children_drained']and obj[i]['wait_status']==0
 add(kind='resident selection benefit',run=run,metric='additional_program_loads',value=0,detail='first offer loads four, refreshed offer four; selection of candidate 1 changes all four bindings with resident outcomes, no catalog, no additional candidate exports or verifier logs; avoids four program loads relative to another refreshed offer; not a call-time or wall-time speedup')
 add(kind='fresh selection work',run=run,metric='additional_program_loads',value=4,detail='refreshed offer prepares and verifies four new programs before publication; distinct from selecting resident versions')
 all_records={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  previous=[0,0];identities=None;inode=None
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='6',errors='0')]
  for stage,label in enumerate(['covered','detached','resident-covered','restored-detached','unlinked','task-retired'],1):
   assert table(raw/arm/('stage-'+label+'.csv.gz'))==[dict(stage=label,groups='2',rounds='32',shared_directory='1',shared_fs='1',private_groups='1',shared_empty_inode='1',detached_mount='1',shared_files='1',child_exec='1',errors='0')]
   records=table(raw/arm/('directory-'+str(stage)+'.csv.gz'));assert len(records)==2;all_records[arm,stage]=records
   current=[v['pid']for v in records];assert len(set(current))==2
   if identities is None:identities=current
   assert current==identities
   for g,v in enumerate(records):
    expected_seeks=449;assert v['group']==str(g)and v['pid']==v['pgrp']and v['version']==str(g+1)and v['errors']=='0'
    assert int(v['checks'])==(int(v['empty_checks'])+int(v['covered_checks'])+int(v['table_checks'])+int(v['child_checks'])+(1955 if g==0 else 1923))and int(v['seeks'])==expected_seeks and v['reads']=='96'and v['queries']=='32'
    begin,end=int(v['begin_ns']),int(v['end_ns']);assert previous[g]<begin<end;previous[g]=end
    if inode is None:inode=v['inode']
    assert v['inode']==inode
    assert int(v['empty_sets'])==int(v['empty_lists'])+64 and int(v['empty_lists'])==(128 if stage in [1,3]else 160)and v['empty_reads']=='64'and int(v['empty_checks'])>0 and int(v['empty_inode'])>0
    assert v['table_rebinds']=='96'and v['table_reads']=='128'and int(v['table_checks'])>0
    assert v['child_execs']=='32'and int(v['child_checks'])>0
    assert v['covered_opens']=='32'and int(v['covered_checks'])>0 and int(v['covered_inode'])>0
    for metric in ['checks','seeks','reads','queries','empty_sets','empty_lists','empty_reads','empty_checks','covered_checks','covered_opens','table_checks','table_rebinds','table_reads','child_checks','child_execs']:
     add(kind='retained directory state',run=run,arm=arm,group=g,version=g+1,metric=metric,value=v[metric],detail='stage='+label+'; same PID/PGRP and shared open directory inode '+inode+'; inherited shared group list then private 3/4-group lists; shared mask race; full and resumed directory listings; invalid/overflow seeks and guarded directory reads; same empty inode '+v['empty_inode']+' rejects chmod, chown and timestamps without changing metadata; four xattr-list forms preserve guards and return EOPNOTSUPP, including protected output; invalid descriptors filtered before callback; empty listing/position and missing-child errors preserved across all boundaries; held tmpfs inode '+v['covered_inode']+' remains writable through detached mount; create/write/rename/unlink and read after unlink preserve bytes; pathname selects first covered mount, original empty inode, fresh covered mount, then original empty inode; CLONE_FILES shares the descriptor table: both tasks observe empty/tmpfs replacement, EBADF after close and reuse of the same slot; each worker consumes its own duplicated view handles; fork child changes a private descriptor slot, executes with only four retained application descriptors, retains selected credentials/personality and leaves parent descriptors unchanged')
    seeks+=int(v['seeks']);reads+=int(v['reads']);queries+=int(v['queries']);checks+=int(v['checks'])
   assert max(int(v['begin_ns'])for v in records)<min(int(v['end_ns'])for v in records)
 for arm in ['native','compiled']:
  for key in ['empty_inode','covered_inode']:assert len({v[key]for (who,stage),records in all_records.items()if who==arm for v in records})==1
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');object_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(all_records['compiled',1]):
  pid=v['pid'];version=g+1
  for function,expected in [('__x64_sys_getgroups',161),('__x64_sys_personality',161),('__x64_sys_umask',480 if g==0 else 160)]:
   selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={version};calls=sum(int(t['calls'])for t in selected);assert calls==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=calls,detail='PID/PGRP='+pid+'; exact engagement through first five stages; observers detached before sixth stage; no process reselection on the call path')
  for function,first,second in [('empty_dir_setattr',384,448),('empty_dir_listxattr',256,320),('offset_dir_llseek',898,898),('generic_read_dir',576,576)]:
   for ver,expected in [(1,first),(2,second)]:
    selected=[t for t in object_counts if t['tgid']==pid and t['function']==function and int(t['version'])==ver];calls=sum(int(t['calls'])for t in selected);assert calls==expected
    add(kind='observed directory callback',run=run,group=g,function=function,version=ver,metric='calls',value=calls,detail='PID/PGRP='+pid+'; global version 1 covers stages 1/3, version 2 stages 2/4; two live groups retain their own task versions throughout; whence 311 is rejected before callback and excluded from expected count; actual callers are the two retained process groups')
 for arm in ['native','compiled']:
  seen=set()
  for stage in range(1,7):
   for group in range(2):
    children=table(raw/arm/('children-'+str(group)+'-'+str(stage)+'.csv.gz'));assert len(children)==32
    for round,item in enumerate(children):
     assert item['stage']==str(stage)and item['round']==str(round)and item['group']==str(group)and item['version']==str(group+1)and item['executed']=='1'and item['errors']=='0'
     pid=item['pid'];assert pid not in seen;seen.add(pid)
     receipt=table(raw/arm/('child-'+str(group)+'-'+str(stage)+'-'+str(round)+'.csv.gz'));assert len(receipt)==1;entry=receipt[0];assert entry['group']==str(group)and entry['version']==str(group+1)and entry['executed']==entry['private_table']=='1'and entry['control_handles']==entry['errors']=='0'and int(entry['checks'])>0
     child_receipts[arm,group,stage,round]=entry;exec_checks+=int(entry['checks'])
     if arm=='compiled'and stage<6:
      version=1 if stage in [1,3]else 2 if stage in [2,4]else 0
      for function in ['__x64_sys_getgroups','__x64_sys_personality']:
       selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={group+1}and sum(int(t['calls'])for t in selected)==2
      for function,expected in [('empty_dir_setattr',1),('empty_dir_listxattr',1),('generic_read_dir',2),('offset_dir_llseek',1)]:
       selected=[t for t in object_counts if t['tgid']==pid and t['function']==function];assert sum(int(t['calls'])for t in selected)==(expected if version else 0)and({int(t['version'])for t in selected}=={version}if version else not selected)
     add(kind='executed child',run=run,arm=arm,group=group,version=group+1,metric='post_exec_checks',value=entry['checks'],detail='stage='+str(stage)+'; round='+str(round)+'; PID='+pid+'; private copied descriptor table; replaced slot does not affect shared-table parents; four application descriptors and no control handles survive exec; credentials checked both before and after exec')
  assert len(seen)==384
 for group in range(2):
  for stage in range(1,7):
   for round in range(32):assert child_receipts['native',group,stage,round]==child_receipts['compiled',group,stage,round]
 attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==8 and all(v['rc']=='0'for v in attachments)
 for scope,expected in [('session-0',6),('objects',8)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='runtime verifier load',run=run,metric='processed_instructions',value=processed[-1],detail=str(log))
# Reuse the prior timing conclusion explicitly; the new run is a state/admission test.
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for item in csv.DictReader(prior.open()):
 if item['arm']=='compiled'and item['metric']=='aggregate_loop_ns_gain_percent'and item['kind']in ['current per-process benefit','earlier choice set comparison']:
  add(kind='prior timing only',run=item['run'],metric=item['kind'],value=item['value'],low=item['low'],high=item['high'],detail=str(prior)+'; percentages from prior observer-free common-compiler runs; no new timing benefit measured here; smaller choice-set gain does not beat combined uniform version')
for metric,num in [('KVM_boots',3),('successful_native_pairs',1),('native_comparisons',8),('new_published_export_names',0),('fresh_original_C_exports',2),('runtime_verified_task_loads',6),('runtime_verified_callback_loads',8),('resident_batch_extra_loads',0),('fresh_batch_extra_loads',4),('tracked_task_IDs_reclaimed',6),('directory_seek_checks_both_guests',seeks),('ordinary_directory_read_checks_both_guests',reads),('private_group_queries_both_guests',queries),('parent_counted_checks_both_guests',checks),('executed_child_checks_both_guests',exec_checks),('native_child_receipt_comparisons',384),('copied_owner_refusals_compiled_children',384),('shared_table_rebinds_both_guests',2304),('shared_table_directory_reads_both_guests',3072),('shared_table_close_operations_both_guests',768),('shared_table_closed_observations_both_guests',1536),('duplicated_worker_view_handles',4),('executed_children_both_guests',768),('child_credential_queries_both_guests',1536),('observed_child_credential_entries_each',640),('observed_child_setattr_entries',256),('observed_child_listxattr_entries',256),('observed_child_directory_reads',512),('observed_child_seek_entries',256),('empty_inode_setattr_attempts_both_guests',5888),('empty_inode_xattr_lists_both_guests',4352),('empty_inode_directory_reads_both_guests',3840),('held_mount_file_roundtrips_both_guests',768),('detached_mount_file_roundtrips_both_guests',640),('held_mount_file_bytes_written_both_guests',14592),('held_mount_file_bytes_read_both_guests',29184),('observed_parent_empty_setattr_entries',1664),('observed_parent_empty_listxattr_entries',1152)]:add(kind='summary',metric=metric,value=num,detail='one source-verification guest plus separate native/compiled pair; two tasks share one descriptor table and filesystem context while retaining independent selected versions; descriptor close/reuse, cover/detach/remount and held tmpfs state checked; resident four-member batch avoids four additional loads; per-process task versions and global callback versions distinct; fork/exec preserves task versions and closes copied control handles without changing parents; no new timing claim')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']=='summary']))
