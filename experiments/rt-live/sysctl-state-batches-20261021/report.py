#!/usr/bin/env python3
"""Keep linked state readers intact when new offers lack closed bodies."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-sysctl-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='initial-missing-unit.json.gz';initial=value(name);assert initial['id']==14740 and initial['exists']is False and initial['guest_launches']==0
add('unavailable_retained_member',14740,'sysctl_head_grab;intake_failure_before_guest_launch',name)
name='functions.json.gz';prepared=value(name)
expected={'proc_sys_open':'image-link: 7','sysctl_head_finish':'emit: missing_compiled_dependency','proc_sys_setattr':'emit: missing_compiled_dependency','proc_sys_getattr':'emit: missing_compiled_dependency'}
assert len(prepared)==4
for v in prepared:
 assert v['status']=='native'and v['reason']==expected[v['function']]
 add(v['function'],v['status'],v['reason'],name)
for ident in [14744,14756,14757]:
 name=f'wave-final/{ident}/component/closure-selection.json.gz';selection=value(name)
 assert selection['linked']==0 and len(selection['refused'])==1
 refusal=selection['refused'][0];assert refusal['status']=='missing_compiled_dependency'
 for dependency in refusal['dependencies']:
  assert dependency['reason']=='missing_compiled_body'
  add(refusal['function'],dependency['callee'],'missing_compiled_callee;not_published',name)
name='wave-final/14752/image-link.log.gz';assert 'unmatched source storage type 40521 file'in read(name)
add('proc_sys_open_layout_refusal',1,'before_admission;source_file_layout_not_bound',name)
name='initial-native-rejection/native/launch.rc.gz';assert read(name).strip()=='4'
assert not(r/'initial-native-rejection/compiled-command.json.gz').exists()
name='initial-native-rejection/native/console.csv.gz';initial=table(name)
assert len(initial)==1 and initial[0]['errors']=='1'and initial[0]['truncate_errno']=='0'
add('initial_native_test_failure',1,'zero_length_sysctl_truncate_succeeds;refusal_expectation_corrected_before_compiled_execution',name)
root='guest-checked/';resident={'__x64_sys_getuid','__x64_sys_geteuid','always_delete_dentry','pid_delete_dentry','proc_sys_revalidate','proc_sys_delete'}
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==13 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,{'__x64_sys_getuid','__x64_sys_geteuid'}),(2,resident),(3,resident),(7,set()),(8,resident),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[3]['bindings']==commands[8]['bindings']
assert {v['function']for v in commands[3]['functions']}==set(expected)
for v in commands[3]['functions']:
 assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['preparation_reason']==expected[v['function']]
 add(v['function'],0,'framework_refused_offer;resident_bindings_unchanged;'+v['preparation_reason'],name)
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','chmod_errno','chown_errno','truncate_errno','metadata_unchanged','data_unchanged']]==['13','0','1','1','0','1','1']
add('sysctl_metadata_cases',64,'per_execution;13_checks;chmod_chown_EPERM;zero_truncate_success;inode_size_mode_owner_data_and_offsets_unchanged;timestamps_not_compared',name)
name=root+'native/maps.csv.gz';cases=table(name)
assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
add('process_and_terminal_cases',192,'native_cases_per_execution',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==resident
for function in sorted(resident):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function=='always_delete_dentry':assert actual==0
 elif function.startswith('__x64_'):assert actual==771
 else:assert actual>0
 add(function,actual,'actual_preexisting_entry_calls;new_unclosed_offers_unpublished',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [5,10]:
 for function in ['proc_sys_revalidate','proc_sys_delete']:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual>0
  add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==6
add('closed_component_descriptors',6,'resident_components;no_new_offer_loaded',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs)
add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'one_initial_failed_native;one_final_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
