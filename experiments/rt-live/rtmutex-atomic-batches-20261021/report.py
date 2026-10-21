#!/usr/bin/env python3
"""Check RT-mutex initializer publication and PI-futex differentials."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-rtmutex-atomic-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
for prefix,count in [('',3),('final/',4)]:
 name=prefix+'functions.json.gz'
 if not(r/name).exists()and not prefix:continue
 prepared=value(name);assert len(prepared)==count
 for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
name='final/functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert fresh=={'rt_mutex_base_init','__rt_mutex_init'}
assert {v['function']:v['reason']for v in prepared if v['status']!='emitted'}=={'rt_mutex_init_proxy_locked':'emit: source_prototype_layout','rt_mutex_proxy_unlock':'image-link: 7'}
refused=next(v for v in prepared if v['function']=='rt_mutex_init_proxy_locked');assert refused['diagnostic']['register_refusals'][0]['status']=='source_prototype_layout';add('rt_mutex_init_proxy_locked','source_prototype_layout','source_and_emitted_entry_prototypes_do_not_match;no_BPF_admission_credit',name)
name='final/wave-0/5091/image-link.log.gz';assert 'image-link: unmatched source storage type 262'in read(name);add('rt_mutex_proxy_unlock',7,'unnamed_source_storage_mismatch;no_BPF_admission_credit',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/futex.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),initial_owner_matches='1',waiter_seen='1',value=str(100000+i),final_word='0',child_error='0')
add('contended_PI_futex_cases',64,'per_execution;kernel_waiter_bit_observed_before_owner_release;handoff_value_checked;worker_joined;lock_released',name)
for workload in ['maps','futex']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0);add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for index,function,expected in [(5,'rt_mutex_base_init',9),(7,'__rt_mutex_init',13)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected;add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
