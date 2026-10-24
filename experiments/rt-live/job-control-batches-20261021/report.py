#!/usr/bin/env python3
"""Check signal/job-control admission and stop/continue controls."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-job-control-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
prepared=value('expanded/functions.json.gz');fresh={'siginfo_layout','next_signal'};attempted=fresh;old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
refusals={name:'image-link: 7'for name in ['task_set_jobctl_pending','task_clear_jobctl_pending','task_clear_jobctl_trapping']}
assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==attempted
for v in prepared:
 if v['function']in refusals:assert v['reason']==refusals[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),'expanded/functions.json.gz')
if(r/'functions.json.gz').exists():
 initial=value('functions.json.gz');assert len(initial)==3 and all(v['status']=='native'and v['reason']=='image-link: 7'for v in initial)
 add('initial_task_state_offers',3,'preparation_only;no_initial_guest_or_admission_credit','functions.json.gz')
for function,ident in [('task_set_jobctl_pending',3183),('task_clear_jobctl_pending',3179),('task_clear_jobctl_trapping',3205)]:
 name=f'expanded/wave-final/{ident}/image-link.log.gz';assert re.search(r'image-link: unmatched source storage type \d+ task_struct',read(name))
 add(function+'_layout_refusal','unmatched_source_task_struct','source_to_execution_layout_matching_refused',name)
root='guest-checked/';check_plan(value(root+'plan.json.gz'),r/'guest-checked')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==attempted|set(refusals)and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function,reason in refusals.items():
 v=outcomes[function];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
add('new_verified_exports',2,'independent_component;resident_credential_bindings_preserved',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','child_checks','child_errors','first_stop','second_stop','third_stop','continues','exit_code','dead_errno']]==['28','0','7','0','19','19','19','3','0','3']
add('child_stop_and_continue_cases',64,'per_execution;28_parent_checks_and_7_child_checks;self_and_group_SIGSTOP;three_SIGCONT;nonconsuming_waitid_stop_continue_exit_then_waitpid;reaped_child_ESRCH',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;includes_controller_and_output;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid']
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==str(pid)and v['tgid']==str(pid))
  add('command_'+str(index)+'_'+function+'_calls',actual,'actual_parent_entry_calls;includes_workload_output',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
for function in sorted(attempted):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'))
  exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  text=gzip.decompress(path.read_bytes()).decode()
  if any(v['function']==function for v in exported)or "('"+function+"')"in text or 'Validating '+function+'()'in text:matches.append((path,text,exported))
 assert len(matches)==1;path,text,exported=matches[0];matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched
 assert int(matched[1])>0
 attempts=path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz'));loads=list(csv.DictReader(gzip.decompress(attempts.read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('kvm_boots',2,'one_native_and_one_compiled_boot',root+'differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
