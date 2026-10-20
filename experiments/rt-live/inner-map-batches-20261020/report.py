#!/usr/bin/env python3
"""Check metadata callback publication, accepted map references and failed-update isolation."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-inner-map-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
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
assert {v['function']for v in commands[2]['functions']}=={'bpf_map_meta_equal','array_map_meta_equal'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',2,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==144 and [int(v['case'])for v in cases]==list(range(144))
assert {e:sum(v['errno']==str(e)for v in cases)for e in [0,22]}=={0:56,22:88}
assert all(v['roundtrip']==('1'if v['errno']=='0'else'0')for v in cases)
assert sum(v['class']=='0'and v['errno']=='0'for v in cases)==32
assert sum(v['class']=='1'and v['errno']=='0'for v in cases)==24
for i,v in enumerate(cases[:96]):
 flag=4096 if i%2 else 0;variant=(i//2)%6;assert int(v['template_flags'])==flag and int(v['variant'])==variant
 accepted=variant==0 or(variant in [1,5]and flag!=0);assert (v['errno']=='0')==accepted
for check,count in [('inner_map_metadata_cases',144),('accepted_outer_reference_roundtrips',56),('rejected_updates_leave_outer_empty',88),('array_data_survives_original_close_and_outer_delete',32),('perf_array_reference_metadata_roundtrips',24)]:add(check,count,'cases_per_execution',name)
add('special_BTF_field_records',0,'records_in_this_workload; byte_comparison_member_admitted_but_not_exercised',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add(phase,144,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('bpf_map_meta_equal',96),('array_map_meta_equal',192),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function,expected in [('bpf_map_meta_equal',48),('array_map_meta_equal',96)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'bpf_map_meta_equal',781),(7,'array_map_meta_equal',853)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
