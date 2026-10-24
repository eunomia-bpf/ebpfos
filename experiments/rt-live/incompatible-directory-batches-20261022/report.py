#!/usr/bin/env python3
"""Check an admitted incompatible result and a compatible retry while process views stay live."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
from runtime.transactions import check_replies
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-incompatible-directory-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
root='stable/';check_plan(value(root+'plan.json.gz'),r/'stable');states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'};active=states|getters;seek='generic_llseek_cookie'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==21 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,states),(1,states),(8,active),(13,set()),(14,active),(17,set()),(19,set()),(20,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_task_bindings',name)
for index in [0,1,8]:
 assert not commands[index]['partial']and len(commands[index]['functions'])==2
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert commands[8]['bindings']==commands[14]['bindings']
spawn=commands[2];assert spawn['ready']and spawn['pid']>0;views=spawn['inherited_views'];assert [v['history']for v in views]==[1,2]
for version,view in enumerate(views,1):assert {v['function']for v in view['bindings']}==states and all(v['version']==version for v in view['bindings'])
for index in [4,7,10]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
assert commands[12]['children_drained']and commands[12]['wait_status']==0
for index in [3,5,6,9,11,15]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
name=root+'native/probe.csv.gz';assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
assert read(root+'compiled/first.csv.gz')==read(name);add('parent_rounds',64,'two_groups_share_open_directory_and_fs_struct;parent_state_preserved',name)
for phase in ['release','restored-getters']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/release.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='2',errors='0')
 add('credential_'+phase,64,'separate_native_matching_cases;late_batch_reached_only_by_later_task_views',name)
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks=str(22+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1')
 add('group_'+str(slot)+'_fixed_rounds',64,str(22+5*slot)+'_checks;shared_inode_position_cookie_duplicate_and_mask;private_personality',name)
 name=root+f'compiled/live-{slot}.csv.gz';live=table(name);assert len(live)==1;live={k:int(x)for k,x in live[0].items()};workers[slot]=live
 assert live['slot']==slot and live['pid']==live['pgrp']and live['errors']==0 and live['iterations']>0
 native=table(root+f'native/live-{slot}.csv.gz');assert len(native)==1 and int(native[0]['iterations'])>0 and native[0]['pid']==native[0]['pgrp']and native[0]['errors']=='0'
 add('group_'+str(slot)+'_iterations',live['iterations'],'completed_shared_position_cookie_mask_and_private_flag_checks;not_a_timing_comparison',name)
assert len({v['pid']for v in workers.values()})==2
snapshots={}
for label in ['before','refused','after-global','after','linked-before','linked-after','linked-restored']:
 snapshots[label]={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+label+'.csv.gz')};assert set(snapshots[label])=={0,1}
for start,end,label in [('before','refused','incompatible_refusal'),('refused','linked-before','compatible_retry'),('before','after-global','global_publication'),('linked-before','linked-after','while_seek_linked'),('after-global','after','credential_publication')]:
 total=0
 for slot,live in workers.items():
  before=snapshots[start][slot];after=snapshots[end][slot]
  assert live['begin_ns']<=before['read_ns']<after['read_ns']<=live['end_ns']
  assert 0<before['iterations']<after['iterations']<=live['iterations'];delta=after['iterations']-before['iterations'];total+=delta
  add('group_'+str(slot)+'_'+label+'_progress',delta,'completed_shared_state_iterations_between_observed_snapshots;not_call_cost_or_switch_latency',root+'compiled/'+end+'.csv.gz')
 add(label+'_progress',total,'sum_of_group_progress;publication_and_observers_are_included',root+'compiled/'+end+'.csv.gz')
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;iterations=live['iterations'];pid=live['pid'];assert parents[pid]==spawn['pid']
 assert by_pid[pid]=={('__x64_sys_umask',version):128+iterations,('__x64_sys_personality',version):66+iterations}
 add('group_'+str(slot)+'_selected_generation',version,'only_assigned_task_state_generation_executes;late_getter_batch_absent_from_old_pinned_view',name)
for function in getters:
 assert {pid:v[(function,1)]for pid,v in by_pid.items()if(function,1)in v}=={commands[11]['pid']:128,commands[15]['pid']:128}
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,1)for v in active}|{(v,2)for v in states};assert {(v['function'],int(v['version']))for v in counts}==expected;task_calls=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls==sum(v.get(key,0)for v in by_pid.values())and calls>0;task_calls+=calls
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_task_entries;per_PID_table_separates_workers_and_control_tasks',name)
add('task_compiled_calls',task_calls,'observed_entries;no_performance_credit_for_iteration_counts',name)
name=root+'compiled/global-replies.jsonl.gz';global_replies=[json.loads(v)for v in read(name).splitlines()];assert len(global_replies)==11 and global_replies[0]['errno']==-125 and all(v['errno']==0 for v in global_replies[1:])
# Nested requests are ordinary named operations; compare their exact binding journal too.
global_commands=[dict(op='link',functions=[seek,'__x64_sys_getegid'],require_all=True,expect_errno=-125),dict(op='status',counts=True),dict(op='exec'),dict(op='link',functions=[seek],require_all=True),dict(op='exec'),dict(op='exec'),dict(op='exec'),dict(op='unlink',functions=[seek],require_all=True),dict(op='rollback'),dict(op='exec'),dict(op='unlink',functions=[seek],require_all=True)]
check_replies(global_commands,global_replies,require_bindings=True)
for index in [2,4,5,6,9]:assert global_replies[index]['children_drained']and global_replies[index]['wait_status']==0
assert global_replies[3]['functions'][0]['applied']and global_replies[3]['functions'][0]['stage']=='resident'and global_replies[3]['bindings']==global_replies[8]['bindings']
refused=global_replies[0];assert not refused['active']and not refused['bindings']and not refused['recovery_pending']
outcomes={v['function']:v for v in refused['functions']};assert set(outcomes)=={seek,'__x64_sys_getegid'}
assert outcomes[seek]==dict(applied=False,candidate=1,errno=-125,function=seek,reason='component_incomplete',stage='current_image_verified')
assert outcomes['__x64_sys_getegid']==dict(applied=False,candidate=0,errno=-91,function='__x64_sys_getegid',reason='entry_check',stage='cold_link')
assert not global_replies[1]['active']and not global_replies[1]['bindings']
assert global_replies[1]['counts']==[dict(calls=0,function=seek,version=1)]
add('admitted_incompatible_result_refusal',-91,'cold_callable_type_check;32bit_result_cannot_replace_native64bit_result;complete_batch_unpublished',name)
add('valid_prepared_seek_calls_before_retry',0,'freshly_verified_candidate_retained_but_unused_until_compatible_retry',name)
assert global_replies[3]['bindings']==[dict(candidate=1,function=seek,physical=1)]
add('compatible_retry_candidate',1,'same_retained_verified_seek_candidate;only_one_seek_program_loaded;not_a_new_generation',name)
add('global_seek_binding_restored',1,'exact_binding_restored_then_unlinked_while_both_task_generations_continue',name)
name=root+'compiled/seek.csv.gz';assert read(name)==read(root+'native/seek.csv.gz');cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='23',errors='0',task_entries='3',resumed_entries='3',rewind_entries='3',shared_position='1')
add('stable_task_directory_cases',64,'23_checks;the_same_three_live_tasks_for_all_cases;exact_set_not_relaxed',name)
name=root+'compiled/publication/call-counts-pid.csv.gz';seek_counts=table(name);assert {v['function']for v in seek_counts}=={seek}and all(v['version']=='1'and v['tgid']==v['pid']for v in seek_counts)
seek_by_pid={int(v['pid']):int(v['calls'])for v in seek_counts};assert len(seek_by_pid)==len(seek_counts)==3
assert seek_by_pid[global_replies[5]['pid']]==768
live_seek=0
for slot,live in workers.items():
 calls=seek_by_pid[live['pid']];assert calls>0;live_seek+=calls
 assert calls>=3*(snapshots['linked-after'][slot]['iterations']-snapshots['linked-before'][slot]['iterations'])
 add('group_'+str(slot)+'_compiled_seek_calls',calls,'common_globally_linked_seek_body;task_state_versions_stay_distinct;not_per_process_seek_versions',name)
add('live_group_compiled_seek_calls',live_seek,'shared_directory_calls_across_distinct_task_state_generations',name)
name=root+'compiled/publication/call-counts.csv.gz';counts=table(name);seek_total=sum(int(v['calls'])for v in counts);assert {v['function']for v in counts}=={seek}and seek_total==sum(seek_by_pid.values())
add('all_compiled_seek_calls',seek_total,'actual_global_entry_calls;includes768_separate_stable_task_directory_probe_calls',name)
name=root+'compiled/publication/entry-bytes.csv.gz';entries=table(name);assert len(entries)==5 and all(v['matched']=='1'for v in entries);add('seek_entry_readbacks',5,'direct_entry_publication_unlink_rollback_unlink_shutdown_all_match',name)
name=root+'compiled/publication/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==1
failures=[v for v in journal if v['result']!='0'];assert len(failures)==1 and failures[0]['step']=='prepare-__x64_sys_getegid-v1'and failures[0]['result']=='-91'and failures[0]['descriptor']=='-1'
add('closed_seek_descriptor',1,'global_published_graph_remains_retained_by_existing_entry_lifetime_rule;no_global_program_reclamation_claim',name)
for prefix,number in [('session-0',6),('publication',1)]:
 name=root+'compiled/'+prefix+'/sample-misses.csv.gz';misses=table(name);assert len(misses)==number and all(v['recursion_misses']=='0'for v in misses)
add('observer_recursion_misses',0,'all_seven_compiled_entry_observers',root+'compiled/publication/sample-misses.csv.gz')
retired=commands[19];assert retired['detached_observers']==6 and len(retired['retired'])==6;ids={v['program_id']for v in retired['retired']};assert len(ids)==6
programs=commands[20]['programs'];assert {v['program_id']for v in programs}==ids and all(not v['resident']and v['lookup_errno']==-2 for v in programs)
add('retired_task_program_IDs',6,'all_lookups_ENOENT_after_workers_drained;global_seek_graph_is_a_separate_retained_lifetime',root+'compiled/session-0/commands.jsonl.gz')
loads=defaultdict(list)
for prefix in ['session-0','publication']:
 for path in(r/root/'compiled'/prefix).glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active|{seek,'__x64_sys_getegid'}];assert len(functions)==1;function=functions[0]
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
  attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
  loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit;'+('negative_fixture_never_published'if function=='__x64_sys_getegid'else'verified_before_publication'),str(log.relative_to(r)))
assert {v:len(values)for v,values in loads.items()}=={v:(2 if v in states else 1)for v in active|{seek,'__x64_sys_getegid'}}
assert loads['__x64_sys_getegid']==[8]
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==6 and all(v['equal']for v in diffs);add('native_comparisons',6,'parent_summary_two_credentials_two_group_tables_and_stable_task_directory_table',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
serials=list(r.rglob('*serial.log.gz'));assert len(serials)>=2
add('all_recorded_kvm_boots',len(serials),'all_retained_native_and_compiled_guests;all_recorded_attempts','.')
add('new_function_names',0,'freshly_verified_programs_from_previously_admitted_original_C;new_complete_batch_type_refusal_retained_candidate_retry_and_execution_evidence','stable')
prior=Path('experiments/rt-live/regroup-after-exec-views-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['metric']=='paired_ratio_median'and row['baseline']=='unchanged':
  rows.append(('earlier_'+row['run']+'_per_process_ratio',row['value'],'earlier_mmap_component_only;95pct_interval='+row['low']+':'+row['high']+';not_this_test_or_kernel_image',str(prior)))
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
