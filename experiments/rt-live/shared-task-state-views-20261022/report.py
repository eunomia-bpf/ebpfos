#!/usr/bin/env python3
"""Check separate task generations over shared filesystem state and retirement."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-shared-task-state-views-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
root='shared/';check_plan(value(root+'plan.json.gz'),r/'shared');states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'};active=states|getters
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,states),(1,active),(2,active),(4,set()),(5,active),(8,set()),(10,set()),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
for function in states:
 assert next(v['version']for v in commands[0]['bindings']if v['function']==function)==1
 assert next(v['version']for v in commands[2]['bindings']if v['function']==function)==2
assert commands[2]['bindings']==commands[5]['bindings']
for index in [0,1,2]:
 assert not commands[index]['partial']and len(commands[index]['functions'])==2
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in commands[index]['functions'])
for index in [3,6]:
 result=commands[index];assert result['children_drained']and result['differential']['equal']and result['wait_status']==0
 inherited=result['inherited_views'];assert [v['history']for v in inherited]==[1,3]
 assert {v['function']for v in inherited[0]['bindings']}==states and all(v['version']==1 for v in inherited[0]['bindings'])
 assert {v['function']for v in inherited[1]['bindings']}==active
 assert all(v['version']==(2 if v['function']in states else 1)for v in inherited[1]['bindings'])
 add('execution_'+str(index),2,'co_running_process_groups;separate_generations_of_same_original_C_body;shared_fs_struct;all_descendants_drained',name)
name=root+'native/probe.csv.gz';assert table(name)==[dict(cases='64',groups='2',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
for phase in ['first','restored']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/probe.csv.gz');add('parent_'+phase,64,'separate_native_matching_rounds;parent_state_preserved',name)
for slot in range(2):
 name=root+f'native/group-{slot}.csv.gz';native=table(name);assert len(native)==64
 for index,v in enumerate(native):assert v==dict(case=str(index),checks='22',errors='0',shared_mask='1',private_personality='1',shared_inode='1',held_unlinked_bytes='1')
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');add('group_'+str(slot),64,'22_checks_each_round;shared_mask_and_inode;concurrent_private_flags;shared_held_file_bytes;final_execution_table',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
cohorts={version:{pid for pid,v in by_pid.items()if v.get(('__x64_sys_umask',version))==128}for version in [1,2]};assert len(cohorts[1])==len(cohorts[2])==2 and not(cohorts[1]&cohorts[2])
for version,pids in cohorts.items():
 for pid in pids:
  wanted={('__x64_sys_umask',version):128,('__x64_sys_personality',version):66}
  if version==2:wanted.update({(v,1):128 for v in getters})
  assert by_pid[pid]==wanted
 add('generation_'+str(version)+'_workers',len(pids),'two_executions;one_process_group_each;128_umask_and_66_personality_calls_per_worker;no_other_state_generation',name)
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for index in [3,6]:
 parent=commands[index]['pid'];assert len([pid for pid in cohorts[1]if parents[pid]==parent])==len([pid for pid in cohorts[2]if parents[pid]==parent])==1
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,1)for v in active}|{(v,2)for v in states};assert {(v['function'],int(v['version']))for v in counts}==expected
expected_calls={('__x64_sys_umask',1):256,('__x64_sys_umask',2):260,('__x64_sys_personality',1):132,('__x64_sys_personality',2):136,('__x64_sys_getuid',1):256,('__x64_sys_geteuid',1):256}
for key,wanted in sorted(expected_calls.items()):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls==wanted;add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries;parent_calls_separated_by_PID_in_adjacent_table',name)
name=root+'compiled/session-0/sample-misses.csv.gz';misses=table(name);assert len(misses)==6 and all(v['recursion_misses']=='0'for v in misses)
retired=commands[10];assert retired['detached_observers']==6 and len(retired['retired'])==6;ids={v['program_id']for v in retired['retired']};assert len(ids)==6
programs=commands[11]['programs'];assert {v['program_id']for v in programs}==ids and all(not v['resident']and v['lookup_errno']==-2 for v in programs);add('retired_program_IDs',6,'all_ID_lookups_ENOENT;both_generations_and_credential_batch;no_recursion_misses',root+'compiled/session-0/commands.jsonl.gz')
loads=defaultdict(list)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in active];assert len(functions)==1;function=functions[0]
 assert next(int(v['btf_id'])for v in exports if v['function']==function)>0
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 loads[function].append(int(matched[1]));add(function+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit;verified_before_publication',str(log.relative_to(r)))
assert {v:len(values)for v,values in loads.items()}=={v:(2 if v in states else 1)for v in active}
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==4 and all(v['equal']for v in diffs);add('native_comparisons',4,'two_parent_summaries_and_two_final_group_tables',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('all_recorded_kvm_boots',2,'separate_native_and_compiled_guests','shared')
add('new_function_names',0,'previously_admitted_original_C;new_task_scope_and_shared_state_execution;no_new_algorithm_or_benefit_measurement','shared')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
