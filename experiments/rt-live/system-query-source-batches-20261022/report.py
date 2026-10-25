#!/usr/bin/env python3
"""Check finite original system-query publication beside inherited task versions."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict,Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.link.transactions import check_replies
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-system-query-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(k,v,u,n):rows.append((k,v,u,str(r/n)))
prepared=value('memory-pipeline-functions.json.gz');queries={v['function']for v in prepared}-{'__x64_sys_umask','__x64_sys_personality','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups','__x64_sys_getcpu','__x64_sys_getgid','__x64_sys_getegid'};helpers={'si_meminfo'};published=set();owned=14
root='final/';check_plan(value(root+'plan.json.gz'),r/'shared')
state={'__x64_sys_umask','__x64_sys_personality'};outputs={'__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'};getters={'__x64_sys_getgid','__x64_sys_getegid'};cpu={'__x64_sys_getcpu'};bundle=state|outputs|cpu;active=bundle|getters|published
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==23 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,bundle),(1,bundle),(9,active),(15,set()),(16,active),(19,set()),(21,set()),(22,set())]:assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for index,functions in [(0,bundle),(1,bundle),(9,getters)]:
 assert not commands[index]['partial']and {v['function']for v in commands[index]['functions']}==functions
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
assert commands[9]['bindings']==commands[16]['bindings'];add('exact_binding_rollback',len(active),'same_candidates_and_versions',name)
assert commands[5]['children_drained']and commands[5]['wait_status']==0
gname=root+'compiled/query-replies.jsonl.gz';global_commands=[json.loads(v)for v in read(gname).splitlines()];assert len(global_commands)==7 and all(v['errno']==0 for v in global_commands)
assert {v['function']for v in global_commands[0]['functions']}==queries
assert set(global_commands[0]['active'])==helpers and global_commands[0]['partial']and global_commands[0]['bindings']==global_commands[3]['bindings']
for v in global_commands[0]['functions']:
 assert v['applied']==(v['function']in helpers)
 if v['applied']:assert v['errno']==0 and v['stage']=='current_image_verified'
 else:assert v['errno']!=0;add(v['function']+'_publication_refusal',v['errno'],v.get('preparation_reason',v.get('reason','')),gname)
assert all(not global_commands[i]['active']for i in [2,5,6]);assert all(global_commands[i]['children_drained']and global_commands[i]['wait_status']==0 for i in [1,4])
check_replies([json.loads(v)for v in read('final-query-commands.jsonl.gz').splitlines()],global_commands,require_bindings=True)
assert [v for v in commands[9]['bindings']if v['function']in bundle]==commands[1]['bindings']
add('global_helper_binding_rollback',1,'exact_candidates_restored_after_unlink',gname)

spawn=commands[2];assert spawn['ready']and [v['history']for v in spawn['inherited_views']]==[1,2]
for version,v in enumerate(spawn['inherited_views'],1):assert {x['function']for x in v['bindings']}==bundle and all(x['version']==version for x in v['bindings'])
for index in [4,8,12]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
for index in [3,6,7,10,11,13,17]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
assert commands[14]['children_drained']and commands[14]['wait_status']==0
name=root+'compiled/first.csv.gz';assert read(name)==read(root+'native/probe.csv.gz');assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');fixed=table(name);assert len(fixed)==64
 cpus=sorted({int(v['selected_CPU'])for v in fixed});assert len(cpus)==2
 assert fixed==[dict(case=str(i),checks=str(43+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1',private_credentials='1',shared_output_pages='1',selected_CPU=str(cpus[(i+slot)&1]),observed_CPU=str(cpus[(i+slot)&1]),node='0')for i in range(64)]
 add('group_'+str(slot)+'_fixed_rounds',64,str(43+5*slot)+'_checks;two_alternating_CPUs;shared_CPU_node_UID_GID_group_outputs;private_credentials;fault_store_order;directory_mask',name)
 live=table(root+f'compiled/live-{slot}.csv.gz');assert len(live)==1;workers[slot]={k:int(v)for k,v in live[0].items()};v=workers[slot];assert v['slot']==slot and v['errors']==0 and v['pid']==v['pgrp']and v['iterations']>0
 native=table(root+f'native/live-{slot}.csv.gz');assert len(native)==1 and int(native[0]['iterations'])>0 and native[0]['pid']==native[0]['pgrp']and native[0]['errors']=='0'
 assert [v['CPU_A'],v['CPU_B']]==cpus and v['visits_A']+v['visits_B']==64+v['iterations']and abs(v['visits_A']-v['visits_B'])<=1 and min(v['visits_A'],v['visits_B'])>32
 add('group_'+str(slot)+'_CPU_A',v['CPU_A'],'selected_and_observed_CPU;alternating_fixed_and_live_rounds',name)
 add('group_'+str(slot)+'_CPU_B',v['CPU_B'],'selected_and_observed_CPU;alternating_fixed_and_live_rounds',name)
 for label in ['A','B']:add('group_'+str(slot)+'_visits_'+label,v['visits_'+label],'completed_affinity_changes_with_two_CPU_queries_and_shared_output_checks',root+f'compiled/live-{slot}.csv.gz')
 add('group_'+str(slot)+'_iterations',v['iterations'],'completed_CPU_migration_shared_state_and_private_credential_checks;effective_UID_nonzero_until_cleanup',root+f'compiled/live-{slot}.csv.gz')
snapshots={label:{int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/'+file+'.csv.gz')}for label,file in [('before','before'),('replaced','replaced-progress'),('after','after')]}
progress=0
for start,end in [('before','replaced'),('replaced','after')]:
 total=0
 for slot,live in workers.items():
  before=snapshots[start][slot];after=snapshots[end][slot];assert live['begin_ns']<=before['read_ns']<after['read_ns']<=live['end_ns']and 0<before['iterations']<after['iterations']<=live['iterations'];delta=after['iterations']-before['iterations'];total+=delta
  add('group_'+str(slot)+'_'+start+'_to_'+end,delta,'completed_shared_state_iterations;not_call_cost_or_switch_latency',root+'compiled/'+('replaced-progress'if end=='replaced'else'after')+'.csv.gz')
 progress+=total
add('live_publication_progress',progress,'sum_of_group_progress_across_CPU_output_and_GID_getter_batches',root+'compiled/after.csv.gz')
for phase in ['replaced','getters','restored','global-first','global-restored']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');values=table(name)
 # The executed 79-check console omitted the final column label. Keep its raw
 # bytes, validate the extra field, and give that field its source meaning.
 for row in values:
  if None in row:assert row.pop(None)==['1'];row['memory_available']='1'
 assert values==[dict(case=str(i),checks='79',errors='0',resource_limits='1',invalid_resource_first='1',system_info='1',identity='1',personality='1',fault_outputs='1',GID_getters='1',memory_available='1')for i in range(64)]
 add('system_queries_'+phase,64,'79_checks;proc_meminfo_available_range;16_resource_limits_against_prlimit;invalid_resource_before_bad_address;system_info_invariants;identity_and_UNAME26;4_bad_output_kinds',name)
add('raw_console_header_correction',1,'executed_last_field_was_unlabelled;raw_extra_field_validated;source_header_only_corrected_without_another_KVM_run','console-before-header-fix.c.gz')
name=root+'compiled/release.csv.gz';assert read(name)==read(root+'native/release.csv.gz');assert table(name)==[dict(case=str(i),checks='2',errors='0')for i in range(64)]
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(lambda:defaultdict(int));labels=Counter()
# The inherited observer uses a real-UID diagnostic key. Its generic CSV omits
# that word, so one process/version can have several rows across setresuid.
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid;by_pid[pid][key]+=int(v['calls']);labels[(pid,key)]+=1
add('UID_split_extra_PID_rows',sum(n-1 for n in labels.values()),'summed_by_function_version_TGID_TID;UID_is_not_present_in_this_generic_CSV',name)
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for slot,live in workers.items():
 version=slot+1;pid=live['pid'];n=64+live['iterations'];assert parents[pid]==spawn['pid']
 expected={('__x64_sys_umask',version):128+live['iterations'],('__x64_sys_personality',version):66+live['iterations']};assert dict(by_pid[pid])==expected
 descendants=table(root+f'compiled/descendants-{slot}.csv.gz');assert len(descendants)==n
 child_ids=set()
 for round,row in enumerate(descendants):
  child=int(row['pid']);assert child not in child_ids and child not in [v['pid']for v in workers.values()];child_ids.add(child)
  assert int(row['round'])==round and int(row['pgrp'])==pid and int(row['selected_CPU'])==live['CPU_A'if(round+slot)%2==0 else'CPU_B']and row['child_checks']=='14'and row['errors']=='0'
  assert parents[child]==pid
  expected={(f,version):2 if f in ['__x64_sys_getcpu','__x64_sys_getresuid']else 1 for f in bundle};assert dict(by_pid[child])==expected
 native=table(root+f'native/descendants-{slot}.csv.gz');native_live=table(root+f'native/live-{slot}.csv.gz')[0];assert len(native)==64+int(native_live['iterations'])
 assert all(int(v['round'])==i and v['child_checks']=='14'and v['errors']=='0'and v['pgrp']==native_live['pid']for i,v in enumerate(native))
 add('group_'+str(slot)+'_inherited_children',n,'each_observed_child_PID_matches_recorded_parent_and_exact_six_entry_version;8_compiled_calls_per_child',root+f'compiled/descendants-{slot}.csv.gz')
 add('group_'+str(slot)+'_retained_generation',version,'parent_and_every_recorded_child_keep_six_entry_generation;no_late_system_queries_or_GID_getters',name)
 add('group_'+str(slot)+'_CPU_calls',2*n,'child_successful_CPU_node_outputs_and_bad_first_output_with_node_store_each_round',name)
 add('group_'+str(slot)+'_credential_calls',4*n,'two_UID_queries_including_NULL_fault;one_GID_and_one_group_query_per_fixed_or_live_round',name)
per_query={}
for index in [6,10,17]:
 expected={('__x64_sys_personality',2):192}|{(n,1):per_query[n]for n in published}
 if index in [10,17]:expected.update({(n,1):65 for n in getters})
 assert dict(by_pid[commands[index]['pid']])==expected
for function in getters:
 assert {pid:v[(function,1)]for pid,v in by_pid.items()if(function,1)in v}=={commands[10]['pid']:65,commands[17]['pid']:65}
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,version)for v in bundle for version in [1,2]}|{(v,1)for v in getters}|{(v,1)for v in published}
assert {(v['function'],int(v['version']))for v in counts}==expected;total=0;later=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls>0 and calls==sum(v.get(key,0)for v in by_pid.values());total+=calls
 if key[0]in published:assert calls==3*per_query[key[0]];later+=calls
 if key[0]in getters:assert calls==130
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries;PID_rows_summed_across_UID_changes',name)
add('all_compiled_entry_calls',total,'observed_entries;ordinary_call_cost_and_benefit_not_measured',name)
misses=table(root+'compiled/session-0/sample-misses.csv.gz');assert len(misses)==owned and all(v['recursion_misses']=='0'for v in misses)
retired=commands[21]['retired'];assert len(retired)==owned and commands[21]['detached_observers']==owned;ids={v['program_id']for v in retired};assert len(ids)==owned and {v['program_id']for v in commands[22]['programs']}==ids
assert all(not v['resident']and v['lookup_errno']==-2 for v in commands[22]['programs']);add('final_owned_program_IDs_gone',owned,'all_ID_lookups_ENOENT_after_drain',root+'compiled/session-0/commands.jsonl.gz')
groot=root+'compiled/query-publication/';helper_counts=table(groot+'call-counts.csv.gz');helper_pids=defaultdict(lambda:defaultdict(int))
for v in table(groot+'call-counts-pid.csv.gz'):helper_pids[int(v['pid'])][v['function']]+=int(v['calls']);assert v['tgid']==v['pid']and v['version']=='1'
assert {v['function']for v in helper_counts}==helpers
for function in sorted(helpers):
 calls=sum(int(v['calls'])for v in helper_counts if v['function']==function);assert calls==sum(v.get(function,0)for v in helper_pids.values());assert calls==0
 for index in [1,4]:assert helper_pids.get(global_commands[index]['pid'],{}).get(function,0)==0
 later+=calls;add(function+'_actual_calls',calls,'published_original_C_helper;native_sysinfo_and_proc_meminfo_callers_inline_it;zero_execution_credit',groot+'call-counts.csv.gz')
add('new_system_helper_calls',later,'actual_compiled_calls;ordinary_cost_and_new_benefit_not_measured',groot+'call-counts.csv.gz')
for index in [1,4]:assert dict(by_pid[global_commands[index]['pid']])=={('__x64_sys_personality',2):192}
add('global_helper_retirement_claim',0,'global_scope_has_no_retire_operation;no_ID_reclamation_claim_after_unlink',gname)
gmiss=table(groot+'sample-misses.csv.gz');assert len(gmiss)==1 and all(v['recursion_misses']=='0'for v in gmiss)
for path in (r/groot).glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in helpers|{'get_avenrun'}];assert len(functions)==1
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 add(functions[0]+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit;'+('refused_mem_size8_second_store_offset8'if functions[0]=='get_avenrun'else'admitted'),str(log.relative_to(r)))
 if functions[0]=='get_avenrun':assert 'invalid access to memory, mem_size=8 off=8 size=8'in gzip.decompress(log.read_bytes()).decode()
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(log.relative_to(r)))
assert {n:len(v)for n,v in loads.items()}=={n:2 if n in bundle else 1 for n in active}
assert loads['__x64_sys_getresuid']==[67]*2 and loads['__x64_sys_getresgid']==[67]*2 and loads['__x64_sys_getgroups']==[626]*2 and loads['__x64_sys_getcpu']==[36]*2 and all(loads[n]==[23]for n in getters)
diffs=value(root+'differential.json.gz');assert len(diffs)==9 and all(v['equal']for v in diffs);add('native_comparisons',9,'five_query_tables_two_group_tables_parent_and_release',root+'differential.json.gz')
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
initial=value('pipeline/summary.json.gz');assert initial==dict(selected=3,compiled=0,admitted=0)
assert all(v['stage']=='native-boundary'and 'missing declared parameter DECL_TAG'in v['reason']for v in value('functions.json.gz'))
for phase,selected in [('registered-pipeline',11),('provider-pipeline',16),('closed-pipeline',15),('memory-pipeline',19)]:
 source=value(phase+'/summary.json.gz');assert source['selected']==selected
 for key in ['selected','compiled','admitted']:add(phase+'_'+key,source[key],'finite_selected_roots;provider_phase_includes_one_incorrect_global_data_offer',phase+'/summary.json.gz')
 serials=list((r/phase).rglob('*.serial.gz'));assert len(serials)==(2 if phase=='memory-pipeline'else 1)and all('WK_COMPLETE'in gzip.decompress(v.read_bytes()).decode(errors='replace')for v in serials)
for v in prepared:add(v['function']+'_source_status',v['status'],v.get('reason','compiled_and_admitted_against_matching_registered_image'),'memory-pipeline-functions.json.gz')
assert {v['function']for v in prepared if v['status']=='emitted'}==bundle|getters|helpers|{'get_avenrun'}
attempts=value('closed-pipeline/source-providers/attempts.json.gz');assert any(v['function']=='__x64_sys_sysinfo'and v['stage']=='source-imports'and v['rc']==0 for v in attempts)
add('invalid_nr_threads_provider_offer',1,'corrected_in_final_selection;nr_threads_is_global_data_not_an_archive_function;not_a_verifier_failure','provider-functions.json.gz')
initial_replies=[json.loads(v)for v in read('shared/compiled/query-replies.jsonl.gz').splitlines()]
assert any(v['errno']!=0 for v in initial_replies)and initial_replies[7]['errno']==-95
add('initial_nested_command_failures',sum(v['errno']!=0 for v in initial_replies),'retained_initial_pair;corrected_unlink_set_and_removed_unsupported_global_retire','shared/compiled/query-replies.jsonl.gz')
initial_diffs=value('shared/differential.json.gz');assert len(initial_diffs)==9 and all(v['equal']for v in initial_diffs)
retry_replies=[json.loads(v)for v in read('repaired/compiled/query-replies.jsonl.gz').splitlines()];assert retry_replies[6]['errno']==-95
retry_diffs=value('repaired/differential.json.gz');assert len(retry_diffs)==9 and all(v['equal']for v in retry_diffs)
assert value('final-nested-check.json.gz')==dict(passed=True,commands=7)
add('repaired_trial_nested_command_failures',sum(v['errno']!=0 for v in retry_replies),'retained_second_pair;removed_unsupported_global_commit;final_runner_checks_every_nested_reply','repaired/compiled/query-replies.jsonl.gz')
add('all_native_table_comparisons',27,'initial_and_retry_tables_pass_but_nested_commands_fail;final9_tables_and_all_nested_commands_pass','final/differential.json.gz')
add('KVM_boots',11,'five_finite_source_admission_guests_including_source_closure_retry;two_pairs_with_nested_command_failures_and_final_native_compiled_pair;initial_metadata_refusal_did_not_boot','final')
add('new_function_names_published',1,'si_meminfo_only;get_avenrun_named_load_refused;remaining_offers_refused','final')
add('new_function_names_executed',0,'published_helper_calls_inlined_in_native_callers;no_new_body_coverage_or_benefit','final')
prior=Path('experiments/rt-live/regroup-after-exec-views-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['metric']=='paired_ratio_median'and row['baseline']=='unchanged':rows.append(('earlier_'+row['run']+'_per_process_ratio',row['value'],'earlier_mmap_component_only;95pct_interval='+row['low']+':'+row['high']+';not_this_test_or_image',str(prior)))
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(native_comparisons=9,compiled_calls=total,system_query_calls=later,live_progress=progress,retired_IDs=owned)))
