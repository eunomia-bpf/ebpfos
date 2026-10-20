#!/usr/bin/env python3
"""Check refusal leaves bindings and history untouched, then publish the verified batch."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-mixed-admission-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert {v['function']for v in prepared}=={'range_tree_init','bpf_dynptr_set_null'}and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==21
assert all(v['errno']==(-125 if i==2 else 0)for i,v in enumerate(commands))
old={'__x64_sys_getuid','__x64_sys_geteuid'};fresh={'range_tree_init','bpf_dynptr_set_null','array_map_delete_elem'}
failed=commands[2];assert not failed['partial']and not failed['recovery_pending']
assert failed['bindings']==commands[0]['bindings']==commands[3]['bindings']and set(failed['active'])==old
byname={v['function']:v for v in failed['functions']};assert set(byname)=={'range_tree_init','btf_check_sorted','array_map_delete_elem'}
for n in ['range_tree_init','array_map_delete_elem']:assert byname[n]['stage']=='current_image_verified'and not byname[n]['applied']and byname[n]['errno']==-125
assert byname['btf_check_sorted']['stage']=='program_load'and byname['btf_check_sorted']['errno']==-13 and not byname['btf_check_sorted']['applied']
add('mixed_batch_refusal',-125,'both_old_bindings_preserved; no_partial_publication_or_recovery',name)
assert not commands[7]['bindings']and not commands[7]['active'];add('rollback_after_refusal',0,'active_bindings; refused_batch_did_not_append_history',name)
for i,count in [(0,2),(3,2),(8,2),(10,5),(14,0),(15,5),(19,0),(20,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert {v['function']for v in commands[10]['functions']}==fresh
for v in commands[10]['functions']:
 assert v['applied']and v['errno']==0 and v['stage']==('current_image_verified'if v['function']=='bpf_dynptr_set_null'else'resident')
assert commands[15]['bindings']==commands[10]['bindings'];add('later_verified_batch_publication',3,'functions; two_new_initializer_names_and_one_prior_callback',name)
for i in [1,4,5,6,9,11,12,13,16,17,18]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
for phase in ['refused','active','restored']:
 for stem in ['maps','arenas']:
  name=root+'compiled/'+stem+'-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+stem+'.csv.gz');add(stem+'_'+phase,64,'native_matching_cases',name)
name=root+'native/arenas.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),pages=str(1+i%16),mapped='1',descriptor_alias='1',metadata='1')
add('arena_mapping_and_metadata_controls',64,'per_execution; unallocated_pages_are_not_faulted',name)
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 entries=1+i%8 if i<32 else 4+(i-32)%4
 assert int(v['entries'])==entries and int(v['retained_values'])==entries
 assert int(v['rejected_deletes'])==(3 if i<32 else 1)
add('array_refusals_preserving_values',96,'per_execution',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==old|fresh
for function,expected in [('array_map_delete_elem',192),('range_tree_init',0),('bpf_dynptr_set_null',0),('__x64_sys_getuid',1285),('__x64_sys_geteuid',1285)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i,expected in [(5,0),(11,96),(16,96)]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='array_map_delete_elem'and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_array_map_delete_elem',actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for number,function,instructions in [(5,'range_tree_init',9),(8,'array_map_delete_elem',9),(10,'bpf_dynptr_set_null',7)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'compiled/session-0/candidate7.verifier.gz';log=read(name);assert 'R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'in log and 'processed 2 insns (limit 1000000)'in log;add('btf_check_sorted','R1 map_value does not satisfy typed pointer argument','raw_verifier_refusal; not_published_or_executed',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==11 and all(v['equal']for v in diffs);add('native_comparisons',11,'separate_native_matching_files',name)
name='initial-arena-driver-build-command.json.gz';initial=value(name);assert initial['rc']==1 and 'undeclared identifier'in initial['stderr'];add('initial_host_UAPI_header',1,'host_build_failure; frozen_image_UAPI_selected',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
