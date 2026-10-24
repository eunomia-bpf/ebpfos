#!/usr/bin/env python3
"""Check compiled dentry readers across process exit and sysctl lookups."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-proc-dentry-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name)
fresh={'always_delete_dentry','pid_delete_dentry','proc_sys_revalidate','proc_sys_delete'}
assert len(prepared)==4 and {v['function']for v in prepared}==fresh and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'prepared_before_guest_admission',name)
for function in sorted(fresh):
 name=function+'-register-report.json.gz';report=value(name);assert len(report)==1
 v=report[0];assert v['status']=='registers_restored'and v['native_pointees_restored']==v['native_probe_address_words']==0
 if function=='always_delete_dentry':
  assert v['erased_native_arguments']==v['native_arguments']==1
  add(function+'_erased_unused_arguments',1,'physical_argument_only;source_signature_retained',name)
 else:
  assert v['packet_eliminated']and v['packet_allocas_remaining']==0 and v['address_field_layout_formals']==v['opaque_identity_formals']==0
  add(function+'_private_argument_packet_removed',1,'checked_existing_entry_compiler;no_probe_address_words',name)
name='initial-native-rejection/native/launch.rc.gz';assert read(name).strip()=='8'
add('initial_native_test_failure',8,'relative_dead_proc_lookup_expected_ENOENT_but_native_returns_ESRCH;compiled_arm_not_launched',name)
name='initial-native-rejection/native/console.csv.gz';initial=table(name);assert len(initial)==1 and initial[0]['errors']=='1'
assert not(r/'initial-native-rejection/compiled').exists()
name='initial-native-rejection/native-serial.log.gz';assert 'relative lookup through dead proc directory refuses errno 3'in read(name)
add('corrected_relative_lookup_errno',3,'ESRCH;pathname_ENOENT_and_held_status_ESRCH_already_matched',name)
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
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','live_status','dead_status_errno','dead_lookup_errno','dead_relative_errno','sysctl_unchanged']]==['22','0','1','3','2','3','1']
add('process_sysctl_lifetime_cases',64,'per_execution;22_checks;live_inode_owner_and_status_guards;dead_held_inode_identity;dead_status_ESRCH;pathname_ENOENT;relative_ESRCH;sysctl_alias_data_and_offsets_unchanged',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function=='always_delete_dentry':assert actual==0
 elif function in fresh:assert actual>0
 else:assert actual==({'__x64_sys_getuid':1027,'__x64_sys_geteuid':771}[function])
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  assert actual==0 if function=='always_delete_dentry'else actual>=64
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==6
add('closed_component_descriptors',6,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name)
assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,v in enumerate(prepared,2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs)
add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'one_initial_failed_native;one_final_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
