#!/usr/bin/env python3
"""Check shared-state version isolation and independent task-code lifetimes."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-staggered-task-state-retirement-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
# The first successful pair lacked the final explicit post-close progress request.
# Keep it as evidence, then check the refined pair rather than replacing raw output.
for arm,count in [('shared',8),('retained',9)]:
 check_plan(value(arm+'/plan.json.gz'),r/arm);diffs=value(arm+'/differential.json.gz');assert len(diffs)==count and all(v['equal']for v in diffs)
 add(arm+'_native_comparisons',count,'separate_native_and_compiled_guests;initial_pair_retained',arm+'/differential.json.gz')
 for guest in ['native','compiled']:
  name=arm+'/'+guest+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm+'_'+guest,identity,'executed_kernel_identity',name)
root='retained/';states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'};active=states|getters
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==33 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,states),(1,states),(5,states),(6,active),(10,active),(12,active),(13,active),(18,active),(19,active),(24,active),(25,set()),(26,active),(29,set()),(31,set()),(32,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for index in [0,1,5,6]:
 assert not commands[index]['partial']and len(commands[index]['functions'])==2
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert commands[6]['bindings']==commands[26]['bindings'];add('exact_binding_rollback',4,'same_candidates_and_versions',name)
for index in [10,12,13,18,19]:assert commands[index]['bindings']==commands[6]['bindings']and commands[index]['history_depth']==0
spawn=commands[2];assert spawn['ready']and spawn['pid']>0
views=spawn['inherited_views'];assert [v['history']for v in views]==[1,2]
for version,view in enumerate(views,1):assert {v['function']for v in view['bindings']}==states and all(v['version']==version for v in view['bindings'])
for index in [4,9,15,21]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
for index in [3,7,8,11,14,16,17,20,22,27]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
assert commands[23]['children_drained']and commands[23]['wait_status']==0
for index,targets in [(12,{0,1}),(18,{2,3}),(31,{4,5,6,7})]:
 assert commands[index]['detached_observers']==len(targets)and {v['candidate']for v in commands[index]['retired']}==targets
programs={index:{v['candidate']:v for v in commands[index]['programs']}for index in [13,19,24,32]}
ids={v['program_id']for v in programs[13].values()};assert len(ids)==8
for index,retired in [(13,{0,1}),(19,{0,1,2,3}),(24,{0,1,2,3}),(32,set(range(8)))]:
 assert set(programs[index])==set(range(8))and {v['program_id']for v in programs[index].values()}==ids
 for candidate,v in programs[index].items():
  assert v['resident']==(candidate not in retired)
  expected=-2 if candidate in({0,1}if index==19 else retired)else 0
  assert v['lookup_errno']==expected
add('exited_group_program_IDs_gone',2,'ENOENT_while_second_group_and_current_selection_remain_live',name)
add('survivor_program_IDs_retained_without_producer_FDs',2,'FDs_and_observers_closed;kernel_ID_lookup_succeeds;subsequent_explicit_progress_request_passes',name)
add('old_IDs_gone_after_final_group_drains',4,'ENOENT_after_join;current_generation3_still_resident',name)
add('final_owned_program_IDs_gone',8,'all_ID_lookups_ENOENT_after_final_retirement',name)
name=root+'compiled/stopped.csv.gz';assert table(name)==[dict(slot='0',reaped='1',survivor_ready='1')]
name=root+'compiled/pinned.csv.gz';assert table(name)==[dict(checks='3',errors='0')]
add('explicit_post_producer_close_progress',1,'control_reads_iteration_counter_after_close_and_waits_for_a_later_completed_survivor_iteration',name)
name=root+'native/probe.csv.gz';assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
assert read(root+'compiled/first.csv.gz')==read(name);add('shared_directory_rounds',64,'shared_open_description_and_permission_mask;parent_state_preserved',name)
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks=str(22+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1')
 add('group_'+str(slot)+'_fixed_rounds',64,str(22+5*slot)+'_shared_directory_mask_and_private_flag_checks',name)
 name=root+f'compiled/live-{slot}.csv.gz';live=table(name);assert len(live)==1;live={k:int(v)for k,v in live[0].items()};workers[slot]=live
 assert live['slot']==slot and live['pid']==live['pgrp']and live['errors']==0 and live['iterations']>0
 native=table(root+f'native/live-{slot}.csv.gz');assert len(native)==1 and int(native[0]['iterations'])>0 and native[0]['pid']==native[0]['pgrp']and native[0]['errors']=='0'
 add('group_'+str(slot)+'_iterations',live['iterations'],'completed_shared_directory_scan_position_duplicate_mask_and_flag_checks;not_a_timing_measurement',name)
assert max(v['begin_ns']for v in workers.values())<min(v['end_ns']for v in workers.values())and workers[0]['end_ns']<workers[1]['end_ns']
snapshots={label:{int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+label+'.csv.gz')}for label in ['before','both','survivor','after']}
for slot,live in workers.items():
 for label in ['before','both']:
  v=snapshots[label][slot];assert live['begin_ns']<=v['read_ns']<live['end_ns']and 0<v['iterations']<=live['iterations']
 delta=snapshots['both'][slot]['iterations']-snapshots['before'][slot]['iterations'];assert delta>0
 add('group_'+str(slot)+'_replacement_and_batch_progress',delta,'completed_shared_state_iterations;publication_controls_and_observers_included',root+'compiled/both.csv.gz')
for label in ['survivor','after']:
 assert snapshots[label][0]['iterations']==workers[0]['iterations']and snapshots[label][0]['read_ns']>workers[0]['end_ns']
 v=snapshots[label][1];assert workers[1]['begin_ns']<v['read_ns']<workers[1]['end_ns']and v['iterations']<workers[1]['iterations']
delta=snapshots['after'][1]['iterations']-snapshots['survivor'][1]['iterations'];assert delta>0
add('survivor_progress_after_other_generation_freed',delta,'completed_iterations_between_two_snapshots_after_group0_reaped_and_its_IDs_disappeared',root+'compiled/after.csv.gz')
for phase in ['later','later-survivor','later-restored']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/later.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='15',errors='0',private_mask='1',private_personality='1',file_modes='1')
 add('later_state_'+phase,64,'15_checks;new_generation3_file_modes_and_UNAME26_flags',name)
name=root+'compiled/release.csv.gz';assert read(name)==read(root+'native/release.csv.gz');assert table(name)==[dict(case=str(i),checks='2',errors='0')for i in range(64)]
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;pid=live['pid'];assert parents[pid]==spawn['pid'];counts=by_pid[pid];assert set(counts)=={(v,version)for v in states}
 if slot==0:assert counts=={('__x64_sys_umask',1):128+live['iterations'],('__x64_sys_personality',1):66+live['iterations']}
 else:
  # The two observers detach sequentially while this group still executes.
  for function,base in [('__x64_sys_umask',128),('__x64_sys_personality',65)]:assert base+snapshots['after'][1]['iterations']<=counts[(function,2)]<=base+1+live['iterations']
 add('group_'+str(slot)+'_retained_generation',version,'only_assigned_state_generation;v2_counters_stop_at_observer_removal_before_task_exit',name)
for index in [7,16,27]:assert by_pid[commands[index]['pid']]=={('__x64_sys_umask',3):130,('__x64_sys_personality',3):194}
for function in getters:assert {pid:v[(function,1)]for pid,v in by_pid.items()if(function,1)in v}=={commands[22]['pid']:128}
add('later_generation3_calls',972,'three_64_case_executions;130_umask_and194_personality_each',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,1)for v in active}|{(v,version)for v in states for version in [2,3]}
assert {(v['function'],int(v['version']))for v in counts}==expected;total=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls>0 and calls==sum(v.get(key,0)for v in by_pid.values());total+=calls
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'observed_entries;v1_complete;v2_lower_bound_after_observers_detach_while_survivor_runs',name)
add('all_observed_compiled_entries',total,'not_all_v2_calls;ordinary_call_cost_and_switch_latency_not_measured',name)
name=root+'compiled/session-0/sample-misses.csv.gz';misses=table(name);assert len(misses)==8 and all(v['recursion_misses']=='0'for v in misses)
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(log.relative_to(r)))
assert {v:len(x)for v,x in loads.items()}=={v:3 if v in states else 1 for v in active}
assert loads['__x64_sys_umask']==[26]*3 and loads['__x64_sys_personality']==[20]*3
add('recorded_KVM_boots',4,'initial_pair_plus_refined_pair_with_explicit_post_close_progress','retained')
add('new_function_names',0,'freshly_verified_generations_of_already_linked_original_C;no_new_algorithm','retained')
prior=Path('experiments/rt-live/regroup-after-exec-views-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['metric']=='paired_ratio_median'and row['baseline']=='unchanged':rows.append(('earlier_'+row['run']+'_per_process_ratio',row['value'],'earlier_mmap_component_only;95pct_interval='+row['low']+':'+row['high']+';not_this_test_or_image',str(prior)))
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(native_comparisons=17,refined_compiled_entries=total,program_IDs_retired=8,survivor_progress_after_other_group_freed=delta)))
