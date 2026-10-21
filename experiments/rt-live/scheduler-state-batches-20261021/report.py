#!/usr/bin/env python3
"""Check scheduler batch publication, live process state and rollback."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-scheduler-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert fresh=={'init_cfs_rq','init_entity_runnable_average','init_dl_rq_bw_ratio','update_rq_avg_idle'}
assert [v['reason']for v in prepared if v['function']=='init_dl_rq']==['emit: missing_compiled_dependency']
for v in prepared:add(v['function'],v['status'],v.get('reason','preparation_status'),name)
prepared=[v for v in prepared if v['status']=='emitted'];root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192
for i,v in enumerate(cases[:128]):
 bits=struct.unpack('<Q',struct.pack('<d',(i+1)*0.5+0.25))[0]
 assert v==dict(kind='process',case=str(i),signal='10',rounding='0',value=str(bits))
for i,v in enumerate(cases[128:]):assert v==dict(kind='terminal',case=str(i),signal='0',rounding='0',value=str(0x1234567800000000+i))
add('concurrent_fork_exec_children',128,'per_execution;SIGUSR1_delivered;exec_resets_inherited_rounding;parent_rounding_preserved',name)
add('live_terminal_pairs',64,'per_execution;simultaneous_master_slave_pairs;64_bit_data_equal',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('process_and_terminal_'+phase,192,'native_matching_cases',name)
name=root+'native/hotplug.csv.gz';hotplug=table(name);assert len(hotplug)==16
for i,v in enumerate(hotplug):assert v==dict(case=str(i),worker_cpu='3',unlinked_files='128',offline='1',online='1',child_status='0')
for phase in ['first','restored']:
 name=root+'compiled/hotplug-'+phase+'.csv.gz';assert read(name)==read(root+'native/hotplug.csv.gz')
 add('cpu_hotplug_'+phase,16,'native_matching_cycles;cpu3_restored_online;all_children_drained;2048_unlinked_file_values',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,8]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  add('command_'+str(i)+'_'+function,actual,'actual_workload_parent_entries;descendants_separate;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,v in enumerate(prepared):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
if(r/'missing-type-pass/prepare/functions.json.gz').exists():
 name='missing-type-pass/prepare/functions.json.gz';failed=value(name);assert len(failed)==5 and all(v['reason']=='native-boundary: 1'for v in failed)
 for v in failed:
  log=read('missing-type-pass/prepare/'+str(v['id'])+'/native-boundary.log.gz');assert 'cannot open shared object file: No such file or directory'in log
 add('missing_borrowed_type_pass_rebuilt',5,'host_setup_failures_only;no_semantic_refusal_or_KVM_credit;rebuild_committed_source_in_own_work_directory',name)
assert value('types-build-command.json.gz')['rc']==0
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
