#!/usr/bin/env python3
"""Check real sysfs calls, source-bound composition, publication and rollback."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-name-match-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==3
for v in prepared:
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
 if v['function']=='bpf_core_names_match':assert v['reason']=='emit: opaque_address_access'
 else:assert v['status']=='emitted'
for number,function,bits,digits in [(14815,'kernfs_name_hash',32,2),(3650,'parameq',64,3)]:
 name=f'compose-{number}-command.json.gz';composition=value(name);assert composition['rc']==0
 assert f'finite_memory_loop_iterator {function} state_bits={bits} digits={digits}'in composition['stderr']
 add(function,bits,'source_state_bits_lowered_by_compiled_unit_linker',name)
name='initial-run-command.json.gz';assert value(name)['rc']==1
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='7'
name='guest-checked/native-serial.log.gz';assert 'case 388 length 256 result -1 errno 2 expected 36'in read(name)
add('initial_sysfs_oracle',2,'native_ENOENT_for_missing_256_byte_component; expected_ENAMETOOLONG_corrected',name)
root='guest-long-names/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert {v['function']for v in commands[2]['functions']}=={'kernfs_name_hash','parameq'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
add('new_names_published',2,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/sysfs.csv.gz';cases=table(name);assert len(cases)==580
assert {int(v['case'])for v in cases}==set(range(580))
assert {e:sum(v['errno']==str(e)for v in cases)for e in [0,2,36]}=={0:4,2:512,36:64}
assert all(v['found']==v['regular']==('1'if v['errno']=='0'else'0')for v in cases)
for length in [8,16,32,64,128,255,256,4095,4096]:
 selected=cases[4:];selected=[v for v in selected if int(v['length'])==length];assert len(selected)==64
 assert all(v['errno']==('36'if length==4096 else'2')for v in selected)
 add('name_length_'+str(length),64,'missing_sysfs_names_per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/sysfs-'+phase+'.csv.gz';assert read(name)==read(root+'native/sysfs.csv.gz')
 add(phase,580,'native_matching_sysfs_outcomes',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('kernfs_name_hash',1029),('parameq',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i,count in [(3,517),(7,512)]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='kernfs_name_hash'and int(v['pid'])==commands[i]['pid']);assert actual==count
 add('command_'+str(i),actual,'actual_sysfs_process_hash_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert len(attachments)==4 and all(v['rc']=='0'for v in attachments)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs)
add('native_comparisons',5,'separate_native_matching_files',name)
for number,function,processed in [(5,'kernfs_name_hash',730),(7,'parameq',1323)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';text=read(name)
 assert f'processed {processed} insns (limit 1000000)'in text
 add(function,processed,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
 add(arm,version,'guest_kernel_identity',name)
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
