#!/usr/bin/env python3
"""Check live arena metadata callbacks and newly admitted address state."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-address-state-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'arena_map_check_btf','arena_map_mem_usage','init_irq_alloc_info','cdev_set_parent','devres_set_node_dbginfo','cpufreq_generic_init'}
selected=[v for v in prepared if v['status']=='emitted'];assert {v['function']for v in selected}==fresh
for v in prepared:
 if v['status']!='emitted':assert v['reason']=='native-entry: no_entry_trace_site';add(v['function'],v['reason'],'not_published;no_live_entry',name)
for v in selected:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),pages=str(1+i%16),btf=str(i&1),errno='0',empty_bytes='0',duplicate_bytes='0',original_closed='1')
add('arena_creation_controls',64,'accepted_cases_per_execution;1_to16_pages;32_with_empty_BTF_struct',name)
add('original_descriptors_closed',64,'per_execution;duplicates_retain_metadata',name)
add('reported_arena_memlock_bytes',0,'native_callback_report_only;not_total_allocation_memory',name)
name=root+'native/hotplug.csv.gz';values=table(name);assert len(values)==16
for i,v in enumerate(values):assert v==dict(case=str(i),worker_cpu='3',unlinked_files='128',offline='1',online='1',child_status='0')
add('cpu_offline_online_cycles',16,'per_execution;cpu3_returned_online',name)
add('retained_unlinked_files',2048,'per_execution;checked_before_descriptor_close',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('maps_'+phase,64,'native_matching_cases',name)
 name=root+'compiled/hotplug-'+phase+'.csv.gz';assert read(name)==read(root+'native/hotplug.csv.gz');add('hotplug_'+phase,16,'native_matching_cycles',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
expected={'arena_map_check_btf':64,'arena_map_mem_usage':256,'__x64_sys_getuid':771,'__x64_sys_geteuid':771,'init_irq_alloc_info':0,'cdev_set_parent':0,'devres_set_node_dbginfo':0,'cpufreq_generic_init':0}
for function,wanted in sorted(expected.items()):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==wanted;add(function,actual,'actual_published_entry_calls;zero_is_admission_credit_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,8]:
 for function,wanted in [('arena_map_check_btf',32),('arena_map_mem_usage',128)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==wanted;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==8;add('closed_component_descriptors',8,'descriptors',name)
import re
for index,v in enumerate(selected):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
for prefix in ['initial','handoff']:
 name=prefix+'-prepare/functions.json.gz'
 for v in value(name):
  if v['status']!='emitted':add(v['function'],v['reason'],'earlier_scoped_preparation;not_published',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
