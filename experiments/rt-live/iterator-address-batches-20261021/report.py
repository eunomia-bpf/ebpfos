#!/usr/bin/env python3
"""Check batch publication, numeric ranges and owned arena allocations."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-iterator-address-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'bpf_iter_num_new','bpf_iter_num_destroy','bpf_arena_get_user_vm_start','bpf_arena_get_kern_vm_start'}
assert {v['function']for v in prepared}==fresh and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==134
iterators=[v for v in cases if v['kind']=='iterator'];arenas=[v for v in cases if v['kind']=='arena'];assert len(iterators)==70 and len(arenas)==64
starts=[0,3,-2,-2147483648,9,-2147483648,2147483644];ends=[0,7,1,-2147483644,8,2147483647,2147483647]
for i,v in enumerate(iterators):
 variant=i%7;error=22 if variant==4 else 7 if variant==5 else 0;count=0 if variant==0 or error else 3 if variant in [2,6]else 4
 assert v['case']==str(i)and int(v['variant'])==variant and int(v['start'])==starts[variant]and int(v['end'])==ends[variant]and int(v['errno'])==error and int(v['count'])==count
 assert [int(v['value'+str(j)])for j in range(4)]==[starts[variant]+j if j<count else 0 for j in range(4)]
for i,v in enumerate(arenas):
 allocation=i<32;assert v==dict(kind='arena',case=str(i%32),variant='1'if allocation else'2',start='0',end='0',errno='0',count='512'if allocation else'0',value0='1'if allocation else'0',value1='1'if allocation else'0',value2='1'if allocation else'0',value3='0')
for check,count,unit in [('numeric_iterator_controls',70,'per_execution;50_accept;10_EINVAL;10_E2BIG'),('numeric_positions_checked',140,'per_execution;negative_and_integer_boundary_ranges'),('arena_pages_allocated',32,'per_execution;distinct_owned_pages_within_mapped_extent'),('arena_zero_words_checked',16384,'per_execution;only_after_successful_allocation'),('arena_written_words_checked',16384,'per_execution;all_512_words_per_owned_page'),('arena_free_requests',32,'per_execution;no_access_after_free')]:add(check,count,unit,name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('maps_'+phase,134,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
expected={v:771 if v in old else 140 if v.startswith('bpf_iter')else 0 for v in allnames}
for function,wanted in sorted(expected.items()):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==wanted;add(function,actual,'actual_published_entry_calls;zero_is_admission_credit_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==(70 if function.startswith('bpf_iter')else 0);add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,v in enumerate(prepared):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
name='header-iterator-build-command.json.gz';assert value(name)['rc']==1 and "redefinition of 'bpf_iter_num'"in value(name)['stderr'];add('client_header_redefinition',1,'host_build_failure;removed_duplicate_public_UAPI_definition',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
