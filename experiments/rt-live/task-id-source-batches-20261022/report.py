#!/usr/bin/env python3
"""Check original task-state publication and preserve PID closure refusals."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-task-id-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'__x64_sys_umask','__x64_sys_personality'};resident={'__x64_sys_getuid','__x64_sys_geteuid'};recompiled={'pid_nr_ns'};published=fresh|recompiled;active=published|resident
refused={'task_active_pid_ns','__task_pid_nr_ns','__x64_sys_getpid','__x64_sys_gettid'}
prepared=value('functions.json.gz');assert len(prepared)==7 and {v['function']for v in prepared if v['status']=='emitted'}==published
assert value('pipeline/summary.json.gz')==dict(selected=5,compiled=2,admitted=2)
assert value('state-pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
for v in prepared:
 if v['function']=='task_active_pid_ns':assert v['stage']=='emit'and v['reason']=='native-entry: replacement_result_not_scalar_or_void'
 elif v['function']in refused:assert v['stage']=='assembly-requirements'and 'CALL64pcrel32'in v['reason']and 'linked scalar C register ABI'in v['reason']
 add(v['function']+'_source_preparation',v['status'],v.get('reason','original_C_prepared_for_named_verification'),'functions.json.gz')
source=value('state-pipeline/verified.json.gz');assert len(source)==2 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
attempts=value('pipeline/source-providers/attempts.json.gz');assert {v['function']for v in attempts if v['providers']==['__task_pid_nr_ns']and v['rc']==0}=={'__x64_sys_getpid','__x64_sys_gettid'}
growth=value('pipeline/source-providers/compiled.json.gz');assert len(growth)==2 and all(not v['ready']and v['stage']=='assembly-requirements'for v in growth)
add('source_growth_refusals',2,'checked_source_join_succeeds;original_preemption_call_remains_unlowered;no_verified_task_ID_replacement','pipeline/source-providers/compiled.json.gz')
guest_sets=[('guest-tasks',25,10,1152,1536)]if(r/'guest-tasks/differential.json.gz').exists()else[]
guest_sets.append(('guest-overlap',31,12,1280,1664))
all_new_calls=0
for tag,parent_checks,thread_checks,umask_calls,personality_calls in guest_sets:
 root=tag+'/';check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 for index,wanted in [(0,resident),(2,active),(6,set()),(7,active),(11,set())]:
  assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in resident]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==published|refused and commands[2]['partial']
 for function in published:
  v=outcomes[function];assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
 for function in refused:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
  assert v['preparation_stage']==('emit'if function=='task_active_pid_ns'else'assembly-requirements')
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks=str(parent_checks),errors='0',child_checks='22',child_errors='0',parent_mode='448',child_mode='509',parent_mask_preserved='1',parent_personality_preserved='1',parent_dumpable_preserved='1',thread_checks=str(thread_checks),shared_mask='1',private_personality='1')
 add('task_state_cases',64,f'per_execution;{parent_checks}_parent_22_child_{thread_checks}_thread_checks;shared_thread_umask;'+('overlapping_task_personalities'if tag=='guest-overlap'else'thread_personality_restored_before_join')+';fork_isolation;created_file_modes;native_PID_controls',name)
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_terminal_'+phase,192,'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
 for function in sorted(active):
  calls=sum(int(v['calls'])for v in counts if v['function']==function)
  if function in resident:assert calls==771
  elif function=='__x64_sys_umask':assert calls>=umask_calls
  elif function=='__x64_sys_personality':assert calls>=personality_calls
  else:assert calls==0
  add(function+'_actual_calls',calls,'observed_compiled_entries;zero_means_publication_only',name)
  if function in fresh:all_new_calls+=calls
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'all_published_descriptors_closed;rollback_restores_exact_bindings',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;actual_execution_counted_separately',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
 for function in sorted(published):
  matches=[]
  for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
   exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
   if any(v['function']==function for v in exports):matches.append((path,exports))
  assert len(matches)==1;path,exports=matches[0];assert any(v['function']==function and int(v['btf_id'])>0 for v in exports)
  path=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.read_bytes()).decode());assert matched and int(matched[1])>0
  loads=table(str(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).relative_to(r)));assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0
  add(function+'_named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(path.relative_to(r)))
serials=list(r.rglob('*.serial.gz'));assert len(serials)==2
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
add('all_recorded_kvm_boots',len(serials)+2*len(guest_sets),'two_source_guests_and_all_separate_native_compiled_pairs','.')
add('all_new_export_calls',all_new_calls,'actual_umask_and_personality_entries_across_all_recorded_pairs','.')
add('all_native_comparisons',7*len(guest_sets),'separate_native_matching_outputs_across_all_recorded_pairs','.')
add('new_published_exports',2,'original_C_stateful_syscall_entries;PID_helper_previously_published;ordinary_call_cost_and_benefit_unmeasured','functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
