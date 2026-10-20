#!/usr/bin/env python3
"""Check operations-table validation and bounded bit iteration."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-map-validation-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'bpf_mem_alloc_check_size','bpf_struct_ops_map_alloc_check'}
assert {v['function']for v in prepared}==fresh and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==124
operations=[v for v in cases if v['kind']=='operations'];iterators=[v for v in cases if v['kind']=='iterator'];assert len(operations)==64 and len(iterators)==60
for i,v in enumerate(operations):
 variant=i%8;error=22 if variant<5 else 524 if variant==5 else 9
 assert v['case']==str(i)and int(v['variant'])==variant and int(v['errno'])==error
 assert all(v[k]=='0'for k in ['words','count','bit0','bit1','bit2','bit3'])
for i,v in enumerate(iterators):
 variant=i%6;words=[0,1,2,64,511,512][variant];error=22 if not words else 7 if words==512 else 0;count=0 if error else 2 if words==1 else 4
 assert v['case']==str(i)and int(v['variant'])==variant and int(v['words'])==words and int(v['errno'])==error and int(v['count'])==count
 assert [int(v['bit'+str(j)])for j in range(4)]==([0,0,0,0]if not count else[0,63,0,0]if count==2 else[0,63,64,words*64-1])
for check,count,unit in [('operations_table_creation_controls',64,'cases;40_EINVAL;8_ENOTSUPP_524;16_EBADF_with_explicit_invalid_BTF_fd'),('bit_iterator_controls',60,'cases;40_accept;10_EINVAL;10_E2BIG'),('multiword_iterator_allocations',30,'per_execution;2_64_511_words'),('bit_positions_checked',140,'per_execution;ordered_native_results')]:add(check,count,unit,name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('maps_'+phase,124,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual>=771
 elif function=='bpf_struct_ops_map_alloc_check':assert actual==128
 add(function,actual,'actual_published_entry_calls;zero_is_no_execution_credit',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid'])
  if function=='bpf_struct_ops_map_alloc_check':assert actual==64
  add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
import re
for number,function in [(5,'bpf_mem_alloc_check_size'),(7,'bpf_struct_ops_map_alloc_check')]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
boots=2
for prefix,reason in [('initial','struct ops case 5 errno 524'),('descriptor','struct ops case 6 errno 22 expected 9'),('tracepoint',"failed to determine tracepoint")]:
 name=prefix+'-run-command.json.gz'
 if (r/name).exists():
  assert value(name)['rc']==1;serial=prefix+'-guest-checked/native-serial.log.gz';assert reason in read(serial);boots+=1;add(prefix+'_client_failure',1,'preserved_native_boot;fixed_fixture',serial)
for prefix in ['initial','closure']:
 name=prefix+'-prepare/functions.json.gz'
 if (r/name).exists():
  for v in value(name):
   if v['status']!='emitted':add(v['function'],v['reason'],'refused_preparation;not_in_published_batch',name)
add('kvm_boots',boots,'two_successful_final_boots_plus_preserved_failed_native_clients',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
