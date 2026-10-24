#!/usr/bin/env python3
"""Check wait-queue publication, blocked readers and priority-inheritance futexes."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-wait-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={'__init_waitqueue_head','__init_swait_queue_head'}
assert len(prepared)==3 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']=='__futex_hash':assert v['status']=='native'and v['reason']=='native-entry: replacement_result_not_scalar_or_void'
 add(v['function'],v['status'],v.get('reason','prepared_before_guest_admission'),name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==14 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(7,set()),(8,allnames),(13,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,6,9,10,11,12]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name)
assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
add('process_and_terminal_cases',192,'native_cases_per_execution;fork_exec_signal_and_floating_point_state;live_terminal_payloads',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['checks','errors','interrupted_errno','caught','read_bytes','empty_errno','eof']]==['21','0','4','1','8','11','0']
add('blocked_pipe_cases',64,'per_execution;21_checks;two_observed_sleeping_reads;signal_interrupt_preserves_guards;second_wait_transfers_eight_bytes;descriptor_flags;writer_alias_postpones_EOF;EAGAIN_and_hangup',name)
add('blocked_pipe_checks',1344,'checks_per_execution',name)
name=root+'native/pi.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and[v[k]for k in ['initial_owner_matches','waiter_seen','value','final_word','child_error']]==['1','1',str(100000+i),'0','0']
add('contended_PI_futex_cases',64,'per_execution;kernel_waiter_seen_before_release;owner_value_handoff;final_word_zero;worker_joined',name)
for workload in ['maps','console','pi']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz')
  add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function,actual,'actual_published_entry_calls;constructors_unreached_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,5,10,11]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==0
  add('command_'+str(i)+'_'+function,actual,'actual_workload_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name)
assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in enumerate([v['function']for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==9 and all(v['equal']for v in diffs)
add('native_comparisons',9,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
