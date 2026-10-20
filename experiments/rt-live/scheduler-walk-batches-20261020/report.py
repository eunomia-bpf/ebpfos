#!/usr/bin/env python3
"""Record scheduler publication without promoting zero counters to execution evidence."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-scheduler-walk-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2
for v in prepared:
 if v['function']=='mas_pause':assert v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 else:assert v['function']=='init_entity_runnable_average'and v['status']=='emitted'
 add(v['function'],v.get('reason',v['status']),'preparation_status; not_execution',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,3),(5,0),(6,3),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert len(commands[2]['functions'])==1 and commands[2]['functions'][0]['function']=='init_entity_runnable_average'
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',1,'function; zero_observed_body_calls',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/workers.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 children=2+i%3;assert v==dict(case=str(i),children=str(children),pages='8',child_checks=str(16*children),parent_checks='8',reaped=str(children))
for check,count in [('concurrent_fork_cases',64),('children_reaped',191),('child_private_copy_checks',3056),('parent_private_copy_checks',512)]:add(check,count,'per_execution; native_controls_not_initializer_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/workers-'+phase+'.csv.gz';assert read(name)==read(root+'native/workers.csv.gz');add(phase,64,'native_matching_cases; published_body_unreached',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('init_entity_runnable_average',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==3;add('closed_component_descriptors',3,'descriptors',name)
name=root+'compiled/session-0/candidate5.verifier.gz';assert 'processed 35 insns (limit 1000000)'in read(name);add('init_entity_runnable_average',35,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files; no_initializer_execution_claim',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
