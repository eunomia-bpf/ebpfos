#!/usr/bin/env python3
"""Check log and pointer-state publication and rollback."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-log-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'}
assert fresh=={'bpf_vlog_init','bpf_dynptr_set_rdonly','bpf_stream_stage_init'}
assert {v['function']:v['reason']for v in prepared if v['status']!='emitted'}=={'inat_get_avx_attribute':'emit: 1'}
for v in prepared:add(v['function'],v['status'],v.get('reason','preparation_status'),name)
prepared=[v for v in prepared if v['status']=='emitted'];root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==128
for i,v in enumerate(cases[:64]):
 type=[1,22,23,27][i%4];entries=4096<<(i%3)if type==27 else 1+i%16
 assert v['kind']=='map'and v['case']==str(i)and int(v['type'])==type and int(v['entries'])==entries and v['errno']=='0'
 assert int(v['bytes'])>0 and v['bytes']==v['duplicate_bytes']
for i,v in enumerate(cases[64:]):assert v==dict(kind='pipe',case=str(i),type='0',entries='32',bytes=str(32000*i+496),duplicate_bytes=str(32000*i+496),errno='0')
for check,count,unit in [('map_accounting_cases',64,'per_execution;hash_queue_stack_ring;original_descriptor_closed'),('pipe_child_exchanges',64,'per_execution;empty_poll_readiness_reply_and_drained_child'),('pipe_words_checked',2048,'per_execution;ordered_256_byte_messages')]:add(check,count,unit,name)
name=root+'native/queries.csv.gz';cases=table(name);assert len(cases)==50
for i,v in enumerate(cases):
 variant=i%5;size=(1<<64)-22 if variant==4 else [0,1,16,32][variant]
 assert v==dict(case=str(i),variant=str(variant),errno='22'if variant==4 else'0',is_rdonly='0',size=str(size))
add('dynamic_pointer_cases',50,'per_execution;40_valid_local_buffers;10_EINVAL_null_descriptors;zero_one_16_32_byte_extents',name)
for phase in ['first','restored']:
 for workload,count in [('maps',128),('queries',50)]:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,count,'native_matching_cases',name)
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
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
name='prepare/20902/component/storage-20902.log.gz';failure=read(name);assert 'physical layout mismatch'in failure and 'LLVM ERROR: live Linux allocation lacks real kernel storage'in failure
add('inat_get_avx_attribute',1,'host_storage_binding_refusal;no_KVM_or_admission_credit',name)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
