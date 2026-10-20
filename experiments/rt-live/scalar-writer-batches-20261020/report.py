#!/usr/bin/env python3
"""Extract scoped publication, real entry counts, record layouts and exec outcomes."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-scalar-writer-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==3 and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-writers/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,5),(5,0),(6,5),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
names={'bprm_stack_limits','perf_event__id_header_size','hrtimer_forward'}
assert {v['function']for v in commands[2]['functions']}==names
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',3,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/writers.csv.gz';cases=table(name);assert len(cases)==113
perf=[v for v in cases if v['kind']=='perf'];execute=[v for v in cases if v['kind']=='exec'];timers=[v for v in cases if v['kind']=='timer']
assert len(perf)==64 and len(execute)==48 and timers==[dict(kind='timer',case='0',extent='1',result='0')]
for i,v in enumerate(perf):assert v==dict(kind='perf',case=str(i),extent=str(32+8*i.bit_count()),result='0')
for i,v in enumerate(execute):assert v==dict(kind='exec',case=str(i),extent=str(262144 if i&1 else 8388608),result=str(42 if i&1 and i%3==0 else 0))
for check,count in [('perf_sample_id_trailer_combinations',64),('exec_argument_and_stack_cases',48),('accepted_exec',40),('oversized_exec_E2BIG',8),('periodic_software_clock_workload',1)]:add(check,count,'cases_per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/writers-'+phase+'.csv.gz';assert read(name)==read(root+'native/writers.csv.gz');add(phase,113,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function in sorted(names|{'__x64_sys_getuid','__x64_sys_geteuid'}):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 assert actual>0
 if function=='bprm_stack_limits':assert actual==100
 if function=='perf_event__id_header_size':assert actual==130
 if function.startswith('__x64_'):assert actual==771
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function,expected in [('perf_event__id_header_size',65),('hrtimer_forward',None)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual>0 and(expected is None or actual==expected);add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for number,function,instructions in [(5,'bprm_stack_limits',45),(7,'perf_event__id_header_size',29),(9,'hrtimer_forward',130)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='127';add('initial_driver_path_typo',127,'native_launch_status; corrected_before_compiled_boot',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'one_initial_native_launch_failure_then_one_complete_native_compiled_pair',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
