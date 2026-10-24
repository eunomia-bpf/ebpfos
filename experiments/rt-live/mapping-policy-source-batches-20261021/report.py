#!/usr/bin/env python3
"""Check mapping-accounting source closure, actual calls and native memory totals."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-mapping-policy-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'vm_stat_account','shmem_file_open'};control={'generic_file_open'};published=fresh|control;refused={'vm_get_page_prot','vma_set_page_prot','vma_wants_writenotify','vma_needs_dirty_tracking'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=published|old
prepared=value('functions.json.gz');assert len(prepared)==7 and {v['function']for v in prepared if v['status']=='emitted'}==published
for v in prepared:
 if v['function']=='vm_get_page_prot':assert v['reason']=='native-entry: no_entry_trace_site'
 elif v['function']=='vma_set_page_prot':assert "extern 'vm_get_page_prot'"in v['reason']
 elif v['function']in refused:assert "extern 'inode_to_bdi'"in v['reason']
 add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
root='guest-current/';check_plan(value(root+'plan.json.gz'),r/'guest-current')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==published|refused and commands[2]['partial']is True
for function in published:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function in refused:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','mapped_pages','hole_pages','restored_pages','shared_byte','private_byte','unlinked']]==['33','0','7','6','0',str(index+1),str(index+2),'0']
add('mapping_accounting_cases',64,'per_execution;33_checks;seven_mapped_pages;one_page_hole;all_pages_retired;shared_and_private_bytes;protection_changes;unlinked_open_inode',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);wanted=771 if function in old else 4028 if function=='vm_stat_account'else 414 if function=='shmem_file_open'else 0;assert actual==wanted
 add(function+'_actual_calls',actual,'observed_compiled_entry_calls;generic_file_open_export_is_existing_and_cold',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [3,4,8,9]:
 pid=commands[index]['pid']
 for function,wanted in [('vm_stat_account',714 if index in [4,9]else 10),('shmem_file_open',65 if index in [4,9]else 1)]:
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==v['tgid']==str(pid));assert actual==wanted
  add('command_'+str(index)+'_'+function,actual,'actual_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5
add('closed_component_descriptors',5,'descriptors',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(published):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if function=='generic_file_open'and any(v['function']=='shmem_file_open'for v in exported):continue
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
 if function=='shmem_file_open':
  members=[v for v in exported if v['function']in {'shmem_file_open','generic_file_open'}];assert len(members)==2 and all(int(v['btf_id'])>0 for v in members)and len({v['btf_id']for v in members})==2
  add('shmem_component_typed_members',2,'one_BPF_object;root_and_compiled_generic_file_open_member;both_admitted',str(path.relative_to(r)))
for phase,selected,admitted in [('pipeline',5,1),('closure-pipeline',7,4)]:
 assert value(phase+'/summary.json.gz')==dict(selected=selected,compiled=selected,admitted=admitted)
 source=value(phase+'/verified.json.gz');assert len(source)==selected and sum(v['verdict'].get('admitted')is True for v in source)==admitted
 for v in source:
  verdict=v['verdict'];accepted=verdict.get('admitted')is True
  if accepted:
   assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
   add(phase+'_'+v['function']+'_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;complete_graph_admitted;entry_publication_checked_separately',phase+'/verified.json.gz')
  else:add(phase+'_'+v['function']+'_source_refusal',0,'not_admitted;unresolved_compiled_dependency',phase+'/verified.json.gz')
final={v['function']:v for v in value('closure-pipeline/verified.json.gz')};assert final['shmem_file_open']['component_imports']==['generic_file_open']and final['vm_get_page_prot']['verdict']['admitted']is True
initial={v['function']:v for v in value('closure-pipeline/independent-verified.json.gz')};assert initial['shmem_file_open']['verdict']['admitted']is False
add('shmem_file_open_verified_composed_provider',1,'generic_file_open_is_a_compiled_member;standalone_root_first_refused;complete_graph_admitted','closure-pipeline/verified.json.gz')
add('vm_get_page_prot_entry_refusal',1,'body_admitted_but_no_native_entry_trace_site;not_published','functions.json.gz')
selection=value('closure-pipeline/source-selection.json.gz');assert len(selection)==7 and {Path(v['source_c']).name for v in selection}=={'mmap.c','vma.c','shmem.c','pgprot.c','open.c'}
serials=list(r.rglob('*.serial.gz'));assert len(serials)==3
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text
 add('source_verification_boot',1,'includes_composed_provider_attempts',str(path.relative_to(r)))
moved=value('generated-client-relocations.json.gz');assert len(moved)==8 and sum(v['bytes']for v in moved)==57605696
add('relocated_executable_bytes',57605696,'logical_bytes;eight_completed_RT_controllers;checked_atomic_aliases;raw_and_canonical_inputs_retained','generated-client-relocations.json.gz')
add('new_published_exports',2,'vm_stat_account_and_shmem_file_open;generic_file_open_and_UID_entries_are_existing_controls','functions.json.gz')
add('all_recorded_kvm_boots',len(serials)+2,'all_source_and_provider_verifications_plus_separate_native_compiled_pair','closure-pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
