#!/usr/bin/env python3
"""Check source-loop admission, atomic refusal and published parser calls."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-loop-buffer-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);excluded={'bpf_dynptr_adjust','bpf_dynptr_clone'};selected=[v for v in prepared if v['status']=='emitted'and v['function']not in excluded];fresh={v['function']for v in selected};assert fresh=={'__bpf_strtoull','bpf_dynptr_check_size','sha256_init'}
for v in prepared:add(v['function'],v['status']if v['status']=='emitted'else v['reason'],'preparation_status;body_emission_is_not_live_entry_admission',name)
root='admitted-guest/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==140;descriptors=cases[:80];parsers=cases[80:]
starts=[0,8,64,25,0,65,0,4];ends=[64,24,64,24,65,65,64,12]
for i,v in enumerate(descriptors):
 variant=i%8;error=-22 if variant in [3,6]else -34 if variant in [4,5]else 0
 source=(1<<64)-22 if variant==6 else 32 if variant==7 else 64;copy=(1<<64)-22 if variant==6 else 64 if error else ends[variant]-starts[variant]
 first=0 if variant==6 or not copy else(i+(0 if error else starts[variant]))%256;after=0 if variant==6 or not copy else 160+variant
 assert v==dict(kind='descriptor',case=str(i),variant=str(variant),create='-22'if variant==6 else'0',clone='-22'if variant==6 else'0',adjust=str(error),source_size=str(source),clone_size=str(copy),first=str(first),source_after=str(after),parser_result='0',parser_value='0')
results=[1,2,4,3,20,-34,-22,-22,4,3,-22,-22,16,63,-22];values=[0,42,255,63,(1<<64)-1,0,0,0,12,123,0,0,(1<<64)-1,0,0]
for i,v in enumerate(parsers):
 variant=i%15;assert v==dict(kind='parser',case=str(i),variant=str(variant),create='0',clone='0',adjust='0',source_size='0',clone_size='0',first='0',source_after='0',parser_result=str(results[variant]),parser_value=str(values[variant]))
for check,count,unit in [('parser_cases',60,'per_execution;36_success;20_EINVAL;4_ERANGE;63_digit_boundary'),('descriptor_controls',80,'per_execution;unpublished_clone_adjust_methods;metadata_independence_and_shared_buffer_writes'),('descriptor_writes_checked',60,'per_execution;excluding_empty_and_null_descriptors')]:add(check,count,unit,name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('workload_'+phase,140,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function=='__bpf_strtoull':assert actual==120
 add(function,actual,'actual_published_entry_calls;zero_is_admission_credit_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  if function=='__bpf_strtoull':assert actual==60
  add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,v in enumerate(selected):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('final_native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
name='reference-refusal-guest/compiled/session-0/commands.jsonl.gz';refused=[json.loads(v)for v in read(name).splitlines()];assert refused[2]['errno']==-125 and refused[2]['active']==refused[0]['active']and refused[2]['bindings']==refused[0]['bindings'];assert not any(v['applied']for v in refused[2]['functions']);assert {v['function']for v in refused[2]['functions']if v['stage']=='program_load'}==excluded;add('mixed_batch_preserves_prior_bindings',1,'both_descriptor_contracts_refused;parser_also_unpublished',name)
for number,function in [(7,'bpf_dynptr_adjust'),(8,'bpf_dynptr_clone')]:
 name=f'reference-refusal-guest/compiled/session-0/candidate{number}.verifier.gz';assert 'invalid combination of tags'in read(name);add(function,-22,'L1_generated_reference_contract_refusal;not_published',name)
add('kvm_boots',4,'refused_mixed_pair_and_successful_final_native_compiled_pair',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
