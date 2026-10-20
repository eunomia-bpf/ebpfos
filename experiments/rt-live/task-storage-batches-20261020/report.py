#!/usr/bin/env python3
"""Check compiled task-storage validation, bucket accounting and live task values."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-task-storage-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'bpf_local_storage_map_alloc_check','bpf_local_storage_map_mem_usage'}
assert {v['function']for v in prepared}==fresh and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==64;valid=[]
for i,v in enumerate(cases):
 variant=i%8;error=0 if variant<4 else 7 if variant==7 else 22
 assert v['case']==str(i)and v['variant']==str(variant)and int(v['errno'])==error
 if not error:
  assert int(v['bucket_bytes'])>0 and v['bucket_bytes']==v['populated_bytes']==v['duplicate_bytes']==v['after_exit_bytes']
  assert v['self_retained']==v['child_removed']=='1'and v['dead_lookup_errno']=='2';valid.append(v)
 else:assert all(v[k]=='0'for k in ['bucket_bytes','populated_bytes','duplicate_bytes','after_exit_bytes','self_retained','child_removed','dead_lookup_errno'])
assert len(valid)==32
for check,count,unit in [('creation_controls',64,'cases;32_accept;24_EINVAL;8_E2BIG'),('task_attached_values',64,'per_execution;self_and_live_child'),('duplicate_update_refusals',32,'EEXIST;original_value_preserved'),('existing_value_updates',32,'self_value_updated'),('live_child_deletes',16,'successful_explicit_deletions'),('dead_pidfd_lookup_refusals',32,'ENOENT;no_reclamation_timing_claim'),('self_values_retained_after_child_exit',32,'values'),('retired_parent_original_descriptors',32,'descriptors;child_inherited_original_until_exit')]:add(check,count,unit,name)
add('reported_bucket_bytes',valid[0]['bucket_bytes'],'native_report;dynamically_allocated_elements_excluded',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('maps_'+phase,64,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function,expected in [('bpf_local_storage_map_alloc_check',128),('bpf_local_storage_map_mem_usage',256),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function,expected in [('bpf_local_storage_map_alloc_check',64),('bpf_local_storage_map_mem_usage',128)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'bpf_local_storage_map_alloc_check',58),(7,'bpf_local_storage_map_mem_usage',20)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
