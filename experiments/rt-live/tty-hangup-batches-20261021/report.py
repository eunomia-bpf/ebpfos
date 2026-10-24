#!/usr/bin/env python3
"""Check linked PTY hangup callbacks through actual operations-table calls."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-tty-hangup-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name)
fresh={'hung_up_tty_read','hung_up_tty_write','hung_up_tty_poll','hung_up_tty_fasync'}
assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']=='hung_up_tty_ioctl':assert v['status']=='native'and v['reason']=='emit: logical_argument_layout'
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
for function in sorted(fresh):
 name=function+'-register-report.json.gz';report=value(name);assert len(report)==1
 v=report[0];assert v['status']=='registers_restored'and v['native_pointees_restored']==v['native_probe_address_words']==0
 expected=3 if function=='hung_up_tty_fasync'else 2
 assert v['erased_native_arguments']==v['native_arguments']==expected
 add(function+'_erased_unused_arguments',expected,'existing_checked_entry_compiler;original_C_signature_retained;no_object_access_granted',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name)
assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','live_bytes','read_errno','write_errno','poll_mask','ioctl_errno','pgrp_errno','async_errno','missing_errno']]==['30','0','16','0','5','349','5','25','25','2']
add('pty_hangup_cases',64,'per_execution;30_checks;live_guarded_payload;master_close_changes_operations;guarded_vector_NULL_protected_zero_IO;EOF_EIO_readiness;ioctl_errors;async_refusal_preserves_flags;alias_retains_EOF;path_removed',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
calls={'hung_up_tty_read':768,'hung_up_tty_write':640,'hung_up_tty_poll':256,'hung_up_tty_fasync':128}
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==calls.get(function,771)
 add(function,actual,'actual_published_entry_calls;ioctl_not_published',name)
add('actual_new_callback_calls',sum(calls.values()),'actual_calls_across_both_console_executions',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==calls[function]//2
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==6
add('closed_component_descriptors',6,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name)
assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs)
add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
