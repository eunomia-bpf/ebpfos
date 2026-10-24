#!/usr/bin/env python3
"""Separate closed-library admission from unavailable Linux-entry publication."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-integer-parsing-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';catalog=value(name);names={v['function']for v in catalog}
assert len(catalog)==7 and all(v['status']=='compiled'and'site'not in v for v in catalog)
for v in catalog:add(v['function'],v['status'],'closed_member_library;no_native_entry_offer',name)
name='member-definitions.csv.gz';definitions=table(name);assert len(definitions)==25
assert sum(v['symbol_type']=='T'for v in definitions)==7
assert all(v['symbol_type']==('T'if v['component']==v['function']else't')for v in definitions)
add('internal_member_definitions',18,'private_definitions_across_seven_libraries;shared_data_linkage_preserved',name)
name='pre-convention-wave-3/15390/component/provider-imports-0-0.log.gz';assert'incompatible logical source prototype: _kstrtoull'in read(name);add('initial_call_convention',1,'compiler_refusal_before_guest;full_source_and_physical_types_matched',name)
name='pre-export-wave-3/15390/component/provider-imports-0-0.log.gz';assert'incompatible compiled packet transport: _kstrtoull'in read(name);add('missing_export_argument_layout',1,'compiler_refusal_before_guest;existing_layout_retained_in_export_scope',name)
name='pre-private-wave-4/15404/component/provider-imports-0-0.log.gz';assert'ambiguous compiled provider: _kstrtoull'in read(name);add('overlapping_member_names',1,'compiler_refusal_before_guest;imported_function_bodies_now_private',name)
name='packet-controls-export/summary.json.gz';controls=value(name);assert len(controls['checks'])==22 and controls['host_return_state_pairs']==1542 and controls['kvm']is False
add('compiler_controls',22,'host_controls_including_source_layout_and_argument_storage_refusals;not_KVM',name)
add('compiler_host_return_state_pairs',1542,'host_diagnostic_pairs;not_Linux_entry_execution',name)
for phase in ['preparation-label-run','guest-checked']:
 root=phase+'/';name=root+'compiled/member-admissions.csv.gz';admissions=table(name)
 assert len(admissions)==14 and {v['function']for v in admissions}==names
 for function in names:assert sum(v['function']==function for v in admissions)==2
 assert all(v['load_rc']=='0'and v['descriptor_open']==v['descriptor_closed']=='1'for v in admissions)
 add(phase+'_library_loads',14,'L1_admissions_and_descriptor_closes;syscall_program_context;no_body_invocation',name)
 logs=list((r/root/'compiled').glob('member-*.verifier.gz'));assert len(logs)==14
 for log in sorted(logs):
  name=str(log.relative_to(r));matches=re.findall(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matches
  add(phase+'_'+log.stem,int(matches[-1]),'L1_processed_instructions;unchanged_1000000_limit',name)
 name=root+'differential.json.gz';diff=value(name);assert len(diff)==7 and all(v['equal']for v in diff)
 add(phase+'_native_comparisons',7,'separate_native_matching_files;libraries_not_invoked',name)
name='initial-native-rejection/native/launch.rc.gz';assert read(name).strip()=='3';add('initial_native_fixture',1,'native_boot_only;zero_length_oom_score_adj_write_returns_EINVAL;compiled_arm_not_launched',name)
assert not(r/'initial-native-rejection/compiled-command.json.gz').exists()
name='preparation-label-run/compiled/session-0/commands.jsonl.gz';previous=[json.loads(v)for v in read(name).splitlines()]
bad=next(v for v in previous[2]['functions']if v['function']=='_parse_integer_fixup_radix')
assert bad['preparation_reason']=='native-entry: no_entry_trace_site'
add('initial_catalog_label',1,'incorrect_radix_refusal_label_corrected_from_actual_compiler_output;library_admissions_unchanged',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];old={'__x64_sys_getuid','__x64_sys_geteuid'}
assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,old),(6,set()),(7,old),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_framework_bindings',name)
assert commands[0]['bindings']==commands[2]['bindings']==commands[7]['bindings']
assert {v['function']for v in commands[2]['functions']}==names
for v in commands[2]['functions']:
 expected='native-entry: replacement_result_not_scalar_or_void'if v['function']=='_parse_integer_fixup_radix'else'native-entry: no_entry_trace_site'
 assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['preparation_reason']==expected
 add(v['function'],0,'unpublished;'+expected,name)
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','signed_inputs','unsigned_inputs','accepted','invalid','overflow','signed_restored','unsigned_restored']]==['141','0','32','11','17','20','6','1','1']
add('integer_state_cases',64,'per_execution;43_inputs_and_141_checks;radix_sign_range_truncation_embedded_NUL;failed_writes_preserve_state;originals_restored',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==old
for function in sorted(old):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==771;add(function,actual,'actual_preexisting_UID_export_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==2;add('closed_framework_descriptors',2,'preexisting_UID_components',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert'Linux version 7.1.8 'in version and'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
for phase in ['initial-native-rejection','preparation-label-run','guest-checked']:
 for arm in ['native','compiled']:
  name=phase+'/'+arm+'-command.json.gz'
  if(r/name).exists():add('kvm_boot',1,phase+'_'+arm,name)
add('final_run_kvm_boots',2,'separate_native_and_compiled_boots',root+'differential.json.gz')
add('all_recorded_kvm_boots',5,'one_initial_native_boot_and_two_native_compiled_pairs',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
