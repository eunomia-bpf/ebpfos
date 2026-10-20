#!/usr/bin/env python3
"""Check publication and actual Bloom validator calls with complete syscall buffers."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-filter-allocation-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'bloom_map_alloc_check','bloom_map_check_btf'}
assert len(prepared)==3
for v in prepared:
 if v['function']in fresh:assert v['status']=='emitted'
 else:assert v['function']=='queue_stack_map_alloc_check'and v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 add(v['function'],v['status'],v.get('reason','prepared_for_current_image'),name)
root='guest-zeroed-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
for header in ['', 'host-']:
 name=root+'native/'+header+'maps.csv.gz';cases=table(name);assert len(cases)==128
 for i,v in enumerate(cases):
  variant=i%16;error=7 if variant==3 else 22 if variant in [4,5,6,7,8,10,14]else 0
  assert v['case']==str(i)and v['variant']==str(variant)and int(v['errno'])==error
  assert int(v['membership'])==int(v['retained_after_refusal'])==(error==0)
 add(header+'native_bloom_controls',128,'cases;64_accept;8_E2BIG;56_EINVAL;16_accept_with_BTF',name)
 assert read(name)==read(root+'native/maps.csv.gz')
 for phase in ['first','restored']:
  name=root+'compiled/'+header+'maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+header+'maps.csv.gz');add(header+'maps_'+phase,128,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function,expected in [('bloom_map_alloc_check',480),('bloom_map_check_btf',64),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,4,8,9]:
 for function,expected in [('bloom_map_alloc_check',120),('bloom_map_check_btf',16)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls; other_rejections_may_precede_this_check',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'bloom_map_alloc_check',19),(7,'bloom_map_check_btf',17)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('final_native_comparisons',7,'separate_native_matching_files',name)
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='11';assert 'Bloom case 0 variant 0 errno 22 expected 0'in read('guest-checked/native-serial.log.gz');add('initial_native_union_tail_failure',11,'workload_exit_status; host_header_union_initializer_left_tail_unspecified',name)
name='guest-uapi-checked/differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('intermediate_image_header_comparisons',5,'separate_native_matching_files; complete_zeroing_added_afterward',name)
for name in ['host-before-zero.ll.gz','host-after-zero.ll.gz']:assert 'define dso_local i32 @main()'in read(name);add(name,1,'retained_host_compiler_diagnostic; not_execution_evidence',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',5,'one_initial_failed_native; intermediate_pair; final_pair',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
