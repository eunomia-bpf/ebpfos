#!/usr/bin/env python3
"""Check new map exports, actual calls, descriptor permissions and rollback."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-map-shape-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);assert len(prepared)==3
for v in prepared:
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
 if v['function']=='queue_stack_map_alloc_check':assert v['reason']=='native-entry: no_entry_trace_site'
 else:assert v['status']=='emitted'
groups=r.parent/'rt-group-id-batches-20261020-01'
path=groups/'prepare/functions.json.gz';attempts=json.loads(gzip.decompress(path.read_bytes()));assert len(attempts)==2
for v in attempts:
 assert v['function']in ['__x64_sys_getgid','__x64_sys_getegid']and v['status']=='native'and v['reason']=='image-link: 7'
 log=groups/'prepare'/str(v['id'])/'image-link.log.gz'
 assert 'unmatched source storage type 54422 task_struct'in gzip.decompress(log.read_bytes()).decode()
 rows.append((v['function'],'unmatched source task_struct','host preparation refusal; no L1 admission or execution',str(log)))
root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert {v['function']for v in commands[2]['functions']}=={'array_map_alloc_check','bpf_get_file_flag'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
add('new_names_published',2,'functions',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==320
assert {int(v['case'])for v in cases}==set(range(320))
allocation=cases[:256];access=cases[256:]
assert {e:sum(v['errno']==str(e)for v in allocation)for e in [0,7,22]}=={0:48,7:32,22:176}
assert all(v['roundtrip']==('1'if v['errno']=='0'else'0')for v in cases)
for type in [2,6]:assert sum(int(v['type'])==type for v in allocation)==128
for i,v in enumerate(access):
 mode=i%4
 if mode==3:assert (v['errno'],v['fd_mode'],v['read_errno'],v['write_errno'])==('22','-1','-1','-1')
 else:
  assert (v['errno'],v['fd_mode'],v['read_errno'],v['write_errno'])==('0',str([2,0,1][mode]),'1'if mode==2 else'0','1'if mode==1 else'0')
for check,count in [('array_allocation_shapes',256),('accepted_array_roundtrips',48),('expected_EINVAL',176),('expected_E2BIG',32),('pinned_descriptor_cases',64),('successful_descriptor_roundtrips',48),('readonly_write_EPERM',16),('writeonly_read_EPERM',16)]:add(check,count,'cases_per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz')
 add(phase,320,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('array_map_alloc_check',450),('bpf_get_file_flag',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='array_map_alloc_check'and int(v['pid'])==commands[i]['pid']);assert actual==225
 add('command_'+str(i),actual,'actual_array_validator_calls; 256 requests minus 32 earlier flag refusals plus one pinned map',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert len(attachments)==4 and all(v['rc']=='0'for v in attachments)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs)
add('native_comparisons',5,'separate_native_matching_files',name)
for number,function,processed in [(5,'array_map_alloc_check',201),(7,'bpf_get_file_flag',31)]:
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
