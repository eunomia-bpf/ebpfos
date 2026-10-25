#!/usr/bin/env python3
"""Check incompatible replacement, unused-member retirement and old process view isolation."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-task-state-replacement-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
root='shared/';check_plan(value(root+'plan.json.gz'),r/'shared');states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'};active=states|getters
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==31
assert commands[5]['errno']==-125 and all(v['errno']==0 for i,v in enumerate(commands)if i!=5)
for index,wanted in [(0,states),(1,states),(5,states),(6,states),(9,states),(10,states),(13,states),(17,active),(22,set()),(23,active),(27,set()),(29,set()),(30,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for index in [0,1,13,17]:
 assert not commands[index]['partial']and len(commands[index]['functions'])==2
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert commands[17]['bindings']==commands[23]['bindings']
for index in [5,6,9,10]:assert commands[index]['bindings']==commands[1]['bindings']and commands[index]['history_depth']==2
assert not commands[5]['recovery_pending']and commands[5]['selection_known']
outcomes={v['function']:v for v in commands[5]['functions']};assert set(outcomes)==states
assert outcomes['__x64_sys_umask']['errno']==-91 and outcomes['__x64_sys_umask']['stage']=='cold_link'and outcomes['__x64_sys_umask']['reason']=='entry_check'
assert outcomes['__x64_sys_personality']==dict(applied=False,candidate=4,errno=-125,function='__x64_sys_personality',reason='component_incomplete',stage='current_image_verified')
counts={(v['function'],v['version']):v['calls']for v in commands[6]['counts']};assert counts[('__x64_sys_personality',3)]==0
add('incompatible_replacement_refusal',-91,'admitted_wrong32bit_result_cannot_replace_native64bit_result;whole_selection_and_history_unchanged',name)
add('unused_prepared_personality_v3_calls',0,'prepared_before_complete_replacement_refusal;never_selected',name)
spawn=commands[2];assert spawn['ready']and spawn['pid']>0
views=spawn['inherited_views'];assert [v['history']for v in views]==[1,2]
for version,view in enumerate(views,1):assert {v['function']for v in view['bindings']}==states and all(v['version']==version for v in view['bindings'])
for index in [4,8,12,16,19]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
for index in [3,7,11,14,15,18,20,24,25]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
assert commands[21]['children_drained']and commands[21]['wait_status']==0
new={v['function']:v for v in commands[13]['bindings']};assert new['__x64_sys_umask']['candidate']==5 and new['__x64_sys_umask']['version']==3 and new['__x64_sys_personality']['candidate']==6 and new['__x64_sys_personality']['version']==4
add('compatible_replacement_umask_generation',3,'later_callers_only;old_views_hold_generations1_and2',name)
add('compatible_replacement_personality_generation',4,'retired_generation3_not_reused;later_callers_only',name)
# Retire the unused, compatible member while both old views are live.
retired=commands[9];assert retired['detached_observers']==1 and len(retired['retired'])==1
unused=retired['retired'][0];assert unused['candidate']==4 and unused['function']=='__x64_sys_personality'and unused['version']==3
before={v['candidate']:v for v in commands[6]['programs']};after={v['candidate']:v for v in commands[10]['programs']};assert set(before)==set(after)==set(range(5))
assert all(v['resident']and v['lookup_errno']==0 for v in before.values())
for candidate,v in after.items():
 assert v['program_id']==before[candidate]['program_id']
 assert (not v['resident']and v['lookup_errno']==-2)if candidate==4 else(v['resident']and v['lookup_errno']==0)
add('unused_member_ID_retired_while_groups_live',1,'ID_lookup_ENOENT;four_old_state_programs_stay_resident;bindings_and_history_preserved',name)
name=root+'native/probe.csv.gz';assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
assert read(root+'compiled/first.csv.gz')==read(name);add('shared_directory_rounds',64,'two_process_groups_share_open_directory_and_permission_mask;parent_state_preserved',name)
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks=str(22+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1')
 add('group_'+str(slot)+'_fixed_rounds',64,str(22+5*slot)+'_checks;shared_inode_position_cookie_duplicate_and_mask;private_flags',name)
 name=root+f'compiled/live-{slot}.csv.gz';live=table(name);assert len(live)==1;live={k:int(x)for k,x in live[0].items()};workers[slot]=live
 assert live['slot']==slot and live['pid']==live['pgrp']and live['errors']==0 and live['iterations']>0
 native=table(root+f'native/live-{slot}.csv.gz');assert len(native)==1 and int(native[0]['iterations'])>0 and native[0]['pid']==native[0]['pgrp']and native[0]['errors']=='0'
 add('group_'+str(slot)+'_iterations',live['iterations'],'completed_directory_mask_and_private_flag_checks;not_a_performance_comparison',name)
for phase in ['later','later-restored']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/later.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='15',errors='0',private_mask='1',private_personality='1',file_modes='1')
 add('later_state_'+phase,64,'15_checks;new_view_file_modes_and_UNAME26_effects;first_run_overlaps_old_groups',name)
for phase in ['release','restored-getters']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/release.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='2',errors='0')
 add('credential_'+phase,64,'separate_native_matching_cases;fresh_batch_reached_by_later_callers',name)
snapshots={label:{int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+label+'.csv.gz')}for label in ['before','refused','retired','replaced','after']}
for start,end,label in [('before','refused','incompatible_refusal'),('refused','retired','unused_retirement'),('retired','replaced','compatible_replacement'),('replaced','after','credential_batch')]:
 total=0
 for slot,live in workers.items():
  before=snapshots[start][slot];after=snapshots[end][slot];assert live['begin_ns']<=before['read_ns']<after['read_ns']<=live['end_ns']
  assert 0<before['iterations']<after['iterations']<=live['iterations'];delta=after['iterations']-before['iterations'];total+=delta
  add('group_'+str(slot)+'_'+label+'_progress',delta,'completed_shared_state_iterations;not_call_cost_or_switch_latency',root+'compiled/'+end+'.csv.gz')
 add(label+'_progress',total,'sum_of_group_progress_between_observed_snapshots;control_and_observers_included',root+'compiled/'+end+'.csv.gz')
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;pid=live['pid'];assert parents[pid]==spawn['pid']
 assert by_pid[pid]=={('__x64_sys_umask',version):128+live['iterations'],('__x64_sys_personality',version):66+live['iterations']}
 add('group_'+str(slot)+'_retained_generation',version,'only_assigned_original_state_generation;new_replacement_and_late_getter_batch_absent',name)
for index in [14,24]:
 assert by_pid[commands[index]['pid']]=={('__x64_sys_umask',3):130,('__x64_sys_personality',4):194}
 add('later_state_command_'+str(index)+'_compiled_calls',324,'130_umask_generation3_and194_personality_generation4;64_real_file_mode_and_flag_cases',name)
for function in getters:assert {pid:v[(function,1)]for pid,v in by_pid.items()if(function,1)in v}=={commands[20]['pid']:128,commands[25]['pid']:128}
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
expected={(v,1)for v in active}|{(v,2)for v in states}|{('__x64_sys_umask',3),('__x64_sys_personality',3),('__x64_sys_personality',4)}
assert {(v['function'],int(v['version']))for v in counts}==expected;all_calls=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls==sum(v.get(key,0)for v in by_pid.values())
 assert (calls==0)if key==('__x64_sys_personality',3)else(calls>0);all_calls+=calls
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries;unused_generation3_stays_zero;per_PID_table_separates_later_callers',name)
add('all_compiled_entry_calls',all_calls,'observed_entries;no_timing_or_benefit_credit',name)
name=root+'compiled/session-0/sample-misses.csv.gz';misses=table(name);assert len(misses)==9 and all(v['recursion_misses']=='0'for v in misses)
final=commands[29];assert final['detached_observers']==8 and len(final['retired'])==8
ids={unused['program_id']}|{v['program_id']for v in final['retired']};assert len(ids)==9
programs=commands[30]['programs'];assert {v['program_id']for v in programs}==ids and all(not v['resident']and v['lookup_errno']==-2 for v in programs)
add('retired_owned_program_IDs',9,'all_final_ID_lookups_ENOENT;includes_earlier_unused_member;negative_fixture_never_owned_or_published',root+'compiled/session-0/commands.jsonl.gz')
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit;8_instruction_wrong_result_is_negative_fixture',str(log.relative_to(r)))
assert {v:len(values)for v,values in loads.items()}=={v:(4 if v in states else 1)for v in active}
assert sorted(loads['__x64_sys_umask'])==[8,26,26,26]and loads['__x64_sys_personality']==[20]*4
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'parent_summary_two_later_state_tables_two_credential_tables_and_two_group_tables',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('all_recorded_kvm_boots',2,'separate_native_and_compiled_guests','shared')
add('new_function_names',0,'newly_verified_generations_from_previously_admitted_original_C;no_new_algorithm_or_performance_measurement','shared')
prior=Path('experiments/rt-live/regroup-after-exec-views-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['metric']=='paired_ratio_median'and row['baseline']=='unchanged':rows.append(('earlier_'+row['run']+'_per_process_ratio',row['value'],'earlier_mmap_component_only;95pct_interval='+row['low']+':'+row['high']+';not_this_test_or_kernel_image',str(prior)))
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
