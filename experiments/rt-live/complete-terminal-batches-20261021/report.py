#!/usr/bin/env python3
"""Check that a complete batch stays unpublished on refusal and reuses verified candidates."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-complete-terminal-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name)
fresh={'hung_up_tty_read','hung_up_tty_write','hung_up_tty_poll','hung_up_tty_fasync','hung_up_tty_ioctl'}
assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']=='__futex_hash':assert v['status']=='native'and v['reason']=='native-entry: replacement_result_not_scalar_or_void'
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==15 and [v['errno']for v in commands]==[0,0,-125,0,0,0,0,0,0,0,0,0,0,0,0]
for i,wanted in [(0,old),(2,old),(4,old),(5,allnames),(9,set()),(10,allnames),(14,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[4]['bindings']==commands[0]['bindings']
assert commands[10]['bindings']==commands[5]['bindings']
assert commands[0]['bindings']==[v for v in commands[5]['bindings']if v['function']in old]
failed={v['function']:v for v in commands[2]['functions']};assert set(failed)==fresh|{'__futex_hash'}
assert all(not v['applied']for v in failed.values())and not commands[2]['partial']and not commands[2]['recovery_pending']
for function in sorted(fresh):
 v=failed[function];assert v['stage']=='current_image_verified'and v['errno']==-125 and v['reason']=='component_incomplete'and v['candidate']==1
 add(function+'_refused_selection',v['errno'],'verified_candidate_retained;no_publication',name)
v=failed['__futex_hash'];assert v['stage']=='catalog'and v['errno']==-2 and v['preparation_reason']=='native-entry: replacement_result_not_scalar_or_void'
add('unsupported_pointer_result',v['errno'],'catalog_refusal_keeps_complete_batch_unpublished;no_admission_credit',name)
snapshot={v['function']:v for v in commands[4]['counts']};assert set(snapshot)==allnames
for function in sorted(allnames):
 v=snapshot[function];assert v['version']==1 and v['calls']==(257 if function in old else 0)
 add(function+'_after_refused_workload',v['calls'],'actual_entry_calls_before_valid_batch_publication',name)
accepted={v['function']:v for v in commands[5]['functions']};assert set(accepted)==fresh
for function,v in accepted.items():
 assert v['stage']=='resident'and v['errno']==0 and v['applied']and v['candidate']==failed[function]['candidate']
add('retained_verified_candidates_published',5,'same_candidates;resident_publication_without_reoffer',name)
for i in [1,3,6,7,8,11,12,13]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name)
assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','live_bytes','read_errno','write_errno','poll_mask','ioctl_errno','pgrp_errno','async_errno','missing_errno','ioctl_calls']]==['36','0','16','0','5','349','5','25','25','2','8']
add('pty_hangup_cases',64,'per_execution;36_checks;live_guarded_payload;master_close_changes_operations;guarded_vector_NULL_protected_zero_IO;EOF_EIO_readiness;eight_ioctls;NULL_protected_unknown_full_unsigned_commands;async_refusal_preserves_flags;alias_retains_EOF;path_removed',name)
for workload in ['maps','console']:
 for phase in (['refused','first','restored']if workload=='console'else['first','restored']):
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
calls={'hung_up_tty_read':768,'hung_up_tty_write':640,'hung_up_tty_poll':256,'hung_up_tty_fasync':128,'hung_up_tty_ioctl':1024}
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==calls.get(function,771)
 add(function,actual,'actual_published_entry_calls;all_five_callbacks_published',name)
add('actual_new_callback_calls',sum(calls.values()),'actual_calls_across_both_console_executions',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [7,12]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==calls[function]//2
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
for function in sorted(fresh):
 actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[3]['pid']);assert actual==0
 add('command_3_'+function,actual,'refused_batch_workload_uses_native_entries;no_partial_selection',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==7
add('closed_component_descriptors',7,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name)
assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==8 and all(v['equal']for v in diffs)
add('native_comparisons',8,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
