#!/usr/bin/env python3
"""Check nonempty BTF field-record equality, map references and compiled entry counts."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-field-record-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2 and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert {v['function']for v in commands[2]['functions']}=={'btf_record_equal','btf_type_is_i32'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',2,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and [int(v['case'])for v in cases]==list(range(192))
assert {e:sum(v['errno']==str(e)for v in cases)for e in [0,22]}=={0:96,22:96}
assert all(v['roundtrip']==('1'if v['errno']=='0'else'0')for v in cases)
for i,v in enumerate(cases[:128]):
 variant=i%8;assert int(v['variant'])==variant and v['key_type']=='1'
 assert (v['errno']=='0')==(variant<3)
 assert v['other_btf']==('1'if variant==2 else'0')
 assert (int(v['template_value']),int(v['candidate_value']))==[(9,9),(5,5),(5,5),(5,6),(5,7),(6,8),(9,5),(5,9)][variant]
for i,v in enumerate(cases[128:]):
 variant=i%4;assert int(v['variant'])==variant and int(v['key_type'])==[1,3,10,4][variant]
 assert (v['errno']=='0')==(variant!=3)
for check,count in [('typed_map_cases',192),('accepted_metadata_and_data_roundtrips',96),('field_record_comparisons',128),('same_offset_records_from_second_BTF_load',16),('changed_spin_lock_offsets_refused',48),('missing_or_extra_record_refused',32),('integer_key_cases',64),('struct_key_refused',16)]:add(check,count,'cases_per_execution',name)
add('nonempty_one_field_record_pairs',160,'cases_across_two_executions; source_requires_byte_comparison_after_equal_counts; not_a_separate_subprogram_counter',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add(phase,192,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('btf_record_equal',256),('btf_type_is_i32',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='btf_record_equal'and int(v['pid'])==commands[i]['pid']);assert actual==128;add('command_'+str(i)+'_btf_record_equal',actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'btf_type_is_i32',76),(7,'btf_record_equal',673)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
