#!/usr/bin/env python3
"""Check incomplete-batch isolation, unused-program retirement and a live retry."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-incomplete-live-task-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
root='shared/';check_plan(value(root+'plan.json.gz'),r/'shared');states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'};active=states|getters
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==26 and all(v['errno']==(-125 if index==5 else 0)for index,v in enumerate(commands))
for index,wanted in [(0,states),(1,states),(5,states),(6,states),(9,states),(10,states),(13,active),(18,set()),(19,active),(22,set()),(24,set()),(25,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for index in [0,1,13]:
 assert not commands[index]['partial']and len(commands[index]['functions'])==2
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert commands[13]['bindings']==commands[19]['bindings']
spawn=commands[2];assert spawn['ready']and spawn['pid']>0
views=spawn['inherited_views'];assert [v['history']for v in views]==[1,2]
for version,view in enumerate(views,1):assert {v['function']for v in view['bindings']}==states and all(v['version']==version for v in view['bindings'])
for index in [4,8,12,15]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
assert commands[17]['children_drained']and commands[17]['wait_status']==0
for index in [3,7,11,14,16,20]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
failed=commands[5];assert failed['history_depth']==commands[1]['history_depth']and failed['bindings']==commands[1]['bindings']
outcomes={v['function']:v for v in failed['functions']};assert set(outcomes)==getters|{'__task_pid_nr_ns'}and all(not v['applied']for v in outcomes.values())
for function in getters:
 v=outcomes[function];assert v['errno']==-125 and v['reason']=='component_incomplete'and v['stage']=='current_image_verified'
v=outcomes['__task_pid_nr_ns'];assert v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'and v['preparation_stage']=='assembly-requirements'and 'CALL64pcrel32'in v['preparation_reason']
assert commands[6]['bindings']==commands[1]['bindings']and commands[10]['bindings']==commands[1]['bindings']
cold=commands[9];assert cold['detached_observers']==2 and len(cold['retired'])==2 and all(v['function']in getters and v['version']==1 for v in cold['retired'])
cold_ids={v['program_id']for v in cold['retired']};assert len(cold_ids)==2
for v in commands[6]['counts']:
 if v['function']in getters:assert v['version']==1 and v['calls']==0
before_retire=commands[6]['programs'];assert len(before_retire)==6 and all(v['resident']and v['lookup_errno']==0 for v in before_retire)
after_retire=commands[10]['programs'];assert len(after_retire)==6
for v in after_retire:assert (not v['resident']and v['lookup_errno']==-2)if v['program_id']in cold_ids else(v['resident']and v['lookup_errno']==0)
add('unused_credential_programs_retired',2,'verified_but_never_published;zero_calls;ENOENT_while_four_state_programs_and_old_views_remain_live',root+'compiled/session-0/commands.jsonl.gz')
name=root+'native/probe.csv.gz';assert table(name)==[dict(cases='64',groups='2',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
name=root+'compiled/first.csv.gz';assert read(name)==read(root+'native/probe.csv.gz');add('parent_cases',64,'separate_native_matching_rounds;two_groups_share_fs_struct;parent_state_preserved',name)
for phase in ['release','restored-getters']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/release.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='2',errors='0')
 add('credential_'+phase,64,'separate_native_matching_cases;new_batch_reached_by_later_callers',name)
before={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/before.csv.gz')};after={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/after.csv.gz')};assert set(before)==set(after)=={0,1}
workers={};live_progress=0
for slot in range(2):
 name=root+f'native/group-{slot}.csv.gz';native=table(name);assert len(native)==64
 for index,v in enumerate(native):assert v==dict(case=str(index),checks='22',errors='0',shared_mask='1',private_personality='1',shared_inode='1',held_unlinked_bytes='1')
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');add('group_'+str(slot)+'_fixed_rounds',64,'22_checks_each;shared_mask_inode_and_held_unlinked_bytes;private_personality',name)
 name=root+f'compiled/live-{slot}.csv.gz';live=table(name);assert len(live)==1;live={k:int(x)for k,x in live[0].items()};workers[slot]=live
 assert live['slot']==slot and live['pid']==live['pgrp']and live['errors']==0
 assert live['begin_ns']<=before[slot]['read_ns']<=commands[4]['checked_ns']<=after[slot]['read_ns']<=commands[15]['checked_ns']<=live['end_ns']
 assert 0<before[slot]['iterations']<after[slot]['iterations']<=live['iterations']
 delta=after[slot]['iterations']-before[slot]['iterations'];live_progress+=delta
 add('group_'+str(slot)+'_publication_window_progress',delta,'completed_live_iterations_between_snapshots_enclosing_verified_batch_link;mask_and_flags_checked_each_iteration',root+'compiled/after.csv.gz')
 add('group_'+str(slot)+'_total_live_iterations',live['iterations'],'completed_mask_personality_and_credential_checks;private_flags_preserved_until_release',name)
 native_live=table(root+f'native/live-{slot}.csv.gz');assert len(native_live)==1 and int(native_live[0]['iterations'])>0 and native_live[0]['errors']=='0'
 assert int(native_live[0]['pid'])==int(native_live[0]['pgrp']);add('native_group_'+str(slot)+'_live_iterations',native_live[0]['iterations'],'separate_native_semantic_oracle;iteration_totals_are_not_a_performance_comparison',root+f'native/live-{slot}.csv.gz')
stages={phase:{int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+phase+'.csv.gz')}for phase in ['before','refused','retired','after']}
for slot in range(2):
 for first,last,job_before,job_after in [('before','refused',4,8),('refused','retired',8,12),('retired','after',12,15)]:
  begin=stages[first][slot];end=stages[last][slot];assert begin['read_ns']<=commands[job_before]['checked_ns']<=end['read_ns']<=commands[job_after]['checked_ns']
  delta=end['iterations']-begin['iterations'];assert delta>0;add('group_'+str(slot)+'_'+first+'_to_'+last,delta,'checked_live_iterations_around_complete_refusal_unused_program_retirement_or_successful_retry',root+'compiled/'+last+'.csv.gz')
add('all_publication_window_progress',live_progress,'sum_of_completed_worker_iterations_between_before_after_snapshots','shared/compiled/after.csv.gz')
window=max(v['read_ns']for v in after.values())-min(v['read_ns']for v in before.values());add('publication_observation_window',window,'nanoseconds;includes_refusal_unused_program_retirement_retry_snapshots_and_control;not_switch_latency_or_call_cost','shared/compiled/after.csv.gz')
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;iterations=live['iterations'];pid=live['pid'];assert parents[pid]==spawn['pid']
 assert by_pid[pid]=={('__x64_sys_umask',version):128+iterations,('__x64_sys_personality',version):66+iterations}
 add('group_'+str(slot)+'_selected_generation',version,'only_assigned_state_generation_executes;late_credential_batch_absent_from_pinned_old_view',name)
for function in getters:
 seen={pid:v[(function,2)]for pid,v in by_pid.items()if(function,2)in v}
 assert seen=={commands[16]['pid']:128,commands[20]['pid']:128}
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,version)for v in active for version in [1,2]};assert {(v['function'],int(v['version']))for v in counts}==expected;all_calls=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);pid_calls=sum(v.get(key,0)for v in by_pid.values());assert calls==pid_calls and (calls==0 if key[0]in getters and key[1]==1 else calls>0);all_calls+=calls
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries;per_PID_table_separates_workers_parent_and_later_callers',name)
add('all_compiled_entry_calls',all_calls,'all_observed_entries;no_performance_credit_for_different_iteration_totals',name)
name=root+'compiled/session-0/sample-misses.csv.gz';misses=table(name);assert len(misses)==8 and all(v['recursion_misses']=='0'for v in misses)
retired=commands[24];assert retired['detached_observers']==6 and len(retired['retired'])==6;ids={v['program_id']for v in retired['retired']};assert len(ids)==6
assert not(ids&cold_ids);ids|=cold_ids
programs=commands[25]['programs'];assert len(programs)==8 and {v['program_id']for v in programs}==ids and all(not v['resident']and v['lookup_errno']==-2 for v in programs);add('retired_program_IDs',8,'all_ID_lookups_ENOENT;old_views_unused_candidates_and_retried_credential_batch;no_recursion_misses',root+'compiled/session-0/commands.jsonl.gz')
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 assert next(int(v['btf_id'])for v in exports if v['function']==function)>0
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit;verified_before_publication',str(log.relative_to(r)))
assert {v:len(values)for v,values in loads.items()}=={v:2 for v in active}
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'parent_summary_two_late_credential_outputs_and_two_fixed_group_tables',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('all_recorded_kvm_boots',2,'separate_native_and_compiled_guests','shared')
add('new_function_names',0,'previously_admitted_original_C;new_complete_refusal_unused_program_retirement_and_live_retry;no_new_algorithm_or_benefit_measurement','shared')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
