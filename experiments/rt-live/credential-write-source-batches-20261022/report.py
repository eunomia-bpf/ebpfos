#!/usr/bin/env python3
"""Check original user-output execution beside isolated shared-state task views."""
import argparse,csv,gzip,json,re,sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-credential-write-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(k,v,u,n):rows.append((k,v,u,str(r/n)))
outputs={'__x64_sys_getresuid','__x64_sys_getresgid'};group='__x64_sys_getgroups';states={'__x64_sys_umask','__x64_sys_personality'};getters={'__x64_sys_getuid','__x64_sys_geteuid'}
initial=value('pipeline-functions.json.gz');assert len(initial)==3
for v in initial:
 assert v['status']=='native'and v['stage']=='native-boundary'and 'image is missing declared parameter DECL_TAG'in v['reason']
 add(v['function']+'_old_image_refusal',v['stage'],v['reason'].splitlines()[0],'pipeline-functions.json.gz')
for n in ['image-initial-argument-refusal.json.gz','encoded-image-initial-argument-refusal.json.gz']:
 v=value(n);assert v['rc']==2;add('host_argument_refusal',2,v['stderr'].splitlines()[-1],n)
v=value('image-command.json.gz');assert v['rc']==1 and 'unrecognized option'in v['stderr'];add('system_encoder_refusal',1,'host_BTF_preparation_only;no_KVM_or_verifier_verdict','image-command.json.gz')
for v in value('encoder-versions.json.gz'):add('encoder',v['stdout'].strip(),v['argv'][0],'encoder-versions.json.gz')
control=value('repair/native-null-role-controls-command.json.gz');assert control['rc']==0 and '7 native argument-role controls passed'in control['stdout']
controls=value('repair/summary.json.gz');assert len(controls)==14 and len({v['function']for v in controls})==7
for v in controls:add('null_role_'+v['function']+'_'+v['variant'],v['checks'],'inserted_guards;null_contract_conflicts='+str(v['conflicts'])+';host_compiler_control_not_BPF_execution','repair/summary.json.gz')
for n in ['encoded-image-command.json.gz','complete-syscall-types-command.json.gz','final-image-command.json.gz']:assert value(n)['rc']==0
assert 'ebpfos_native_put_user_4'in read('selected-user-write.def.gz')and 'arg:address'in read('selected-user-write.def.gz')and '"user"'in read('selected-user-write.def.gz')
prepared=value('repaired-pipeline-functions.json.gz');by_name={v['function']:v for v in prepared};assert len(by_name)==7 and all(by_name[n]['status']=='emitted'for n in outputs|states|getters)
published={n for n,v in by_name.items()if v['status']=='emitted'};new=published-states-getters
for v in prepared:add(v['function']+'_source_preparation',v['status'],(v.get('reason')or'original_C_with_existing_checked_user_store_registered').splitlines()[0],'repaired-pipeline-functions.json.gz')
summary=value('repaired-pipeline/summary.json.gz');assert summary['selected']==7 and summary['admitted']>=len(published);add('finite_source_selection',7,'original_C_roots;not_a_whole_image_batch','repaired-pipeline/summary.json.gz')
guard=value('null-guard-readback.json.gz');assert [v['checked_null_comparisons']for v in guard]==[6,3] and all(v['user_store_calls']==3 for v in guard)
for v in guard:add(v['phase']+'_null_guards',v['checked_null_comparisons'],'three_user_store_calls_preserved;actual_kernel_pointer_guards_remain','null-guard-readback.json.gz')
fault=read('shared/compiled-serial.log.gz');assert fault.count('Oops: invalid opcode:')==3 and 'bpf_prog_'in fault and '__x64_sys_getresuid+0x170'in fault
add('initial_compiled_faults',3,'NULL_user_output_reaches_inserted_trap_before_checked_store;admission_did_not_establish_execution','shared/compiled-serial.log.gz')
root='repaired/';check_plan(value(root+'plan.json.gz'),r/'repaired');name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==21 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,states),(1,states),(5,states|outputs),(7,published),(13,set()),(14,published),(17,set()),(19,set()),(20,set())]:assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[14]['bindings'];add('exact_binding_rollback',len(published),'same_candidates_and_versions',name)
for i in [0,1,5]:assert not commands[i]['partial']and all(v['applied']and v['stage']=='current_image_verified'for v in commands[i]['functions'])
offered={v['function']:v for v in commands[7]['functions']};assert set(offered)==getters|{group}
for function in getters|({group}if group in published else set()):assert offered[function]['applied']and offered[function]['stage']=='current_image_verified'
if group not in published:
 v=offered[group];assert not v['applied']and v['errno']==-2 and v['preparation_stage']==by_name[group]['stage'];add('group_query_retained_refusal',v['preparation_stage'],by_name[group]['reason'].splitlines()[0],name)
spawn=commands[2];assert spawn['ready']and [v['history']for v in spawn['inherited_views']]==[1,2]
for version,v in enumerate(spawn['inherited_views'],1):assert {x['function']for x in v['bindings']}==states and all(x['version']==version for x in v['bindings'])
for index in [4,10]:assert commands[index]['running']and commands[index]['pid']==spawn['pid']
for index in [3,6,8,9,11,15]:assert commands[index]['children_drained']and commands[index]['wait_status']==0
assert commands[12]['children_drained']and commands[12]['wait_status']==0
name=root+'compiled/first.csv.gz';assert read(name)==read(root+'native/probe.csv.gz');assert table(name)==[dict(cases='64',groups='2',shared_directory_description='1',resume_cookie_preserved='1',shared_filesystem_context='1',parent_state_preserved='1',errors='0')]
workers={}
for slot in range(2):
 name=root+f'compiled/group-{slot}.csv.gz';assert read(name)==read(root+f'native/group-{slot}.csv.gz');assert table(name)==[dict(case=str(i),checks=str(22+5*slot),errors='0',shared_inode='1',shared_position='1',resume_cookie='1',duplicate_position='1',shared_mask='1',private_personality='1')for i in range(64)]
 add('group_'+str(slot)+'_fixed_rounds',64,str(22+5*slot)+'_shared_state_checks',name)
 live=table(root+f'compiled/live-{slot}.csv.gz');assert len(live)==1;workers[slot]={k:int(v)for k,v in live[0].items()};assert workers[slot]['errors']==0 and workers[slot]['pid']==workers[slot]['pgrp']
