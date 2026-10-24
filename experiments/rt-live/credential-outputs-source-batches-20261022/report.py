#!/usr/bin/env python3
"""Check real credential entries across task-scoped arrivals and image refusals."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-credential-outputs-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
uid={'__x64_sys_getuid','__x64_sys_geteuid'};gid={'__x64_sys_getgid','__x64_sys_getegid'};active=uid|gid
attempted=value('functions.json.gz');assert len(attempted)==8 and all(v['status']=='native'for v in attempted)
for row in attempted:
 if row['function']in ['__x64_sys_getpid','__x64_sys_gettid']:assert row['stage']=='admission'and"extern '__task_pid_nr_ns'"in row['reason']
 else:assert row['stage']=='assembly-requirements'and'CALL64pcrel32'in row['reason']
 add(row['function']+'_source_refusal',row['stage'],row['reason'],'functions.json.gz')
assert value('pipeline/summary.json.gz')==dict(selected=5,compiled=0,admitted=0)
assert value('callable-pipeline/summary.json.gz')==dict(selected=8,compiled=2,admitted=0)
root='task-callers/';check_plan(value(root+'plan.json.gz'),r/'task-callers');assert value('task-callers-command.json.gz')['rc']==0
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,uid),(2,active),(5,set()),(6,active),(9,set()),(12,set())]:assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[6]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in uid]
assert commands[2]['partial']is True;outcomes={v['function']:v for v in commands[2]['functions']}
for function in gid:assert outcomes[function]['applied']and outcomes[function]['stage']=='current_image_verified'and not outcomes[function]['errno']
for row in attempted:
 v=outcomes[row['function']];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'and v['preparation_stage']==row['stage']
case_name=root+'native/credential-probe.csv.gz';cases=table(case_name);assert len(cases)==64
for index,row in enumerate(cases):assert row==dict(case=str(index),parent_checks='15',child_checks='16',errors='0',uid_paths='2',gid_paths='2',parent_unchanged='1')
add('credential_cases',64,'per_execution;15_parent_16_child_checks;real_effective_saved_UID_GID_changes;parent_COW_isolation;local_child_reap',case_name)
for index,phase in [(1,'uid'),(3,'all'),(7,'restored')]:
 execution=commands[index];assert execution['children_drained']is True and not execution['wait_status']and execution['differential']['equal']is True
 name=root+'compiled/credential-'+phase+'.csv.gz';assert read(name)==read(case_name);add('native_comparison_'+phase,64,'matching_cases;31_checks_each',name)
 name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name);pid=str(execution['pid']);expected=uid if phase=='uid'else active
 selected=[v for v in counts if v['pid']==pid];assert {v['function']for v in selected}==expected and all(int(v['calls'])==128 and v['tgid']==pid and v['version']=='1'for v in selected)
 add('observed_parent_entries_'+phase,sum(int(v['calls'])for v in selected),'assigned_task_view_only;128_per_selected_getter',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(768 if function in uid else 512);add(function+'_actual_entries',calls,'UID_two_getters_768_each;GID_two_getters_512_each',name)
by_pid=table(root+'compiled/session-0/call-counts-pid.csv.gz');parents={str(commands[i]['pid'])for i in [1,3,7]};children={v['pid']for v in by_pid if v['pid']not in parents};assert len(children)==192
for pid in children:
 selected=[v for v in by_pid if v['pid']==pid];assert {v['function']for v in selected}in [uid,active]and all(int(v['calls'])==2 and v['pid']==v['tgid']and v['version']=='1'for v in selected)
add('observed_child_processes',192,'two_changed_credential_paths_per_child;inherited_view;all_getters_version1',root+'compiled/session-0/call-counts-pid.csv.gz')
live=commands[4]['programs'];final=commands[12]['programs'];assert len(live)==len(final)==4 and all(v['resident']and not v['lookup_errno']for v in live)and all(not v['resident']and v['lookup_errno']==-2 for v in final)
assert {v['program_id']for v in live}=={v['program_id']for v in final}=={v['program_id']for v in commands[11]['retired']};add('programs_retired',4,'all_four_IDs_no_longer_resident_after_commit_unlink_retire',root+'compiled/session-0/commands.jsonl.gz')
for function in sorted(active):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  if any(v['function']==function for v in csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines())):matches.append(path)
 assert len(matches)==1;path=matches[0].with_name(matches[0].name.replace('.exports.csv.gz','.verifier.gz'));text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched;add(function+'_current_image_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(path.relative_to(r)))
assert len(value(root+'differential.json.gz'))==3
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert'Linux version 7.1.8 'in identity and'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
# The incomplete combined experiments are evidence of refusal, not successes.
history=0
for prefix in ['','diagnostic/']:
 if not(r/(prefix+'receipt-observed-command.json.gz')).exists():continue
 history+=1
 assert value(prefix+'receipt-observed-command.json.gz')['rc']!=0 and read(prefix+'receipt-observed/native/launch.rc.gz').strip()=='0'
 assert not(r/(prefix+'receipt-observed/compiled/launch.rc.gz')).exists();add('incomplete_combined_'+(prefix.strip('/')or'initial'),2,'native_boot_completed;compiled_diagnostic_terminated_after_retaining_serial;no_completion_or_benefit_credit',prefix+'receipt-observed/compiled-serial.log.gz')
if(r/'stalled-guest-termination.json.gz').exists():
 terminations=value('stalled-guest-termination.json.gz');assert len(terminations)==2 and all(v['signal']=='SIGTERM'for v in terminations)
for prefix in ['diagnostic-complete/','compatible/']:
 if not(r/(prefix+'receipt-observed-command.json.gz')).exists():continue
 history+=1
 assert value(prefix+'receipt-observed-command.json.gz')['rc']!=0
 data=[json.loads(line)for line in read(prefix+'receipt-observed/compiled/session-0/commands.jsonl.gz').splitlines()]
 if prefix=='diagnostic-complete/':assert any(v.get('stage')=='native_entry'and v.get('reason')=='missing_native_entry'and v.get('function')in uid for row in data for v in row.get('functions',[]))
 else:assert any('not registered as a KOperation'in gzip.decompress(p.read_bytes()).decode(errors='replace')for p in(r/prefix/'receipt-observed/compiled/session-0').glob('candidate*.verifier.gz'))
 add('combined_refusal_'+prefix.strip('/'),2,'missing_native_BTF_entries'if prefix.startswith('diagnostic')else'other_image_memory_objects_refuse_registered_KOperation_identity;no_joint_benefit_credit',prefix+'receipt-observed/compiled/session-0/commands.jsonl.gz')
serials=list(r.rglob('*.serial.gz'));assert len(serials)==1;assert'WK_COMPLETE'in gzip.decompress(serials[0].read_bytes()).decode(errors='replace')
add('all_recorded_kvm_boots',1+2*(history+1),'one_source_guest;'+str(history)+'_refused_or_incomplete_pairs;one_successful_native_task_pair','task-callers/plan.json.gz')
add('successful_native_comparisons',3,'matching_image_only;two_batches_and_exact_rollback','task-callers/differential.json.gz')
add('new_function_names',0,'four_existing_credential_entries_freshly_verified;all_eight_new_source_attempts_refused','functions.json.gz')
add('new_per_process_benefit_measurements',0,'combined_memory_credential_matrix_not_established;prior_priced_results_remain_separate','task-callers/plan.json.gz')
if(r/'watch-script-host-error.txt.gz').exists():add('diagnostic_wrapper_host_parse_error',1,'corrected_before_starting_any_guest_for_that_attempt','watch-script-host-error.txt.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
