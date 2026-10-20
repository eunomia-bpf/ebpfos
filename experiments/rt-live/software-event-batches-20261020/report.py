#!/usr/bin/env python3
"""Check software-event mutation, incremental publication and separate native results."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-software-event-batches-20261020-01'));p.add_argument('--trace-raw',type=Path,default=Path('results/rt-trace-buffer-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2 and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
names={'perf_swevent_start','perf_swevent_stop'}
assert {v['function']for v in commands[2]['functions']}==names
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',2,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/events.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v==dict(case=str(i),event=str(5 if i&1 else 2),pages=str(1+8*(i%4)),disabled_stable='1',enabled_increased='1',paused_stable='1',resumed_increased='1',reset_zero='1',alias='1')
for check,count in [('software_event_control_cases',64),('all_page_fault_cases',32),('minor_page_fault_cases',32),('new_anonymous_pages_touched_across_four_control_phases',3328),('closed_original_descriptors_with_live_alias',64),('active_period_changes',64)]:add(check,count,'per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/events-'+phase+'.csv.gz';assert read(name)==read(root+'native/events.csv.gz');add(phase,64,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('perf_swevent_start',128),('perf_swevent_stop',128),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function in sorted(names):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==64;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function in [(5,'perf_swevent_start'),(7,'perf_swevent_stop')]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert 'processed 8 insns (limit 1000000)'in read(name);add(function,8,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_complete_native_compiled_pair',root+'differential.json.gz')
p=a.trace_raw/'prepare/functions.json.gz';trace=json.loads(gzip.decompress(p.read_bytes()));assert len(trace)==2
for v in trace:
 assert v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 rows.append((v['function'],v['reason'],'host_preparation_only; no_published_calls_or_KVM_run',str(p)))
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
