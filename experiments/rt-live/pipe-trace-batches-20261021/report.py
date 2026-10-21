#!/usr/bin/env python3
"""Check pipe and BTF batch publication and rollback."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-trace-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert fresh=={'account_pipe_buffers','btf_get','workingset_age_nonresident'}
assert {v['function']:v['reason']for v in prepared if v['status']!='emitted'}=={'ring_buffer_record_enable':'native-entry: no_entry_trace_site','ring_buffer_record_disable':'native-entry: no_entry_trace_site'}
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
for i,v in enumerate(cases):assert v==dict(case=str(i),grown='65536',full_shrink_errno='16',shrunk='4096',bytes='12288',sum=str(1024*i*10000+523776))
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('pipe_resize_'+phase,64,'native_matching_pipes;65536_grow;full_shrink_EBUSY;4096_shrink;12288_data_bytes;descriptor_duplication',name)
name=root+'native/queries.csv.gz';queries=table(name);assert queries==[dict(case=str(i),calls='1',type_found='1',module_fd='0')for i in range(50)]
for phase in ['first','restored']:
 name=root+'compiled/queries-'+phase+'.csv.gz';assert read(name)==read(root+'native/queries.csv.gz');add('BTF_lookup_'+phase,50,'native_matching_syscall_program_queries;task_struct_found;vmlinux_returns_no_module_descriptor',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 assert actual==771 if function in old else actual==0
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,8]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  add('command_'+str(i)+'_'+function,actual,'actual_workload_parent_entries;descendants_separate;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,v in enumerate(prepared):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('final_kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
name='unsupported-query-type/guest-checked/native-serial.log.gz';failure=read(name);assert 'program of this type cannot use helper bpf_btf_find_by_name_kind#167'in failure
assert read('unsupported-query-type/guest-checked/native/launch.rc.gz').strip()=='2'
add('initial_native_query_refusal',1,'raw_tracepoint_helper_not_eligible;corrected_to_supported_syscall_program;no_compiled_boot',name)
add('total_kvm_boots',3,'initial_native_refusal_plus_final_pair',name)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
