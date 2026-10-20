#!/usr/bin/env python3
"""Check actual array-accounting calls, native output, rollback and descriptor cleanup."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-map-memory-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==3
for v in prepared:
 if v['function']=='array_map_mem_usage':assert v['status']=='emitted'
 else:assert v['function']in ['queue_stack_map_mem_usage','ringbuf_map_mem_usage']and v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,3),(5,0),(6,3),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert len(commands[2]['functions'])==1
v=commands[2]['functions'][0];assert v['function']=='array_map_mem_usage'and v['applied']and v['stage']=='current_image_verified'
add('new_names_published',1,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==96
assert [int(v['case'])for v in cases]==list(range(96))
bases={}
for i,v in enumerate(cases):
 kind=i//32;value_size=int(v['value']);entries=int(v['entries']);size=int(v['bytes']);stride=(value_size+7)&~7
 assert int(v['type'])==(6 if kind==1 else 2)and int(v['flags'])==(1024 if kind==2 else 0)
 assert value_size==[1,7,8,9][(i%32)//8]and entries==[1,2,3,17,63,64,511,1024][i%8]
 payload=entries*stride
 # The guest has four possible CPUs; pointers are eight bytes on this x86-64 L1.
 if kind==1:payload=payload*4+entries*8
 if kind==2:payload=(payload+4095)&~4095
 if i%32==0:bases[kind]=size-payload
 assert bases[kind]>0 and size==bases[kind]+payload
 assert v['duplicate_bytes']==v['bytes']and v['roundtrip']=='1'
for kind,base in bases.items():add(['ordinary','percpu','mmapable'][kind],base,'fixed_map_bytes; native_and_compiled_equal',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz')
 add(phase,96,'native_matching_map_shapes; two_fdinfo_reads_and_one_data_roundtrip_each',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('array_map_mem_usage',384),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='array_map_mem_usage'and int(v['pid'])==commands[i]['pid']);assert actual==192
 add('command_'+str(i),actual,'actual_accounting_calls; two_descriptors_per_map',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==3;add('closed_component_descriptors',3,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert len(attachments)==3 and all(v['rc']=='0'for v in attachments)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
name=root+'compiled/session-0/candidate5.verifier.gz';assert 'processed 74 insns (limit 1000000)'in read(name);add('array_map_mem_usage',74,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
