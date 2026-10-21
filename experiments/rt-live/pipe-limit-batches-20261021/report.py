#!/usr/bin/env python3
"""Check pipe-limit batch publication and unprivileged charge/release differentials."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-limit-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert len(prepared)==2 and fresh=={'too_many_pipe_buffers_soft','too_many_pipe_buffers_hard'}
for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid','account_pipe_buffers'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
add('retained_prior_bindings',3,'UID_exports_and_accounting_component_keep_original_bindings_when_limits_publish',name)
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/limits.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),cycles='2',initial_capacity='65536',capped_capacity='8192',accepted='9',denied_errno='23',checks='54',errors='0')
add('pipe_limit_cycles',128,'per_execution;unprivileged_UID_802;soft_16_pages_hard_32_pages;nine_pipes_then_ENFILE;growth_EPERM;shrink_and_close_release_charge;original_guest_sysctls_restored',name)
for workload in ['maps','limits']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in {'__x64_sys_getuid','__x64_sys_geteuid'}else 0);add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments);add('attached_entry_observers',5,'all_published_functions;zero_counts_are_observed_not_missing_attachments',name)
for index,function in [(5,'account_pipe_buffers'),(7,'too_many_pipe_buffers_hard'),(9,'too_many_pipe_buffers_soft')]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
