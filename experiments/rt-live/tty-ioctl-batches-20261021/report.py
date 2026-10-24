#!/usr/bin/env python3
"""Check unused-word layout matching and compiled hangup ioctls."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-tty-ioctl-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name)
fresh={'hung_up_tty_read','hung_up_tty_write','hung_up_tty_poll','hung_up_tty_fasync','hung_up_tty_ioctl'}
assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
for function in sorted(fresh-{'hung_up_tty_ioctl'}):
 name=function+'-register-report.json.gz';report=value(name);assert len(report)==1
 v=report[0];assert v['status']=='registers_restored'and v['native_pointees_restored']==v['native_probe_address_words']==0
 expected=3 if function=='hung_up_tty_fasync'else 2
 assert v['erased_native_arguments']==v['native_arguments']==expected
 add(function+'_erased_unused_arguments',expected,'existing_checked_entry_compiler;original_C_signature_retained;no_object_access_granted',name)
name='before-unused-layout-functions.json.gz';before=value(name)
v=next(v for v in before if v['function']=='hung_up_tty_ioctl')
assert v['status']=='native'and v['reason']=='emit: logical_argument_layout'
add('initial_ioctl_layout_refusal',1,'before_guest_admission;scalar_word_already_unused;historical_pointee_layout_gate',name)
name='ioctl-abi-selection.json.gz';selection=value(name);assert selection['compatible']==1
v=selection['functions'][0]
assert v['status']=='compatible'and v['unused_object_address_formals']==v['erased_address_formals']==1 and v['compiled_arguments']==v['native_arguments']==3 and v['used_field_layout_formals']==0
add('ioctl_unused_native_word',1,'nominal_type_qualifiers_tags_and_register_positions_retained;no_pointee_extent',name)
name='ioctl-final-ir.txt.gz';ir=read(name);header=next(line for line in ir.splitlines()if line.startswith('define ')and'@hung_up_tty_ioctl('in line)
assert re.search(r'@hung_up_tty_ioctl\(i64[^,]*, i32[^,]*, i64[^)]*\)',header)and '!ebpfos.source.value-abi'in header
body=ir[ir.index(header):ir.index('\n}',ir.index(header))];assert 'inttoptr'not in body
add('ioctl_native_register_arguments',3,'command_remains_second_register;original_C_signature_retained;no_pointer_reconstruction',name)
name='layout-controls/summary.json.gz';controls=value(name)
assert len(controls['checks'])==12 and controls['host_return_state_pairs']==514 and controls['kvm']is False
for v in controls['checks']:
 expected=(v['case']=='unused-word'and v['arm']=='after')or v['case']=='physical-pointer'
 assert v['accepted']==expected
add('compiler_host_controls',12,'unused_word_now_compatible;physical_pointer_behavior_unchanged;used_word_wrong_nominal_tagged_pointer_short_word_refusals_retained',name)
add('compiler_host_return_state_pairs',514,'host_diagnostics_only;command_and_guard_behavior',name)
for name in ['layout-controls/initial-debug-fixture-commands.json.gz','layout-controls/initial-pointer-expectation-commands.json.gz']:
 assert(r/name).exists()
 add('corrected_host_fixture',1,'debug_pointer_value_after_scalarization;baseline_pointer_acceptance_preserved',name)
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
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','live_bytes','read_errno','write_errno','poll_mask','ioctl_errno','pgrp_errno','async_errno','missing_errno','ioctl_calls']]==['36','0','16','0','5','349','5','25','25','2','8']
add('pty_hangup_cases',64,'per_execution;36_checks;live_guarded_payload;master_close_changes_operations;guarded_vector_NULL_protected_zero_IO;EOF_EIO_readiness;eight_ioctls;NULL_protected_unknown_full_unsigned_commands;async_refusal_preserves_flags;alias_retains_EOF;path_removed',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
calls={'hung_up_tty_read':768,'hung_up_tty_write':640,'hung_up_tty_poll':256,'hung_up_tty_fasync':128,'hung_up_tty_ioctl':1024}
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==calls.get(function,771)
 add(function,actual,'actual_published_entry_calls;all_five_callbacks_published',name)
add('actual_new_callback_calls',sum(calls.values()),'actual_calls_across_both_console_executions',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==calls[function]//2
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==7
add('closed_component_descriptors',7,'descriptors',name)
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
