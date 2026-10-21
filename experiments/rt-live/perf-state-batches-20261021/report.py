#!/usr/bin/env python3
"""Check perf operation state, publication and rollback."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-perf-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert fresh=={'perf_swevent_start','perf_swevent_stop','clockevent_delta2ns'}
assert [v['reason']for v in prepared if v['function']=='shmem_init_inode']==['native-entry: emitted_native_contract_argument_0']
for v in prepared:add(v['function'],v['status'],v.get('reason','preparation_status'),name)
prepared=[v for v in prepared if v['status']=='emitted'];root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),initial_period=str(1000+125*i),updated_period=str(1500+125*i),value='0',time_valid='1',frozen='1')
add('software_event_period_cases',64,'per_execution;enable_period_change_disable_reset_reenable;DUMMY_count_zero;positive_running_time_and_frozen_disabled_values',name)
name=root+'native/hotplug.csv.gz';cases=table(name);assert len(cases)==16
for i,v in enumerate(cases):assert v==dict(case=str(i),worker_cpu='3',unlinked_files='128',offline='1',online='1',child_status='0')
add('cpu_hotplug_cycles',16,'per_execution;worker_pinned_to_cpu3;all_children_drained;cpu3_restored_online',name)
add('unlinked_file_values',2048,'per_execution;open_descriptors_keep_values_after_unlink',name)
for file,prefix in [('maps.csv','maps'),('hotplug.csv','hotplug')]:
 for phase in ['first','restored']:
  name=root+'compiled/'+prefix+'-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+file+'.gz');add(prefix+'_'+phase,64 if prefix=='maps'else 16,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 128 if function in {'perf_swevent_start','perf_swevent_stop'}else 0)
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for i in [3,8]:
 for function in ['perf_swevent_start','perf_swevent_stop']:
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==64
  add('command_'+str(i)+'_'+function,actual,'actual_workload_operation_table_entry_calls',name)
for diagnostic,total,arm in [('native-serial.log.gz',64,'native'),('compiled/session-0/stderr.gz',128,'compiled')]:
 name=root+diagnostic;values=re.findall(r'perf case (\d+) enabled (\d+) running (\d+) value (\d+) checksum (\d+)',read(name));assert len(values)==total
 for index,(case,enabled,running,counter_value,checksum)in enumerate(values):
  assert int(case)==index%64 and int(enabled)>=int(running)>0 and counter_value=='0'
  phase='native'if arm=='native'else'first'if index<64 else'restored'
  add('perf_enabled_'+phase+'_'+case,int(enabled),'diagnostic_ns;not_an_individual_call_cost',name)
  add('perf_running_'+phase+'_'+case,int(running),'diagnostic_ns;not_an_individual_call_cost',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,v in enumerate(prepared):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
diagnostic=r/'report-extraction-refusal.json.gz'
if diagnostic.exists():
 failed=value('report-extraction-refusal.json.gz');assert failed['rc']==1 and "'str' object is not callable"in failed['stderr'];add('report_name_collision_repaired',1,'host_extraction_only;no_guest_rerun','report-extraction-refusal.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
