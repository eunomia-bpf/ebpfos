#!/usr/bin/env python3
"""Check rejected deletion preserves data and count actual published callback entries."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-map-delete-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2
for v in prepared:
 if v['function']=='queue_stack_map_delete_elem':assert v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 else:assert v['function']=='array_map_delete_elem'and v['status']=='emitted'
 add(v['function'],v.get('reason',v['status']),'preparation_status',name)
root='guest-api-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,3),(5,0),(6,3),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert len(commands[2]['functions'])==1 and commands[2]['functions'][0]['function']=='array_map_delete_elem'
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',1,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases[:32]):
 entries=1+i%8;assert v==dict(case=str(i),type='2',entries=str(entries),rejected_deletes='3',retained_values=str(entries),empty_errno='0')
for i,v in enumerate(cases[32:]):
 entries=4+i%4;assert v==dict(case=str(i+32),type=str(23 if i&1 else 22),entries=str(entries),rejected_deletes='1',retained_values=str(entries),empty_errno='2')
for check,count in [('array_map_cases',32),('array_rejected_deletes',96),('retained_array_values',144),('queue_stack_native_control_cases',32),('queue_stack_values_popped_in_order_after_refusal',176)]:add(check,count,'per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add(phase,64,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('array_map_delete_elem',192),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='array_map_delete_elem'and int(v['pid'])==commands[i]['pid']);assert actual==96;add('command_'+str(i)+'_array_map_delete_elem',actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==3;add('closed_component_descriptors',3,'descriptors',name)
name=root+'compiled/session-0/candidate5.verifier.gz';log=read(name);instructions=int(log.split('processed ')[-1].split(' insns')[0]);assert '(limit 1000000)'in log;add('array_map_delete_elem',instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='12';add('initial_libbpf_return_convention_fixture',12,'native_status; corrected_minus_one_to_negative_errno',name)
name='initial-driver-link-command.json.gz';initial=value(name);assert initial['rc']==1 and 'undefined reference'in initial['stderr'];add('initial_missing_static_libbpf_archive',1,'host_link_failure; fixed_before_KVM',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'initial_failed_native_then_complete_native_compiled_pair',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
