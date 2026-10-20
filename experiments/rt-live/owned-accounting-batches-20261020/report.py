#!/usr/bin/env python3
"""Extract live map accounting, publication and rollback evidence."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-owned-accounting-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);fresh={'bloom_map_mem_usage','stack_map_mem_usage'};assert len(prepared)==4
for v in prepared:
 if v['function']in fresh:assert v['status']=='emitted'
 else:assert v['function']in ['trie_mem_usage','trie_check_btf']and v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 add(v['function'],v['status'],v.get('reason','prepared_for_current_image'),name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==96
for i,v in enumerate(cases):
 assert v['case']==str(i)and v['type']==('30'if i<64 else'7')and v['key']==('0'if i<64 else'4')
 assert int(v['bytes'])>0 and v['bytes']==v['duplicate_bytes']==v['after_bytes']and v['empty_errno']=='2'and v['membership']==('1'if i<64 else'0')
for kind,label in [('30','bloom'),('7','stack')]:
 subset=[v for v in cases if v['type']==kind];sizes=[int(v['bytes'])for v in subset]
 add(label+'_cases',len(subset),'native_cases_per_execution',name)
 add(label+'_minimum_reported_bytes',min(sizes),'bytes',name);add(label+'_maximum_reported_bytes',max(sizes),'bytes',name)
 add(label+'_distinct_reported_sizes',len(set(sizes)),'sizes',name)
for phase in ['first','restored']:
 name=root+'compiled/maps-'+phase+'.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');add('maps_'+phase,96,'native_matching_cases; three_reports_and_original_descriptor_retired',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function,expected in [('bloom_map_mem_usage',384),('stack_map_mem_usage',192),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [3,7]:
 for function,expected in [('bloom_map_mem_usage',192),('stack_map_mem_usage',96)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'bloom_map_mem_usage',21),(7,'stack_map_mem_usage',40)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
