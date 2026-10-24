#!/usr/bin/env python3
"""Check an offered task view remains usable across default rollback and producer removal."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict,Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-live-batch-sibling-retention-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(k,v,u,n):rows.append((k,v,u,str(r/n)))
group_counts=[0,2,31,32,33,63,64,65]
prefix_fields=[kind+'_cross_'+position for kind in ['UID','GID']for position in ['first','second','third']]
root='checked/';check_plan(value(root+'plan.json.gz'),r/'checked')
state={'__x64_sys_umask','__x64_sys_personality'};outputs={'__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};getters={'__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getgid','__x64_sys_getegid'};cpu={'__x64_sys_getcpu'};core_bundle=state|outputs|cpu;priority={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'};bundle=core_bundle|priority;active=bundle|getters;late=getters|outputs|priority
name=root+'compiled/session-0/commands.jsonl.gz';new_receipts=[json.loads(v)for v in read(name).splitlines()];assert len(new_receipts)==82 and all(v['errno']==0 for v in new_receipts)
raw_receipts=new_receipts[:36]+new_receipts[42:];assert len(raw_receipts)==76
for index in [36,39]:
 retained={v['candidate']:v for v in new_receipts[index]['programs']};assert set(retained)==set(range(35))
 for candidate,v in retained.items():assert v['resident']==(candidate not in set(range(26,35)))and v['lookup_errno']==0
for index in [37,38,40,41]:assert new_receipts[index]['children_drained']and new_receipts[index]['wait_status']==0
for phase,wanted in [('replacement-peer-progress',dict(parent_restored='1',child_progressed='1',errors='0')),('replacement-peer-kill',dict(child_zombie='1',signal='9',cleanup_ran='0',errors='0')),('replacement-peer-zombie',dict(child_zombie='1',child_frozen='1',old_versions_progressed='2',errors='0')),('replacement-peer-reap',dict(child_reaped='1',signal='9',cleanup_ran='0',errors='0'))]:
 path=root+'compiled/'+phase+'.csv.gz';assert read(path)==read(root+'native/'+phase+'.csv.gz')and table(path)==[wanted]
add('retired_program_IDs_retained_after_first_child_reaped',9,'second_executed_child_continues_queries;all_producers_and_temporary_observers_closed;first_child_frozen;both_old_versions_progress',name)
add('retired_program_IDs_retained_by_last_waitable_zombie',9,'first_child_reaped;second_waitid_WNOWAIT_and_proc_Z;child_counter_frozen;old_versions_progress',name)
add('surviving_child_lifetime_polls',new_receipts[36]['lifetime_polls'],'diagnostic_poll;not_switch_latency',name)
add('last_zombie_lifetime_polls',new_receipts[39]['lifetime_polls'],'diagnostic_poll;not_switch_latency',name)
cpu_counts={i:next(v['calls']for v in new_receipts[i]['counts']if v['function']=='__x64_sys_getcpu'and v['version']==3)for i in [36,39,42]}
assert cpu_counts[39]>cpu_counts[36]and cpu_counts[42]==cpu_counts[39]
add('CPU_v3_entries_after_first_reap',cpu_counts[39]-cpu_counts[36],'counter_snapshots_after_first_reap_and_after_peer_SIGKILL;parent_and_first_child_finished;peer_progress_control_waits_later_completed_rounds',name)
add('last_zombie_CPU_entry_counter_stable',1,'CPU_v3_counter_unchanged_from_last_SIGKILL_zombie_through_explicit_reaping',name)
all_receipts=raw_receipts[:33]+raw_receipts[36:];assert len(all_receipts)==73
zombie_status={v['candidate']:v for v in raw_receipts[33]['programs']};assert set(zombie_status)==set(range(35))
for candidate,v in zombie_status.items():assert v['resident']==(candidate not in set(range(26,35)))and v['lookup_errno']==0
for index in [34,35]:assert raw_receipts[index]['children_drained']and raw_receipts[index]['wait_status']==0
for phase,wanted in [('replacement-child-zombie',dict(child_zombie='1',child_frozen='1',old_versions_progressed='2',errors='0')),('replacement-child-reap',dict(child_reaped='1',signal='9',cleanup_ran='0',errors='0'))]:
 path=root+'compiled/'+phase+'.csv.gz';assert read(path)==read(root+'native/'+phase+'.csv.gz')and table(path)==[wanted]
add('retired_program_IDs_retained_while_first_child_waitable',9,'first_child_WNOWAIT_and_proc_Z;second_child_still_live;first_counter_frozen;old_versions_progress',name)
add('zombie_lifetime_poll_count',raw_receipts[33]['lifetime_polls'],'diagnostic_program_ID_poll;not_switch_latency_or_release_barrier',name)

full_receipts=all_receipts[:24]+all_receipts[26:31]+all_receipts[34:];assert len(full_receipts)==68
for index in [24,31,32]:assert all_receipts[index]['children_drained']and all_receipts[index]['wait_status']==0
for phase,wanted in [('replacement-fork',dict(forked='1',exec_completed='1',progress='1',errors='0')),('replacement-child-progress',dict(parent_restored='1',child_progressed='1',errors='0')),('replacement-child-kill',dict(child_zombie='1',signal='9',cleanup_ran='0',errors='0'))]:
 path=root+'compiled/'+phase+'.csv.gz';assert read(path)==read(root+'native/'+phase+'.csv.gz')and table(path)==[wanted]

receipts=full_receipts[:14]+full_receipts[16:21]+full_receipts[23:26]+full_receipts[29:];assert len(receipts)==61
offer=full_receipts[14];assert offer['op']=='offer_view'and offer['acknowledged']and offer['delivered']and offer['view_index']==2 and offer['retained_offer_leases']==0 and offer['offered_view']['bindings']==receipts[13]['bindings']
for index in [15,22,26,27]:assert full_receipts[index]['children_drained']and full_receipts[index]['wait_status']==0
for phase in ['replacement-control','replacement-after-restore','replacement-post-rollback','replacement-stop']:
 control=root+'compiled/'+phase+'.csv.gz';assert read(control)==read(root+'native/'+phase+'.csv.gz')
 expected=[dict(stopped='1',errors='0')]if phase=='replacement-stop'else[dict(running='1',progress='1',errors='0')];assert table(control)==expected
before_counts={(v['function'],int(v['version'])):int(v['calls'])for v in full_receipts[21]['counts']}
after_counts={(v['function'],int(v['version'])):int(v['calls'])for v in full_receipts[23]['counts']}
post_restore_calls=0
for function in late:
 key=(function,2 if function in getters else 4);delta=after_counts[key]-before_counts[key];assert delta>0;post_restore_calls+=delta
 add('after_default_rollback_'+function+'_entries',delta,'actual_replacement_generation_entries;foreground_replacement_callers_already_drained;retained_parent_only',name)
assert post_restore_calls>=11
add('replacement_entries_across_default_rollback',post_restore_calls,'both_counter_snapshots_after_default_rollback;control_waits_two_later_completed_parent_rounds;not_a_call_cost',name)
add('replacement_view_offer',2,'one_acknowledged_descriptor;no_sender_offer_pin_remains;ordinary_begin_checks_view',name)

ledger_commands=receipts[:12]+receipts[24:];assert len(ledger_commands)==49
temporary=set(range(26,35))
assert receipts[13]['op']=='link'and not receipts[13]['partial']and {v['function']for v in receipts[13]['functions']}==late
assert all(v['applied']and v['stage']=='current_image_verified'for v in receipts[13]['functions'])
assert [v for v in receipts[13]['bindings']if v['function']not in late]==[v for v in receipts[11]['bindings']if v['function']not in late]
assert all(v['version']==(2 if v['function']in getters else 4)for v in receipts[13]['bindings']if v['function']in late)
assert receipts[18]['op']=='rollback'and receipts[18]['bindings']==receipts[11]['bindings']and receipts[18]['history_depth']==receipts[11]['history_depth']
assert receipts[19]['bindings']==receipts[21]['bindings']==receipts[11]['bindings']
for index in [12,14,15,16,22]:assert receipts[index]['children_drained']and receipts[index]['wait_status']==0
for index in [17,23]:assert receipts[index]['running']and receipts[index]['pid']==receipts[2]['pid']
assert {v['candidate']for v in receipts[20]['retired']}==temporary and receipts[20]['detached_observers']==9
for index in [19,21]:
 programs_at={v['candidate']:v for v in receipts[index]['programs']};assert set(programs_at)==set(range(35))
 for candidate,v in programs_at.items():assert v['resident']==(index==19 or candidate not in temporary)and v['lookup_errno']==0
add('live_batch_exact_rollback',9,'previous_candidates_and_versions_restored_before_old_groups_exit;history_depth_unchanged',name)
stopped={v['candidate']:v for v in full_receipts[28]['programs']};assert set(stopped)==set(range(35))and full_receipts[28]['bindings']==receipts[11]['bindings']
for candidate,v in stopped.items():assert v['resident']==(candidate not in temporary)and v['lookup_errno']==0
child_drained={v['candidate']:v for v in all_receipts[33]['programs']};assert set(child_drained)==set(range(35))and all_receipts[33]['bindings']==receipts[11]['bindings']
for candidate,v in child_drained.items():assert v['resident']==(candidate not in temporary)and v['lookup_errno']==(-2 if candidate in temporary else 0)
add('temporary_generation_IDs_retained_after_producer_and_observer_close',9,'all_nine_lookups_succeed_with_producer_FDs_closed_and_observers_detached;task_view_continues_queries',name)
add('temporary_generation_IDs_retained_after_parent_restoration',9,'all_nine_IDs_remain_after_parent_restores_and_closes_received_capability;executed_child_keeps_inherited_view',name)
add('temporary_generation_IDs_gone_after_executed_child_reaped',9,'ENOENT_only_after_both_executed_children_reaped;old_groups_still_running',name)


all_commands=ledger_commands[:12]+ledger_commands[13:43]+ledger_commands[44:];assert len(all_commands)==47
raw_commands=all_commands[:29]+all_commands[36:];assert len(raw_commands)==40
physical_commands=raw_commands[:24]+raw_commands[29:];assert len(physical_commands)==35
transition=physical_commands[7];assert transition['op']=='exec'and transition['children_drained']and transition['wait_status']==0
exit_command=physical_commands[8];assert exit_command['op']=='exec'and exit_command['children_drained']and exit_command['wait_status']==0
commands=physical_commands[:7]+physical_commands[9:15]+physical_commands[24:26]+physical_commands[27:];assert len(commands)==23
session_name=root+'compiled/sessions.csv.gz';assert read(session_name)==read(root+'native/sessions.csv.gz');assert table(session_name)==[dict(groups='2',sessions='2',checked_join_and_setsid='1',views_reselected='0',errors='0')]
add('group_session_transition',2,'leaders_join_parent_group_then_create_distinct_sessions_without_new_view_selection',session_name)
exit_name=root+'compiled/leader-exits.csv.gz';assert read(exit_name)==read(root+'native/leader-exits.csv.gz');assert table(exit_name)==[dict(groups='2',leaders_zombie='2',siblings_progressed='2',views_reselected='0',errors='0')]
add('leaders_exited_before_batch',2,'observed_proc_stat_Z_then_sibling_progress_without_new_view_selection',exit_name)
pinned_name=root+'compiled/pinned.csv.gz';assert read(pinned_name)==read(root+'native/pinned.csv.gz');assert table(pinned_name)==[dict(groups='2',leaders_zombie='2',siblings_progressed='2',views_reselected='0',errors='0')]
for index in [17,18,19,20,26]:assert physical_commands[index]['bindings']==physical_commands[15]['bindings']and physical_commands[index]['history_depth']==0
assert physical_commands[23]['running']and physical_commands[23]['pid']==commands[2]['pid']
for index in [16,21,22]:assert physical_commands[index]['children_drained']and physical_commands[index]['wait_status']==0
for index,wanted in [(18,set(range(8))),(19,set(range(8,16)))]:
 v=physical_commands[index];assert v['detached_observers']==(8 if index==18 else 0)and {x['candidate']for x in v['retired']}==wanted
programs={index:{v['candidate']:v for v in physical_commands[index]['programs']}for index in [20,26,34]}
ids={v['program_id']for v in programs[20].values()};assert len(ids)==37
for index,dead in [(20,temporary),(26,set(range(16))|temporary),(34,set(range(37)))]:
 assert set(programs[index])==set(range(37))and {v['program_id']for v in programs[index].values()}==ids
 for candidate,v in programs[index].items():
  assert v['resident']==(candidate>=16 and index!=34 and candidate not in temporary)
  assert v['lookup_errno']==(-2 if candidate in dead else 0)
add('old_program_IDs_retained_without_producer_handles',16,'producer_FDs_closed;v1_observers_removed;v2_observers_retained_across_exec_for_call_witness;history_empty',name)
add('explicit_post_close_thread_progress',2,'control_observes_leader_Z_then_waits_for_a_later_completed_sibling_round_after_both_old_generation_producers_close',pinned_name)
add('old_program_IDs_gone_after_last_threads_exit',16,'all_old_ID_lookups_ENOENT_after_join;new_twelve_programs_still_resident',name)
assert not physical_commands[15]['partial']and {v['function']for v in physical_commands[15]['functions']}==state
assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in physical_commands[15]['functions'])
assert all(v['version']==3 for v in physical_commands[15]['bindings']if v['function']in state)
state_name=root+'compiled/state.csv.gz';assert read(state_name)==read(root+'native/state.csv.gz');assert table(state_name)==[dict(case=str(i),checks='2',errors='0')for i in range(64)]
add('replacement_state_rounds',64,'current_mask_and_personality_v3_checked_before_old_producer_closure',state_name)
for index in [24,26,27]:assert raw_commands[index]['children_drained']and raw_commands[index]['wait_status']==0
assert raw_commands[28]['running']and raw_commands[28]['pid']==physical_commands[2]['pid']
staggered=raw_commands[25];assert staggered['bindings']==physical_commands[15]['bindings']and staggered['history_depth']==0
middle={v['candidate']:v for v in staggered['programs']};assert set(middle)==set(range(37))and {v['program_id']for v in middle.values()}==ids
for candidate,v in middle.items():assert v['resident']==(candidate>=16 and candidate not in temporary)and v['lookup_errno']==(-2 if candidate<8 or candidate in temporary else 0)
for file,wanted in [('stopped',dict(slot='0',reaped='1',survivor_progressed='1',parent_handoff_closed='1',views_reselected='0',errors='0')),('survivor',dict(exited_group_stable='1',survivor_progressed='1',views_reselected='0',errors='0'))]:
 control_name=root+'compiled/'+file+'.csv.gz';assert read(control_name)==read(root+'native/'+file+'.csv.gz');assert table(control_name)==[wanted]
add('middle_lifetime_polls',staggered['lifetime_polls'],'diagnostic_wait_ends_with_other_group_old_IDs_present;not_a_drain_acknowledgement_or_switch_latency',name)
add('first_group_program_IDs_gone_before_survivor_exit',8,'ENOENT_after_last_thread_exits_and_parent_waitpid_reaps_group0;group1_eight_old_IDs_and_twelve_current_IDs_still_available',name)
add('explicit_survivor_progress_after_other_group_reclamation',1,'at_least_one_complete_checked_round_after_middle_ID_status;group0_counter_stays_fixed;group1_leader_still_Z;v2_observers_still_attached',root+'compiled/survivor.csv.gz')
for index in [29,33,34]:assert all_commands[index]['children_drained']and all_commands[index]['wait_status']==0
assert all_commands[35]['running']and all_commands[35]['pid']==physical_commands[2]['pid']
for index in [30,31,32]:assert all_commands[index]['bindings']==physical_commands[15]['bindings']and all_commands[index]['history_depth']==0
assert all_commands[31]['detached_observers']==8 and all_commands[31]['retired']==[]
for index in [30,32]:
 phase={v['candidate']:v for v in all_commands[index]['programs']};assert set(phase)==set(range(37))and {v['program_id']for v in phase.values()}==ids
 for candidate,v in phase.items():assert v['resident']==(candidate>=16 and candidate not in temporary)and v['lookup_errno']==(-2 if candidate<8 or candidate in temporary else 0)
for file,wanted in [('thread-exec',dict(exec_completed='1',tid_became_tgid='1',shared_state_preserved='1',views_reselected='0',errors='0')),('executed-progress',dict(executed_task_progressed='1',exited_group_stable='1',views_reselected='0',errors='0'))]:
 control_name=root+'compiled/'+file+'.csv.gz';assert read(control_name)==read(root+'native/'+file+'.csv.gz');assert table(control_name)==[wanted]
add('last_sibling_exec_completed',1,'execveat_AT_EMPTY_PATH_from_surviving_nonleader;calling_TID_becomes_same_old_TGID;no_new_view_selection',root+'compiled/thread-exec.csv.gz')
add('post_exec_program_IDs_retained_without_producers_or_observers',8,'v2_observers_detached_after_exec;all_producers_closed;history_empty;kernel_ID_lookup_succeeds_while_first_group_old_IDs_remain_ENOENT',name)
add('explicit_post_exec_observer_close_progress',1,'at_least_one_later_complete_checked_round_after_observer_close_and_ID_check;first_group_counter_unchanged',root+'compiled/executed-progress.csv.gz')
def physical_index(index):
 old=index+(0 if index<7 else 2 if index<13 else 11 if index<15 else 12)
 previous=old+(5 if old>=24 else 0)
 old=previous+(7 if previous>=29 else 0)
 actual=old+(1 if old>=12 else 0)+(1 if old>=42 else 0)
 return actual+(12 if actual>=12 else 0)
for index,wanted in [(0,bundle),(1,bundle),(5,bundle|cpu),(9,active),(15,set()),(16,active),(19,set()),(21,set()),(22,set())]:assert set(commands[index]['active'])==wanted;add('command_'+str(physical_index(index))+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for index,functions in [(0,bundle),(1,bundle),(5,cpu),(9,late)]:
 assert not commands[index]['partial']and {v['function']for v in commands[index]['functions']}==functions
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert all(v['version']==3 for v in commands[9]['bindings']if v['function']in outputs|priority);assert physical_commands[15]['bindings']==commands[16]['bindings'];add('exact_binding_rollback',12,'same_candidates_and_versions',name)
for v in commands[5]['bindings']:assert v['version']==(3 if v['function']in cpu else 2)
spawn=commands[2];assert spawn['ready']and [v['history']for v in spawn['inherited_views']]==[1,2]
for version,v in enumerate(spawn['inherited_views'],1):assert {x['function']for x in v['bindings']}==bundle and all(x['version']==version for x in v['bindings'])
for index in [4,8,12]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
for index in [3,6,7,10,11,13,17]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
assert commands[14]['children_drained']and commands[14]['wait_status']==0
name=root+'compiled/first.csv.gz';assert read(name)==read(root+'native/probe.csv.gz');assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
replacement_workers={}
for arm in ['native','compiled']:
 worker_name=root+arm+'/replacement-worker.csv.gz';data=table(worker_name);assert len(data)==1;data={k:int(v)for k,v in data[0].items()};assert data['rounds']>0 and data['checks']==20 and data['errors']==0 and data['begin_ns']<data['end_ns'];replacement_workers[arm]=data
 add(arm+'_replacement_worker_rounds',data['rounds'],'twenty_checks_twelve_calls_per_round;continues_after_default_rollback_and_producer_observer_closure',worker_name)
assert replacement_workers['compiled']['pid']==commands[2]['pid']
replacement_children={}
for arm in ['native','compiled']:
 path=root+arm+'/replacement-child.csv.gz';data=table(path);assert len(data)==1;data={k:int(v)for k,v in data[0].items()};assert data['pid']==data['pgrp']!=data['parent']and data['parent']==replacement_workers[arm]['pid']and data['rounds']>0 and data['checks']==20 and data['exec_fd_closed']==data['only_memory_fd']==1 and data['termination_signal']==9 and data['cleanup_ran']==0 and data['reaped']==1 and data['errors']==0 and data['begin_ns']<replacement_workers[arm]['end_ns']<data['end_ns'];replacement_children[arm]=data
 assert replacement_workers[arm]['end_ns']<data['zombie_seen_ns']<data['reap_requested_ns']<=data['end_ns']
 add(arm+'_observed_zombie_until_reap_request_ns',data['reap_requested_ns']-data['zombie_seen_ns'],'guest_monotonic_elapsed;includes_program_ID_poll_and_old_group_progress_control;not_switch_latency',path)
 add(arm+'_reap_request_until_waitpid_complete_ns',data['end_ns']-data['reap_requested_ns'],'guest_monotonic_elapsed;includes_owner_poll_wakeup_and_waitpid;not_pure_kernel_reclamation_latency',path)
 add(arm+'_executed_replacement_child_rounds',data['rounds'],'20_checks_12_calls_each;exec_closes_every_fd_above_stderr_except_shared_memory;parent_restores_before_SIGKILL;parent_checks_signal_and_writes_snapshot_after_reaping',path)

replacement_peers={}
for arm in ['native','compiled']:
 path=root+arm+'/replacement-peer.csv.gz';data=table(path);assert len(data)==1;data={k:int(v)for k,v in data[0].items()};assert data['pid']==data['pgrp']!=data['parent']and data['parent']==replacement_workers[arm]['pid']and data['rounds']>0 and data['checks']==20 and data['exec_fd_closed']==data['only_memory_fd']==1 and data['termination_signal']==9 and data['cleanup_ran']==0 and data['reaped']==1 and data['errors']==0 and data['begin_ns']<replacement_workers[arm]['end_ns']<data['end_ns'];replacement_peers[arm]=data
 assert replacement_workers[arm]['end_ns']<data['zombie_seen_ns']<data['reap_requested_ns']<=data['end_ns']
 add(arm+'_peer_observed_zombie_until_reap_request_ns',data['reap_requested_ns']-data['zombie_seen_ns'],'guest_monotonic_elapsed;includes_program_ID_poll_and_old_group_progress_control;not_switch_latency',path)
 add(arm+'_peer_reap_request_until_waitpid_complete_ns',data['end_ns']-data['reap_requested_ns'],'guest_monotonic_elapsed;includes_owner_poll_wakeup_and_waitpid;not_pure_kernel_reclamation_latency',path)
 add(arm+'_executed_replacement_peer_rounds',data['rounds'],'20_checks_12_calls_each;exec_closes_every_fd_above_stderr_except_shared_memory;parent_restores_before_SIGKILL;parent_checks_signal_and_writes_snapshot_after_reaping',path)

for arm in ['native','compiled']:
 assert replacement_children[arm]['pid']!=replacement_peers[arm]['pid']and replacement_children[arm]['end_ns']<replacement_peers[arm]['zombie_seen_ns']

priority_processes={ledger_commands[index]['pid']for index in [12,43]}|{receipts[15]['pid']};assert len(priority_processes)==3
priority_versions={pid:4 if pid==receipts[15]['pid']else 3 for pid in priority_processes}
for command,phase in [(ledger_commands[12],'priority'),(ledger_commands[43],'priority-restored'),(receipts[15],'replacement-priority')]:
 assert command['children_drained']and command['wait_status']==0
 prio_name=root+'compiled/'+phase+'.csv.gz';assert read(prio_name)==read(root+'native/priority.csv.gz')
 assert table(prio_name)==[dict(case=str(i),policy_tests='14',checks='162',attribute_policies='3',normal_threads='1',worker_checks='6',errors='0')for i in range(64)]
 add(phase+'_rounds',64,'14_policies_with_raw_and_libc_bounds;three_pthread_attribute_policies_with_failed_setters_preserving_state;explicit_OTHER_worker_changes_and_queries',prio_name)
stderr=read(root+'compiled/session-0/stderr.gz');thread_rows=re.findall(r'PRIORITY_THREAD parent=(\d+) tid=(\d+) checks=6 errors=0',stderr)
assert len(thread_rows)==192 and len({int(tid)for parent,tid in thread_rows})==192
priority_threads={int(tid):int(parent)for parent,tid in thread_rows};assert set(priority_threads.values())==priority_processes
assert all(sum(owner==pid for owner in priority_threads.values())==64 for pid in priority_processes)
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');fixed=table(name);assert len(fixed)==64
 cpus=sorted({int(v['selected_CPU'])for v in fixed});assert len(cpus)==2
 assert [{k:v for k,v in row.items()if k not in prefix_fields}for row in fixed]==[dict(case=str(i),checks=str(159+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1',private_credentials='1',shared_output_pages='1',selected_CPU=str(cpus[(i+slot)&1]),observed_CPU=str(cpus[(i+slot)&1]),node='0',group_count=str(group_counts[i&7]))for i in range(64)]
 for count in group_counts:
  assert sum(int(row['group_count'])==count for row in fixed)==8
  add('group_'+str(slot)+'_count_'+str(count)+'_rounds',8,'allIDs_and66_slot_output_tail_checked;descending_inputs_and_duplicate_IDs;equal_native',name)
 for field in prefix_fields:
  assert all(0<=int(row[field])<=65535 for row in fixed)
  add('group_'+str(slot)+'_'+field,';'.join(map(str,sorted({int(row[field])for row in fixed}))),'observed_two_bytes_before_guard;all64_rounds_equal_native;not_a_general_atomicity_claim',name)
 add('group_'+str(slot)+'_fixed_rounds',64,str(159+5*slot)+'_checks;two_alternating_CPUs;shared_CPU_node_UID_GID_group_outputs;private_credentials;fault_store_order;directory_mask',name)
 live=table(root+f'compiled/live-{slot}.csv.gz');assert len(live)==1;workers[slot]={k:int(v)for k,v in live[0].items()};v=workers[slot];assert v['slot']==slot and v['errors']==0 and v['pid']==v['pgrp']and v['iterations']>0 and v['leader_exec']==1 and v['shared_fs_after_exec']==1 and v['explicit_fs_split']==1 and v['manager_cleanup']==0 and v['session_move']==1 and v['final_session']==v['pid']and v['initial_session']!=v['pid']and v['parent_group']!=v['pid']
 native=table(root+f'native/live-{slot}.csv.gz');assert len(native)==1 and int(native[0]['iterations'])>0 and native[0]['pid']==native[0]['pgrp']and native[0]['errors']=='0'and all(native[0][key]=='1'for key in ['leader_exec','shared_fs_after_exec','explicit_fs_split'])and native[0]['manager_cleanup']=='0'and native[0]['session_move']=='1'and native[0]['final_session']==native[0]['pid']and native[0]['initial_session']!=native[0]['pid']
 for arm,data in [('compiled',v),('native',{k:int(x)for k,x in native[0].items()})]:
  assert data['thread_tid']!=data['pid'] and data['thread_iterations']>0 and data['thread_checks']==18
  assert data['thread_iterations']>=14
  error_rounds=(data['thread_iterations']//14)*7+max(0,data['thread_iterations']%14-7)
  add(arm+'_group_'+str(slot)+'_priority_policy_coverage',14,'seven_accepted_and_seven_rejected_policies;both_raw_and_libc_min_max;E2BIG_preserved_on_success_and_EINVAL_on_failure',root+f'{arm}/live-{slot}.csv.gz')
  add(arm+'_group_'+str(slot)+'_priority_error_rounds',error_rounds,'completed_checked_rounds_with_unsupported_policy;derived_from_round_index_cycle',root+f'{arm}/live-{slot}.csv.gz')
  add(arm+'_group_'+str(slot)+'_priority_checked_query_calls',4*data['thread_iterations'],'four_queries_per_completed_round;derived_count_includes_unobserved_calls_after_observer_removal',root+f'{arm}/live-{slot}.csv.gz')
  assert data['begin_ns']<data['leader_exit_ns']<data['end_ns']
  add(arm+'_group_'+str(slot)+'_leader_exit_ns',data['leader_exit_ns'],'recorded_before_pthread_exit;external_proc_Z_and_later_progress_checked',root+f'{arm}/live-{slot}.csv.gz')
  add(arm+'_group_'+str(slot)+'_thread_iterations',data['thread_iterations'],'same_TGID_distinct_TID;65_shared_groups_and_unchanged_inherited_thread_credentials;18_checks_9_entry_calls_each',root+f'{arm}/live-{slot}.csv.gz')
  assert data['group_replacements']==64 and data['final_group_count']==65
  add(arm+'_group_'+str(slot)+'_group_replacements',64,'8_each_counts_0_2_31_32_33_63_64_65;unsorted_inputs_and_duplicate_IDs;checked_after_child_exec_and_leader_exec',root+f'{arm}/live-{slot}.csv.gz')
  assert 0<data['credential_rounds']<=data['iterations'] and min(data['real_UID_pair'],data['saved_UID_pair'])>0 and data['real_UID_pair']+data['saved_UID_pair']==data['credential_rounds'] and abs(data['real_UID_pair']-data['saved_UID_pair'])<=1
  for field in ['credential_rounds','real_UID_pair','saved_UID_pair']:add(arm+'_group_'+str(slot)+'_'+field,data[field],'completed_rounds_with_opposite_effective_UID_GID_choices;original_real_and_saved_IDs_preserved',root+f'{arm}/live-{slot}.csv.gz')
 assert [v['CPU_A'],v['CPU_B']]==cpus and v['visits_A']+v['visits_B']==64+v['iterations']and abs(v['visits_A']-v['visits_B'])<=1 and min(v['visits_A'],v['visits_B'])>32
 add('group_'+str(slot)+'_CPU_A',v['CPU_A'],'selected_and_observed_CPU;alternating_fixed_and_live_rounds',name)
 add('group_'+str(slot)+'_CPU_B',v['CPU_B'],'selected_and_observed_CPU;alternating_fixed_and_live_rounds',name)
 for label in ['A','B']:add('group_'+str(slot)+'_visits_'+label,v['visits_'+label],'completed_affinity_changes_with_two_CPU_queries_and_shared_output_checks',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_iterations',v['iterations'],'completed_CPU_migration_shared_state_and_private_credential_checks;effective_UID_nonzero_until_cleanup',root+f'compiled/live-{slot}.csv.gz')
assert workers[0]['parent_group']==workers[1]['parent_group']==spawn['pid']
assert workers[0]['initial_session']==workers[1]['initial_session']and workers[0]['parent_group']==workers[1]['parent_group']and workers[0]['final_session']!=workers[1]['final_session']
snapshots={label:{int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+file+'.csv.gz')}for label,file in [('before','before'),('replaced','replaced-progress'),('after','after'),('pinned','pinned-progress'),('survivor','survivor-progress'),('executed','executed-snapshot'),('batch-before','before-replacement'),('batch-during','during-replacement'),('batch-after','after-rollback')]}
for slot,live in workers.items():
 before=snapshots['batch-before'][slot];during=snapshots['batch-during'][slot];after=snapshots['batch-after'][slot]
 assert before['read_ns']<during['read_ns']<after['read_ns']<live['end_ns']and before['iterations']==during['iterations']==after['iterations']==live['iterations']
 assert before['thread_iterations']<during['thread_iterations']<after['thread_iterations']
 add('group_'+str(slot)+'_rounds_during_replacement',during['thread_iterations']-before['thread_iterations'],'old_assigned_generation_progresses_while_foreground_uses_new_batch',root+'compiled/during-replacement.csv.gz')
 add('group_'+str(slot)+'_rounds_across_rollback',after['thread_iterations']-during['thread_iterations'],'old_assigned_generation_progresses_across_rollback_and_new_generation_ID_removal',root+'compiled/after-rollback.csv.gz')
assert all(snapshots['batch-after'][slot]['read_ns']>replacement_workers['compiled']['end_ns']for slot in workers)
progress=0;thread_progress=0
for start,end in [('before','replaced'),('replaced','after')]:
 total=0
 for slot,live in workers.items():
  before=snapshots[start][slot];after=snapshots[end][slot];assert snapshots['before'][slot]['thread_iterations']>=14;assert live['begin_ns']<=before['read_ns']<after['read_ns']<=live['end_ns']and 0<before['iterations']<=after['iterations']<=live['iterations'];delta=after['iterations']-before['iterations'];total+=delta
  assert (delta>0 if start=='before'else delta==0 and after['iterations']==live['iterations'])
  assert live['leader_exit_ns']<=snapshots['replaced'][slot]['read_ns']
  assert 0<before['thread_iterations']<after['thread_iterations']<=live['thread_iterations'];thread_delta=after['thread_iterations']-before['thread_iterations'];thread_progress+=thread_delta
  add('group_'+str(slot)+'_thread_'+start+'_to_'+end,thread_delta,'completed_sibling_rounds_during_publication_and_testing;not_a_call_cost',root+'compiled/'+('replaced-progress'if end=='replaced'else'after')+'.csv.gz')
  add('group_'+str(slot)+'_'+start+'_to_'+end,delta,'completed_shared_state_iterations;not_call_cost_or_switch_latency',root+'compiled/'+('replaced-progress'if end=='replaced'else'after')+'.csv.gz')
 progress+=total
add('live_publication_progress',progress,'sum_of_group_progress_across_CPU_output_and_UID_getter_batches',root+'compiled/after.csv.gz')
add('thread_publication_progress',thread_progress,'sum_of_two_sibling_thread_progress_across_CPU_and_credential_batches',root+'compiled/after.csv.gz')
add('post_leader_exit_sibling_progress',sum(snapshots['after'][slot]['thread_iterations']-snapshots['replaced'][slot]['thread_iterations']for slot in workers),'completed_sibling_rounds_after_observed_leader_Z_across_nine_function_batch;leaders_make_zero_further_rounds',root+'compiled/after.csv.gz')
for slot,live in workers.items():
 before=snapshots['after'][slot];after=snapshots['pinned'][slot];assert before['read_ns']<after['read_ns']<live['end_ns']and after['iterations']==before['iterations']==live['iterations']
 assert before['thread_iterations']<after['thread_iterations']<=live['thread_iterations']
 add('group_'+str(slot)+'_post_close_snapshot_progress',after['thread_iterations']-before['thread_iterations'],'completed_sibling_rounds_across_producer_closure;v1_observers_stop_at_closure;v2_witness_continues_across_exec',root+'compiled/pinned-progress.csv.gz')
assert workers[0]['end_ns']<workers[1]['end_ns']
for arm in ['native','compiled']:
 live0={k:int(v)for k,v in table(root+arm+'/live-0.csv.gz')[0].items()};live1={k:int(v)for k,v in table(root+arm+'/live-1.csv.gz')[0].items()}
 snapshot={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+arm+'/survivor-progress.csv.gz')}
 assert live0['end_ns']<snapshot[0]['read_ns']<live1['end_ns']and snapshot[0]['thread_iterations']==live0['thread_iterations']and snapshot[0]['iterations']==live0['iterations']
 assert live1['leader_exit_ns']<snapshot[1]['read_ns']<live1['end_ns']and 0<snapshot[1]['thread_iterations']<=live1['thread_iterations']and snapshot[1]['iterations']==live1['iterations']
 add(arm+'_first_group_frozen_thread_rounds',snapshot[0]['thread_iterations'],'counter_equals_final_total_after_waitpid_reaps_first_group;survivor_still_running',root+arm+'/survivor-progress.csv.gz')
assert snapshots['survivor'][1]['thread_iterations']>snapshots['pinned'][1]['thread_iterations']
add('survivor_rounds_across_first_group_exit',snapshots['survivor'][1]['thread_iterations']-snapshots['pinned'][1]['thread_iterations'],'completed_sibling_rounds_across_first_exit_ID_check_and_explicit_survivor_control;not_all_rounds_after_reclamation',root+'compiled/survivor-progress.csv.gz')
for arm in ['native','compiled']:
 live0={k:int(v)for k,v in table(root+arm+'/live-0.csv.gz')[0].items()};live1={k:int(v)for k,v in table(root+arm+'/live-1.csv.gz')[0].items()}
 assert live0['thread_final_tid']==live0['thread_tid']and live0['thread_exec']==live0['thread_pre_exec_rounds']==live0['thread_exec_ns']==0
 assert live1['thread_final_tid']==live1['pid']!=live1['thread_tid']and live1['thread_exec']==1 and 0<live1['thread_pre_exec_rounds']<live1['thread_iterations']
 assert live1['leader_exit_ns']<live1['thread_exec_ns']<live1['end_ns']
 snapshot={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+arm+'/executed-snapshot.csv.gz')}
 assert snapshot[0]['thread_iterations']==live0['thread_iterations']and live0['end_ns']<snapshot[0]['read_ns']<live1['end_ns']
 assert snapshot[1]['thread_iterations']>live1['thread_pre_exec_rounds']and live1['thread_exec_ns']<snapshot[1]['read_ns']<live1['end_ns']
 add(arm+'_survivor_pre_exec_rounds',live1['thread_pre_exec_rounds'],'completed_checked_rounds_in_initial_nonleader_TID',root+arm+'/live-1.csv.gz')
 add(arm+'_survivor_post_exec_rounds',live1['thread_iterations']-live1['thread_pre_exec_rounds'],'completed_checked_rounds_after_exec_with_TID_equal_TGID;credentials_65_groups_personality_and_CPU_checked',root+arm+'/live-1.csv.gz')
for phase in ['replaced','getters','restored','replacement-console']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');assert [{k:v for k,v in row.items()if k not in prefix_fields}for row in table(name)]==[dict(case=str(i),checks='130',errors='0',CPU_affinity='1',node_zero='1',optional_outputs='1',fault_order='1',alias='1',ignored_argument='1',credential_changes='1',group_copy_faults='1',credential_aliases='1',group_count='65')for i in range(64)]
 for field in prefix_fields:
  observed=table(name);assert all(0<=int(row[field])<=65535 for row in observed)
  add(phase+'_'+field,';'.join(map(str,sorted({int(row[field])for row in observed}))),'observed_two_bytes_before_guard;all64_rows_equal_native;not_a_general_atomicity_claim',name)
 add('CPU_output_'+phase,64,'130_checks;15_CPU_calls_and8_group_calls_and20_each_UID_GID_output_calls_each;4_explicit_UID_GID_getters_and_two_effective_ID_changes;affinity_optional_outputs_alias_guard_readonly_out_of_range_and_cross_page_faults;second_store_after_first_fault;ignored_argument',name)
add('matching_crossing_prefix_observations',2304,'two_accessible_bytes_per_store;six64_row_tables_times_six_UID_GID_store_positions;bounded_native_comparison',root+'differential.json.gz')
name=root+'compiled/release.csv.gz';assert read(name)==read(root+'native/release.csv.gz');assert table(name)==[dict(case=str(i),checks='2',errors='0')for i in range(64)]
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(lambda:defaultdict(int));labels=Counter();owners={}
# The inherited observer uses a real-UID diagnostic key. Its generic CSV omits
# that word, so one process/version can have several rows across setresuid.
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);tgid=int(v['tgid']);assert owners.setdefault(pid,tgid)==tgid;by_pid[pid][key]+=int(v['calls']);labels[(pid,key)]+=1
add('UID_split_extra_PID_rows',sum(n-1 for n in labels.values()),'summed_by_function_version_TGID_TID;UID_is_not_present_in_this_generic_CSV',name)
assert {tid:tgid for tid,tgid in owners.items()if tid!=tgid}==({v['thread_tid']:v['pid']for v in workers.values()}|priority_threads)
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;pid=live['pid'];n=64;iterations=live['iterations'];assert parents[pid]==spawn['pid']
 expected={('__x64_sys_umask',version):130+(3-slot)*iterations,('__x64_sys_personality',version):65+iterations,('__x64_sys_getresuid',version):22*iterations,('__x64_sys_getresgid',version):21*iterations,('__x64_sys_getgroups',version):11*iterations,('__x64_sys_getcpu',version):2*iterations}
 core_observed={key:calls for key,calls in by_pid[pid].items()if key[0]not in priority}
 assert all(generation==version for (function,generation)in by_pid[pid])
 if slot==0:assert core_observed==expected
 else:
  assert set(core_observed)==set(expected)
  for key,base in expected.items():
   observed=by_pid[pid][key]-base
   if key[0]=='__x64_sys_umask':assert observed==0
   else:
    assert 0<observed<=snapshots['executed'][slot]['thread_iterations']-live['thread_pre_exec_rounds']+1
    add('survivor_post_exec_'+key[0]+'_v2_calls',observed,'actual_old_generation_entries_in_restored_leader_TID;lower_bound_after_observers_detach',name)
 for function in priority:
  calls=by_pid[pid].get((function,version),0)
  if slot==1:assert calls>0
  add('group_'+str(slot)+'_leader_TID_'+function+'_v'+str(version)+'_calls',calls,'includes_pthread_setup_and_surviving_sibling_after_exec;no_exact_pre_exec_priority_baseline_assumed',name)
 thread_tid=live['thread_tid'];thread_rounds=live['thread_iterations'];assert owners[thread_tid]==pid
 assert set(by_pid[thread_tid])=={(function,version)for function in bundle if function!='__x64_sys_umask'}
 for (function,generation),calls in by_pid[thread_tid].items():
  factor=2 if function in priority else 1
  if slot==0:assert factor*snapshots['after'][slot]['thread_iterations']<=calls<=factor*(snapshots['pinned'][slot]['thread_iterations']+1)<=factor*(thread_rounds+1)
  else:assert calls==factor*live['thread_pre_exec_rounds']
 add('group_'+str(slot)+'_thread_TID',thread_tid,'initial_nonleader_TID;only_assigned_version;seven_functions_nine_calls_per_round;v1_counts_end_at_observer_close;v2_counts_exact_until_exec',name)
 for (function,generation),calls in sorted(by_pid[thread_tid].items()):add('group_'+str(slot)+'_thread_'+function+'_v'+str(generation)+'_calls',calls,'actual_compiled_entries;distinct_TID_in_same_process;inherited_generation',name)
 descendants=table(root+f'compiled/descendants-{slot}.csv.gz');assert len(descendants)==n
 child_ids=set()
 for round,row in enumerate(descendants):
  child=int(row['pid']);assert child not in child_ids and child not in [v['pid']for v in workers.values()];child_ids.add(child)
  assert int(row['round'])==round and int(row['pgrp'])==pid and int(row['selected_CPU'])==live['CPU_A'if(round+slot)%2==0 else'CPU_B']and row['child_checks']=='117'and row['pre_exec_checks']=='10'and row['exec_completed']=='1'and int(row['saved_UID'])==10001+100*slot and int(row['saved_GID'])==20001+100*slot and row['errors']=='0'
  assert parents[child]==pid
  expected={(f,version):24 if f=='__x64_sys_getresuid'else 23 if f=='__x64_sys_getresgid'else 11 if f=='__x64_sys_getgroups'else 2 if f=='__x64_sys_getcpu'else 1 for f in core_bundle};assert dict(by_pid[child])==expected
 native=table(root+f'native/descendants-{slot}.csv.gz');native_live=table(root+f'native/live-{slot}.csv.gz')[0];assert len(native)==64
 assert all(int(v['round'])==i and v['child_checks']=='117'and v['pre_exec_checks']=='10'and v['exec_completed']=='1'and int(v['saved_UID'])==10001+100*slot and int(v['saved_GID'])==20001+100*slot and v['errors']=='0'and v['pgrp']==native_live['pid']for i,v in enumerate(native))
 add('group_'+str(slot)+'_saved_UID_after_exec',10001+100*slot,'saved_UID_was_zero_before_exec;equals_effective_UID_after_exec;parent_retains_saved_zero',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_saved_GID_after_exec',20001+100*slot,'saved_GID_was_zero_before_exec;equals_effective_GID_after_exec;parent_retains_saved_zero',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_failed_exec_attempts',2*n,'EINVAL_for_invalid_execveat_flags_and_ENOENT_for_missing_path;credential_and_version_preservation',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_descriptor_execs',n,'AT_EMPTY_PATH_with_O_PATH_CLOEXEC_ELF_fd;executable_fd_closes_and_shared_output_fd_survives',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_inherited_children',n,'each_child_survives_two_failed_execs_and_executes_by_FD;exact_six_entry_version_before_and_after;62_compiled_calls',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_leader_exec',1,'same_PID_PGRP_retains_selected_version;all_manager_FDs_CLOEXEC;normal_exit_without_manager_cleanup',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_initial_session',live['initial_session'],'observed_session_before_join_and_setsid',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_parent_group',live['parent_group'],'observed_join_target_in_original_session',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_final_session',live['final_session'],'equals_same_leader_PID_and_PGRP_after_setsid;version_retained',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_filesystem_split',1,'exec_preserves_shared_mask_then_explicit_unshare_CLONE_FS_makes_masks_independent;directory_description_and_output_pages_stay_shared',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_retained_generation',version,'leader_64_children_and_last_sibling_keep_generation;leader_exits_first_without_manager_cleanup',name)
 add('group_'+str(slot)+'_CPU_calls',2*(n+iterations),'children_then_executed_leader;successful_CPU_node_outputs_and_bad_first_output_with_node_store_each_round',name)
 add('group_'+str(slot)+'_credential_calls',58*n+54*iterations,'fixed_children_and_leaders;11_getgroups_calls_each;inaccessible_output_partial_prefix_and_capacity_precedence',name)
 add('group_'+str(slot)+'_copy_fault_calls',8*(n+iterations),'actual_calls_with_NULL_guard_readonly_high_address_boundary_prefix_exact_fit_and_invalid_capacity;versions_retained',name)
 add('group_'+str(slot)+'_credential_alias_calls',24*(n+iterations),'12_calls_each_UID_GID;four_alias_patterns_NULL_and_readonly_failure_at_each_store_boundary_prefix_and_exact_fit',name)
 add('group_'+str(slot)+'_credential_byte_calls',16*(n+iterations),'8_calls_each_UID_GID;unaligned_disjoint_and_three_partial_overlap_patterns_and_each_crossing_store;prefix_bytes_recorded',name)
add('initial_sibling_TID_observed_entry_calls',sum(sum(by_pid[v['thread_tid']].values())for v in workers.values()),'observed_entries_in_initial_sibling_TIDs;seven_old_functions;new_TGID_entries_after_exec_counted_separately',root+'compiled/session-0/call-counts-pid.csv.gz')
for index in [6,10,17]:
 assert by_pid[commands[index]['pid']][('__x64_sys_getcpu',3)]==960
 assert by_pid[commands[index]['pid']][('__x64_sys_getgroups',2 if index==6 else 3)]==512
 for function in ['__x64_sys_getresuid','__x64_sys_getresgid']:assert by_pid[commands[index]['pid']][(function,2 if index==6 else 3)]==1280
replacement_pid=receipts[14]['pid'];assert by_pid[replacement_pid][('__x64_sys_getcpu',3)]==960
assert by_pid[replacement_pid][('__x64_sys_getgroups',4)]==512
for function in ['__x64_sys_getresuid','__x64_sys_getresgid']:assert by_pid[replacement_pid][(function,4)]==1280
for function in getters:
 assert by_pid[replacement_pid][(function,2)]==65
 assert {pid:v[(function,1)]for pid,v in by_pid.items()if(function,1)in v}==({commands[10]['pid']:65,commands[17]['pid']:65,commands[13]['pid']:128}if function in {'__x64_sys_getuid','__x64_sys_geteuid'}else{commands[10]['pid']:65,commands[17]['pid']:65})
assert dict(by_pid[physical_commands[16]['pid']])=={('__x64_sys_umask',3):66,('__x64_sys_personality',3):65}
for pid in priority_processes:
 for function in priority:assert by_pid[pid][(function,priority_versions[pid])]>=1792
 add('priority_parent_'+str(pid)+'_observed_calls',sum(by_pid[pid][(function,priority_versions[pid])]for function in priority),'includes_explicit_raw_libc_and_pthread_attribute_callers;at_least1792_each_bound',name)
for tid,tgid in priority_threads.items():
 assert owners[tid]==tgid and set(by_pid[tid])=={(function,priority_versions[tgid])for function in priority}and all(v>=1 for v in by_pid[tid].values())
extra=sum(by_pid[pid][(function,priority_versions[pid])]-1792 for pid in priority_processes for function in priority);assert extra>0
add('priority_parent_calls_beyond_explicit_query_loop',extra,'observed_pthread_attribute_and_thread_setup_calls;explicit1792_per_bound_per_parent_subtracted',name)
add('priority_worker_threads',192,'each_same_TGID_distinct_TID_worker_queries_both_published_bounds_and_roundtrips_SCHED_OTHER_priority0',name)
replacement_pid=spawn['pid'];replacement_rounds=replacement_workers['compiled']['rounds'];parent_counts=by_pid[replacement_pid]
for function in late:
 version=2 if function in getters else 4;calls=parent_counts[(function,version)];assert calls>0
 add('retained_parent_'+function+'_calls',calls,'observed_replacement_generation_only;counts_stop_at_observer_close_before_later_progress_control',name)
assert parent_counts[('__x64_sys_getcpu',3)]==replacement_rounds
add('retained_parent_checked_entry_calls',12*replacement_rounds,'derived_from_completed_twelve_call_rounds;CPU_export_observer_remains_attached_and_matches_round_count',name)
assert all(version==(2 if function in getters|state else 3 if function in cpu else 4)for function,version in parent_counts)
child=replacement_children['compiled'];child_counts=by_pid[child['pid']];assert parents[child['pid']]==spawn['pid']and owners[child['pid']]==child['pid']
assert set(child_counts)=={(function,2 if function in getters else 4)for function in late}|{('__x64_sys_getcpu',3)}
for key,calls in child_counts.items():assert calls>0;add('executed_child_'+key[0]+'_v'+str(key[1])+'_entries',calls,'actual_inherited_generation_after_exec;temporary_observers_close_before_parent_restoration',name)
assert child['rounds']<=child_counts[('__x64_sys_getcpu',3)]<=child['rounds']+1
add('killed_child_CPU_entry_beyond_completed_rounds',child_counts[('__x64_sys_getcpu',3)]-child['rounds'],'zero_or_one_possible_uncompleted_tail;does_not_claim_signal_arrived_during_a_compiled_call',name)
add('executed_child_checked_entry_calls',12*child['rounds'],'derived_from_completed_twelve_call_rounds;interrupted_tail_excluded;CPU_observer_count_is_rounds_or_rounds_plus_one',name)
add('executed_child_progress_after_parent_restoration',1,'two_later_completed_rounds_after_parent_capability_release_and_retained_program_ID_check',root+'compiled/replacement-child-progress.csv.gz')
child=replacement_peers['compiled'];child_counts=by_pid[child['pid']];assert parents[child['pid']]==spawn['pid']and owners[child['pid']]==child['pid']
assert set(child_counts)=={(function,2 if function in getters else 4)for function in late}|{('__x64_sys_getcpu',3)}
for key,calls in child_counts.items():assert calls>0;add('executed_peer_'+key[0]+'_v'+str(key[1])+'_entries',calls,'actual_inherited_generation_after_exec;temporary_observers_close_before_parent_restoration',name)
assert child['rounds']<=child_counts[('__x64_sys_getcpu',3)]<=child['rounds']+1
add('killed_peer_CPU_entry_beyond_completed_rounds',child_counts[('__x64_sys_getcpu',3)]-child['rounds'],'zero_or_one_possible_uncompleted_tail;does_not_claim_signal_arrived_during_a_compiled_call',name)
add('executed_peer_checked_entry_calls',12*child['rounds'],'derived_from_completed_twelve_call_rounds;interrupted_tail_excluded;CPU_observer_count_is_rounds_or_rounds_plus_one',name)
add('executed_peer_progress_after_parent_restoration',1,'two_later_completed_rounds_after_parent_capability_release_and_retained_program_ID_check',root+'compiled/replacement-peer-progress.csv.gz')
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,version)for v in bundle for version in [1,2]}|{(v,version)for v in getters for version in [1,2]}|{('__x64_sys_getcpu',3)}|{(f,3)for f in outputs|state}|{(f,version)for f in priority for version in [3,4]}|{(f,4)for f in outputs}
assert {(v['function'],int(v['version']))for v in counts}==expected;total=0;later=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls>0 and calls==sum(v.get(key,0)for v in by_pid.values());total+=calls
 if key==('__x64_sys_getcpu',3):assert calls==3840+by_pid[spawn['pid']][key]+sum(by_pid[child['pid']][key]for child in [replacement_children['compiled'],replacement_peers['compiled']]);later+=calls
 if key==('__x64_sys_getgroups',3):assert calls==1024
 if key in {('__x64_sys_getresuid',3),('__x64_sys_getresgid',3)}:assert calls==2560
 if key[0]in getters:assert calls==(65+by_pid[spawn['pid']].get(key,0)+sum(by_pid[child['pid']].get(key,0)for child in [replacement_children['compiled'],replacement_peers['compiled']]) if key[1]==2 else 258 if key[0]in {'__x64_sys_getuid','__x64_sys_geteuid'}else 130)
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries;PID_rows_summed_across_UID_changes',name)
temporary_calls=sum(int(row['calls'])for row in counts if row['function']in late and int(row['version'])==(2 if row['function']in getters else 4));assert temporary_calls>0
add('temporary_batch_observed_entry_calls',temporary_calls,'nine_new_generations_reached_by_foreground_callers_before_live_rollback',name)
add('all_observed_compiled_entry_calls',total,'lower_bound_after_old_observers_close;ordinary_call_cost_and_benefit_not_measured',name);add('CPU_output_calls',later,'four_64_case_foreground_executions_plus_retained_parent_queries;all_observed_CPU_v3_entries',name)
misses=table(root+'compiled/session-0/sample-misses.csv.gz');assert len(misses)==37 and all(v['recursion_misses']=='0'for v in misses)
retired=receipts[20]['retired']+physical_commands[18]['retired']+physical_commands[19]['retired']+commands[21]['retired'];assert len(retired)==37 and len(commands[21]['retired'])==12 and commands[21]['detached_observers']==12;assert {v['program_id']for v in retired}==ids and {v['program_id']for v in commands[22]['programs']}==ids
assert all(not v['resident']and v['lookup_errno']==-2 for v in commands[22]['programs']);add('final_owned_program_IDs_gone',37,'all_ID_lookups_ENOENT_after_drain',root+'compiled/session-0/commands.jsonl.gz')
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(log.relative_to(r)))
assert {n:len(v)for n,v in loads.items()}=={n:4 if n in outputs|priority else 3 if n in bundle else 2 for n in active}
diffs=value(root+'differential.json.gz');assert len(diffs)==32 and all(v['equal']for v in diffs);add('native_comparisons',32,'four_CPU_tables_two_group_tables_parent_release_session_leader_exit_state_replacement_producer_close_first_group_exit_survivor_progress_exec_and_post_exec_progress',root+'differential.json.gz')
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
assert {v['function']for v in value('functions.json.gz')if v['status']=='emitted'}==late
source=value('source-input.json.gz');assert source['selected']==9 and source['prepared_here']is False
add('prior_source_entries_selected',9,'original_C_entries_from_preceding_resource_source_run;this_run_checks_all_37_named_loads','source-input.json.gz')
serial=read(root+'native-serial.log.gz');match=re.search(r'RT_SESSION_PARENT pid=(\d+) initial_pgrp=(\d+) initial_sid=(\d+) configured_pgrp=(\d+)',serial);assert match and int(match[1])==int(match[4])>0
add('native_launch_initial_group',int(match[2]),'observed_before_explicit_setup;setpgid_zero_means_caller_PID_not_join_group_zero',root+'native-serial.log.gz')
add('native_configured_parent_group',int(match[4]),'explicit_nonzero_parent_PID_group_used_by_both_leaders',root+'native-serial.log.gz')
add('KVM_boots',2,'separate_native_and_compiled_guests;no_new_source_guest','checked')
add('new_function_names',0,'freshly_verified_generations_of_previously_published_original_C;no_new_algorithm','checked')
prior=Path('experiments/rt-live/matched-process-benefit-refresh-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['kind']=='current per-process benefit'and row['metric']=='paired_completion_gain_percent':rows.append(('prior_'+row['run']+'_per_process_gain_percent',row['value'],'prior_mmap_component_L1_number7_only;95pct_interval='+row['low']+':'+row['high']+';not_this_priority_test',str(prior)))
add('replacement_child_SIGKILL_reaped',9,'WIFSIGNALED_and_WTERMSIG_SIGKILL;child_cleanup_flag_zero;parent_writes_snapshot_after_reaping',root+'compiled/replacement-child.csv.gz')
add('executed_replacement_children_SIGKILL_reaped',2,'distinct_process_groups;each_waitid_SIGKILL_and_waitpid;no_child_cleanup;first_reap_preserves_second_view',root+'compiled/replacement-peer.csv.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(native_comparisons=32,observed_compiled_calls=total,CPU_output_calls=later,live_progress=progress,retired_IDs=37,sibling_progress=thread_progress)))
