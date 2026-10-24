#!/usr/bin/env python3
"""Read actual publication and folio callback calls, keeping cold exports separate."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-empty-directory-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
prepared=value('functions.json.gz');fresh={'empty_dir_setattr','empty_dir_listxattr','noop_dirty_folio'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
refusals={'empty_dir_readdir':'image-link: 7','empty_dir_llseek':'emit: missing_compiled_dependency','empty_dir_lookup':'native-entry: replacement_result_not_scalar_or_void'}
assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']in refusals:assert v['reason']==refusals[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),'functions.json.gz')
root='guest-checked/';check_plan(value(root+'plan.json.gz'),r/'guest-checked')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|set(refusals)and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function,reason in refusals.items():
 v=outcomes[function];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
add('new_verified_exports',3,'independent_components;resident_credential_bindings_preserved',name)
for index in [1,3,4,5,8,9,10]:assert commands[index]['children_drained']is True and commands[index]['differential']['equal']is True
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','file_bytes','position','tail_zero','fault_errno','advice_errno']]==['4133','0','12288','37','1','14','38']
 assert [int(v[k])for k in ['first','middle','last']]==[31+index,117+index,201-index]
add('shared_file_cases',64,'per_execution;4133_checks;shared_mapping_and_pwrite_alias;forked_writer;inaccessible_page_EFAULT_preserves_bytes;disabled_madvise_ENOSYS_preserves_bytes;unmap_and_remap_reloads_same_file_data;truncate_and_extend_zero_tail;unlinked_inode_position_and_size_retained',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
expected={'empty_dir_setattr':0,'empty_dir_listxattr':0,'noop_dirty_folio':1227,'__x64_sys_getuid':771,'__x64_sys_geteuid':771}
for function,wanted in expected.items():
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==wanted
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name);parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')};owned=0
for index in [4,9]:
 pid=commands[index]['pid'];descendants={p for p,parent in parents.items()if parent==pid};assert len(descendants)==64
 root_calls=sum(int(v['calls'])for v in counts if v['function']=='noop_dirty_folio'and int(v['pid'])==int(v['tgid'])==pid);assert root_calls==449
 child_calls=[sum(int(v['calls'])for v in counts if v['function']=='noop_dirty_folio'and int(v['pid'])==int(v['tgid'])==child)for child in descendants];assert child_calls==[2]*64
 owned+=root_calls+sum(child_calls);add('command_'+str(index)+'_folio_parent_calls',root_calls,'actual_parent_entries;includes_output_work',name);add('command_'+str(index)+'_folio_child_calls',sum(child_calls),'64_observed_children;two_calls_each',name)
assert owned==1154;add('folio_workload_family_calls',owned,'actual_calls;includes_workload_output;remaining_73_calls_are_other_work_and_controller',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5
add('closed_component_descriptors',5,'descriptors',name)
for index,v in enumerate([v for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function']+'_admission',int(matched[1]),'processed_instructions;unchanged_L1_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
name='initial-native-advice/native-serial.log.gz';assert 'dirty-folio case 0 check 4116 errno 38'in read(name)
assert read('initial-native-advice/native/launch.rc.gz').strip()=='1'and not(r/'initial-native-advice/compiled-serial.log.gz').exists()
add('initial_native_madvise_failure',1,'one_native_boot;zero_completed_cases;no_compiled_boot;L1_CONFIG_ADVISE_SYSCALLS_disabled;original_failure_retained',name)
add('kvm_boots',3,'two_final_boots_and_one_failed_native_boot',root+'differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
