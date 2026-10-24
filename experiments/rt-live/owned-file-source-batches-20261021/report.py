#!/usr/bin/env python3
"""Check original-C state callbacks and atomic refusal of an unverified pointer store."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-owned-file-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'generic_file_open','null_lseek'};refused='simple_open';reason='pointer store: stored value is not a BTF pointer';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==3 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
assert next(v for v in prepared if v['function']==refused)['reason']==reason
for v in prepared:add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
tags=(['guest-callers']if(r/'guest-callers').is_dir()else[])+['guest-atomic'];comparisons=total_calls=0
for tag in tags:
 root=tag+'/';check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
 atomic=tag=='guest-atomic';shift=3 if atomic else 0;link=2+shift
 assert len(commands)==12+shift and all(v['errno']==(-125 if atomic and i==2 else 0)for i,v in enumerate(commands))
 for index,wanted in [(0,old),(link,allnames),(6+shift,set()),(7+shift,allnames),(11+shift,set())]:
  assert set(commands[index]['active'])==wanted;add(tag+'_command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[link]['bindings']==commands[7+shift]['bindings']and commands[0]['bindings']==[v for v in commands[link]['bindings']if v['function']in old]
 if atomic:
  refused_batch=commands[2];assert refused_batch['bindings']==commands[0]['bindings']and refused_batch['partial']is False and not refused_batch['recovery_pending']
  assert commands[4]['bindings']==commands[0]['bindings']and all(v['calls']==0 for v in commands[4]['counts']if v['function']in fresh)
  outcomes={v['function']:v for v in refused_batch['functions']};assert set(outcomes)==fresh|{refused}and all(not v['applied']for v in outcomes.values())
  assert all(outcomes[v]['errno']==-125 and outcomes[v]['reason']=='component_incomplete'for v in fresh)
  add('complete_batch_refused_without_selection',len(outcomes),'three_exports;resident_UID_bindings_preserved;new_counters_zero',name)
 outcomes={v['function']:v for v in commands[link]['functions']};assert set(outcomes)==fresh|{refused}and commands[link]['partial']is True
 for function in fresh:
  v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']==('resident'if atomic else'current_image_verified')
 v=outcomes[refused];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):
  assert v['case']==str(index)and[v[k]for k in ['checks','errors','device_seeks','sparse_size','hole','shared_position','unlinked']]==['44','0','9','4294975488','0','4294975488','0']
  assert int(v['tail'])==int(v['retained_tail'])==index+1
 add(tag+'_file_state_cases',64,'per_execution;44_checks;nine_null_full_zero_seeks;4_GiB_sparse_file;hole_tail_shared_position;held_unlinked_inode;mapping_survives_close',name)
 for phase in (['refused','first','restored']if atomic else['first','restored']):
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(tag+'_console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 for phase in ['first','restored']:
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
  add(tag+'_process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
 for function in sorted(allnames):
  actual=sum(int(v['calls'])for v in counts if v['function']==function);wanted=771 if function in old else 1152 if function=='null_lseek'else 0;assert actual==wanted
  add(tag+'_'+function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
  if function=='null_lseek':total_calls+=actual
 name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
 for index in [4+shift,9+shift]:
  pid=commands[index]['pid'];actual=sum(int(v['calls'])for v in pid_counts if v['function']=='null_lseek'and v['pid']==v['tgid']==str(pid));assert actual==576
  add(tag+'_command_'+str(index)+'_null_lseek_calls',actual,'actual_console_parent_entries;64_cases_nine_seeks',name)
 if atomic:assert not any(v['function']in fresh and v['pid']==str(commands[3]['pid'])and int(v['calls'])for v in pid_counts)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
 add(tag+'_closed_component_descriptors',4,'descriptors',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7+int(atomic)and all(v['equal']for v in diffs);comparisons+=len(diffs);add(tag+'_native_comparisons',len(diffs),'separate_native_matching_outputs',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(tag+'_'+arm,identity,'executed_kernel_identity',name)
root='guest-atomic/'
for function in sorted(fresh):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
source=value('pipeline/independent-verified.json.gz');assert len(source)==3 and {v['function']for v in source}==fresh|{refused}
selection=value('pipeline/source-selection.json.gz');assert len(selection)==3 and len({v['source_c']for v in selection})==3
assert {Path(v['source_c']).name for v in selection}=={'libfs.c','open.c','mem.c'}
for v in source:
 verdict=v['verdict'];log=verdict['verifier_log'];matched=re.search(r'processed (\d+) insns \(limit 1000000\)',log);assert matched
 if v['function']==refused:
  assert verdict['admitted']is False and verdict['load_verification']=='verifier_failure'and verdict['own_body_verdict']=='rejected'and verdict['rc']==-13 and reason in log and 'R1=scalar()'in log
  add(refused+'_independent_source_refusal',int(matched[1]),'processed_instructions;loaded_private_data_is_scalar;typed_pointer_store_refused','pipeline/independent-verified.json.gz')
 else:
  assert verdict['admitted']is True and verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted'
  add(v['function']+'_independent_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','pipeline/independent-verified.json.gz')
serials=list((r/'pipeline/verify/kvm').glob('*.serial.gz'));assert len(serials)==1
serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
add('new_verified_exports',2,'original_C_ABIs;one_pointer_store_refused;resident_UID_bindings_preserved','functions.json.gz')
add('independent_source_kvm_boots',1,'three_roots_three_C_TUs','pipeline/verify/kvm/named-source-list.serial.gz')
add('all_recorded_kvm_boots',1+2*len(tags),'source_admission_plus_separate_native_compiled_pairs','pipeline/verify/kvm/named-source-list.serial.gz')
add('total_native_comparisons',comparisons,'separate_native_matching_outputs','guest-atomic/differential.json.gz')
add('total_null_lseek_calls',total_calls,'actual_compiled_calls_across_recorded_named_boots','guest-atomic/compiled/session-0/call-counts.csv.gz')
if(r/'generated-client-relocations.json.gz').exists():
 moved=value('generated-client-relocations.json.gz');assert len(moved)==8 and all(v['source_is_symlink']for v in moved)
 add('relocated_executable_bytes',sum(v['bytes']for v in moved),'logical_bytes;eight_completed_generated_controllers;paths_content_modes_preserved','generated-client-relocations.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
