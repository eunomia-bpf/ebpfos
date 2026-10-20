#!/usr/bin/env python3
"""Check preserved refusals, source-loop recovery and actual published calls."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-callable-query-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';initial=value(name);assert len(initial)==3 and all(v['status']=='emitted'for v in initial)
for v in initial:add(v['function'],'emitted','initial_preparation_status',name)
name='guest-checked/compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()]
refusal=commands[2];assert refusal['errno']==-125 and len(refusal['active'])==2
assert set(refusal['active'])=={'__x64_sys_getuid','__x64_sys_geteuid'}
expected={'bpf_prog_array_copy_info':-13,'btf_find_next_decl_tag':-7,'bpf_core_essential_name_len':-7}
assert {v['function']:v['errno']for v in refusal['functions']}==expected
add('initial_atomic_batch',-125,'refused; old_two_bindings_retained',name)
for number,function,message,processed in [(5,'bpf_prog_array_copy_info','mem_size=4 off=4 size=4',813),(6,'btf_find_next_decl_tag','8193 jumps',161907),(7,'bpf_core_essential_name_len','8193 jumps',126981)]:
 name=f'guest-checked/compiled/session-0/candidate{number}.verifier.gz';text=read(name)
 assert ('Validating '+function+'()')in text and message in text
 assert f'processed {processed} insns (limit 1000000)'in text
 add(function,message,'initial_L1_verifier_refusal',name)
 add(function,processed,'processed_before_refusal',name)
name='fixed/source-bounds-9732-command.json.gz';proof=value(name);assert proof['rc']==0
assert 'ebpfos-source-loop-iterators'in ' '.join(proof['argv'])
assert 'finite_memory_loop_iterator bpf_core_essential_name_len state_bits=32 digits=2'in proof['stderr']
add('composed_source_scan',32,'source_maximum_bits; two_numeric_iterators',name)
name='source-controls-command.json.gz';control=value(name);assert control['rc']==0 and 'source_bound_controls=15 errors=0'in control['stdout']
add('source_loop_controls',15,'compiler_controls_passed',name)
name='fixed/prepare/functions.json.gz';fixed=value(name)
assert any(v['function']=='bpf_core_essential_name_len'and v['status']=='emitted'for v in fixed)
root='guest-source-iterators/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()]
assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,3),(6,0),(7,3),(11,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert len(commands[2]['functions'])==1
assert commands[2]['functions'][0]['function']=='bpf_core_essential_name_len'
assert commands[2]['functions'][0]['applied']and commands[2]['functions'][0]['stage']=='current_image_verified'
for i in (1,3,4,5,8,9,10):assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('bpf_core_essential_name_len',14),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i,count in [(4,9),(9,5)]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='bpf_core_essential_name_len'and int(v['pid'])==commands[i]['pid']);assert actual==count
 add('command_'+str(i),actual,'actual_type_workload_query_calls',name)
name=root+'native/widths.csv.gz';widths=table(name);assert len(widths)==512
assert {(int(v['width']),int(v['index']))for v in widths}=={(width,i)for width in (8,16,32,64)for i in range(128)}
assert all(v['result_matches']==v['wrong_type_refused']=='1'for v in widths)
name=root+'native/arrays.csv.gz';arrays=table(name);assert len(arrays)==204 and all(v['ids_match']=='1'for v in arrays)
assert {e:sum(v['errno']==str(e)for v in arrays)for e in (0,7,17,28)}=={0:135,7:3,17:2,28:64}
for phase in ('first','restored'):
 for test,count in [('arrays',204),('widths',512)]:
  name=root+'compiled/'+test+'-'+phase+'.csv.gz';assert read(name)==read(root+'native/'+test+'.csv.gz')
  add(phase+'_'+test,count,'native_matching_cases',name)
for arm in ('native','compiled'):
 name=root+arm+'/width-wrong.log.gz';assert 'R1 is of type task_struct but vm_area_struct is expected'in read(name)
 add(arm+'_wrong_pointer','task_struct versus vm_area_struct','verifier_argument_refusal',name)
 name=root+arm+'/version.gz';text=read(name).strip();assert 'Linux version 7.1.8 'in text and 'clang version 18.1.3'in text
 add(arm+'_image',text,'guest_kernel_version',name)
name=root+'differential.json.gz';diff=value(name);assert len(diff)==7 and all(v['equal']for v in diff)
add('native_comparisons',7,'separate_native_matching_files',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==3;add('closed_component_descriptors',3,'descriptors',name)
name=root+'compiled/session-0/candidate5.verifier.gz';text=read(name);match=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert match and int(match[1])==1366
add('bpf_core_essential_name_len',1366,'processed_instructions_at_successful_L1_admission',name)
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
