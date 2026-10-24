#!/usr/bin/env python3
"""Check unused-register erasure and actual directory callback execution."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-directory-entry-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert len(prepared)==8 and fresh=={'inode_set_bytes','simple_offset_init','generic_read_dir'}
expected={'nonseekable_open':'emit: logical_argument_layout','stream_open':'emit: logical_argument_layout','generic_file_open':'emit: address_field_layout','noop_llseek':'emit: address_field_layout','simple_get_link':'native-entry: replacement_result_not_scalar_or_void'}
for v in prepared:
 if v['function']in expected:assert v['status']=='native'and v['reason']==expected[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
name='before-register-erasure-functions.json.gz';before=value(name);old_directory=next(v for v in before if v['function']=='generic_read_dir');assert old_directory['status']=='native'and old_directory['reason']=='emit: logical_argument_layout';add('initial_directory_callback',1,'current_tools_still_refused_unused_arguments_before_fix;before_guests',name)
name='generic-read-dir-register-report.json.gz';transformation=value(name);assert len(transformation)==1 and transformation[0]['erased_native_arguments']==4 and transformation[0]['native_arguments']==4 and transformation[0]['status']=='registers_restored';add('erased_unobserved_argument_words',4,'physical_arguments_only;original_C_signature_retained;no_pointee_capability',name)
name='generic-read-dir-ir.txt.gz';ir=read(name);header=next(line for line in ir.splitlines()if line.startswith('define ')and'@generic_read_dir('in line);assert '@generic_read_dir()'in header and '!ebpfos.source.value-abi'in header and '!ebpfos.source.transport-abi'in header
nodes={match[1]:match[2]for line in ir.splitlines()if(match:=re.match(r'!(\d+) = (.*)',line))}
record=re.search(r'!ebpfos.source.value-abi !(\d+)',header)[1];signature=re.search(r'!(\d+)',nodes[record])[1];types=re.search(r'types: !(\d+)',nodes[signature])[1];assert len(re.findall(r'!(\d+)',nodes[types]))==5
add('compiled_directory_formals',0,'native_prefix_arity;four_original_C_arguments_and_return_still_described',name)
name='register-controls/summary.json.gz';controls=value(name);assert len(controls['checks'])==14 and controls['host_return_state_pairs']==514 and controls['kvm']is False
add('compiler_host_controls',14,'used_or_undefined_body;escaped_entry;special_register;wrong_result;nonregister_native_inputs_keep_formals',name);add('compiler_host_return_state_pairs',514,'diagnostics_only;not_KVM',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','initial_entries','mutated_entries','final_entries','read_bytes','unlinked_bytes','seek_resume_entries']]==['35','0','6','7','2','64','64','5']
add('tmpfs_directory_cases',64,'per_execution;35_checks;directory_reads_with_valid_NULL_zero_count_and_protected_outputs;invalid_addresses_refuse_before_callback;guarded_names_and_types;saved_seek_cookie;rename_remove_insert;hard_links;held_inode_after_unlink;mount_removed',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function=='generic_read_dir':assert actual==512
 elif function in fresh:assert actual==0
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==(256 if function=='generic_read_dir'else 0)
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
