#!/usr/bin/env python3
"""Check RCU state publication, caller interfaces and rollback."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-radix-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert fresh=={'rcu_segcblist_add_len','rcu_segcblist_inc_len','rcu_segcblist_disable','rcu_segcblist_insert_count'}
refused={v['function']:v['reason']for v in prepared if v['status']!='emitted'}
assert refused=={'radix_tree_node_ctor':'native-entry: emitted_native_contract_argument_0','ftrace_init_trace_array':'native-entry: no_entry_trace_site','init_once.15498':'emit: missing_source_or_native_entry'}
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
for i,v in enumerate(cases):assert v==dict(case=str(i),bytes='4096',first=str(0x1234567800000000+512*i),last=str(0x1234567800000000+512*i+511))
add('simultaneously_mounted_filesystems',64,'per_execution;all_512_words_checked_in_each_file;all_files_unlinked_and_unmounted',name)
add('checked_file_words',32768,'per_execution;64_times_512',name)
name=root+'native/hotplug.csv.gz';cases=table(name);assert len(cases)==16
for i,v in enumerate(cases):assert v==dict(case=str(i),worker_cpu='3',unlinked_files='128',offline='1',online='1',child_status='0')
add('cpu_hotplug_cycles',16,'per_execution;worker_pinned_to_cpu3;all_children_drained;cpu3_restored_online',name)
add('unlinked_file_values',2048,'per_execution;open_descriptors_keep_values_after_unlink',name)
for file,prefix in [('maps.csv','maps'),('hotplug.csv','hotplug')]:
 for phase in ['first','restored']:
  name=root+'compiled/'+prefix+'-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+file+'.gz');add(prefix+'_'+phase,64 if prefix=='maps'else 16,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,v in enumerate(prepared):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