before={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/before.csv.gz')};after={int(v['slot']):{k:int(x)for k,x in v.items()}for v in table(root+'compiled/after.csv.gz')};progress=0
for slot,live in workers.items():
 assert live['begin_ns']<=before[slot]['read_ns']<after[slot]['read_ns']<=live['end_ns'];delta=after[slot]['iterations']-before[slot]['iterations'];assert delta>0;progress+=delta
 add('group_'+str(slot)+'_batch_progress',delta,'shared_directory_mask_and_private_flag_iterations;not_call_cost',root+'compiled/after.csv.gz')
for phase in ['outputs','groups','restored']:
 name=root+f'compiled/{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');assert table(name)==[dict(case=str(i),checks='69',errors='0')for i in range(64)]
 add('credential_output_'+phase,64,'69_child_checks_each;parent_credential_preservation;four_bad_address_kinds_at_each_of_three_UID_and_GID_outputs;alias_and_group_prefix_faults',name)
name=root+'compiled/release.csv.gz';assert read(name)==read(root+'native/release.csv.gz');assert table(name)==[dict(case=str(i),checks='2',errors='0')for i in range(64)]
name=root+'compiled/session-0/call-counts-pid.csv.gz';by_pid=defaultdict(dict)
for v in table(name):
 key=(v['function'],int(v['version']));pid=int(v['pid']);assert int(v['tgid'])==pid and key not in by_pid[pid];by_pid[pid][key]=int(v['calls'])
for slot,live in workers.items():
 version=slot+1;assert by_pid[live['pid']]=={('__x64_sys_umask',version):128+live['iterations'],('__x64_sys_personality',version):66+live['iterations']}
 add('group_'+str(slot)+'_retained_generation',version,'new_credential_entries_absent_from_old_process_views',name)
parents={int(v['pid']):int(v['parent'])for v in table(root+'compiled/session-0/process-parents.csv.gz')}
for index in [6,8,15]:
 parent=commands[index]['pid'];children={pid for pid,p in parents.items()if p==parent};assert len(children)==64
 for function in outputs:
  assert by_pid[parent][(function,1)]==65 and all(by_pid[pid][(function,1)]==14 for pid in children)
  assert sum(by_pid[pid][(function,1)]for pid in children|{parent})==961
 if group in published and index!=6:assert all(by_pid[pid][(group,1)]==7 for pid in children)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);expected={(v,1)for v in published}|{(v,2)for v in states};assert {(v['function'],int(v['version']))for v in counts}==expected;total=0;new_calls=0
for key in sorted(expected):
 calls=sum(int(v['calls'])for v in counts if(v['function'],int(v['version']))==key);assert calls>0 and calls==sum(v.get(key,0)for v in by_pid.values());total+=calls
 if key[0]in outputs:assert calls==2883
 if key[0]==group:assert calls==896
 if key[0]in getters:assert calls==130
 if key[0]in new:new_calls+=calls
 add(key[0]+'_v'+str(key[1])+'_calls',calls,'actual_compiled_entries',name)
add('new_export_calls',new_calls,'actual_original_C_credential_output_entries;not_a_benefit_measurement',name)
misses=table(root+'compiled/session-0/sample-misses.csv.gz');assert len(misses)==len(expected)and all(v['recursion_misses']=='0'for v in misses)
retired=commands[19]['retired'];assert len(retired)==len(expected)and commands[19]['detached_observers']==len(expected)
ids={v['program_id']for v in retired};assert len(ids)==len(expected)and{v['program_id']for v in commands[20]['programs']}==ids
assert all(not v['resident']and v['lookup_errno']==-2 for v in commands[20]['programs']);add('final_owned_program_IDs_gone',len(ids),'all_ID_lookups_ENOENT_after_drain',root+'compiled/session-0/commands.jsonl.gz')
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));functions=[v['function']for v in exports if v['function']in published];assert len(functions)==1
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 attempts=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
 add(functions[0]+'_named_load',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(log.relative_to(r)))
diffs=value(root+'differential.json.gz');assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'three_credential_output_tables_two_group_tables_parent_and_release',root+'differential.json.gz')
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
serials=list(r.rglob('*.serial.gz'))
for path in serials:assert 'WK_COMPLETE'in gzip.decompress(path.read_bytes()).decode(errors='replace')
add('all_recorded_KVM_boots',len(serials)+4,'source_verification_guests_plus_failed_and_repaired_native_compiled_pairs','.')
add('new_function_names',len(new),'published_original_credential_output_syscalls','repaired-pipeline-functions.json.gz')
prior=Path('experiments/rt-live/regroup-after-exec-views-20261022/results.csv')
for row in csv.DictReader(prior.open()):
 if row['metric']=='paired_ratio_median'and row['baseline']=='unchanged':rows.append(('earlier_'+row['run']+'_per_process_ratio',row['value'],'earlier_mmap_component_only;95pct_interval='+row['low']+':'+row['high']+';not_this_test_or_image',str(prior)))
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(native_comparisons=7,new_functions=len(new),new_calls=new_calls,all_calls=total,group_progress=progress,retired_IDs=len(ids),KVM_boots=len(serials)+4)))
