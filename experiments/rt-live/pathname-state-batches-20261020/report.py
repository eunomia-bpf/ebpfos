#!/usr/bin/env python3
"""Extract admission, publication, rollback and bounded CPU-removal controls."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pathname-state-batches-20261020-02'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'rcu_segcblist_disable','ZSTD_resetDStream','ZSTD_DCtx_setMaxWindowSize','ZSTD_DCtx_setFormat','ZSTD_DCtx_setParameter'}
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==6
for v in prepared:
 if v['function']in fresh:assert v['status']=='emitted'
 else:assert v['function']=='complete_getname'and v['status']=='native'and v['reason']=='native-entry: replacement_result_not_scalar_or_void'
 add(v['function'],v['status'],v.get('reason','prepared_for_current_image'),name)
preliminary=r.parent/'rt-pathname-state-batches-20261020-01/prepare/functions.json.gz';initial=json.loads(gzip.decompress(preliminary.read_bytes()));assert len(initial)==2
rows.append(('preliminary_scoped_preparation',2,'candidates; same_pointer_result_boundary',str(preliminary)))
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,allnames),(5,set()),(6,allnames),(9,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[6]['bindings']==commands[2]['bindings']
for c,wanted in [(commands[0],old),(commands[2],fresh)]:
 assert {v['function']for v in c['functions']}==wanted
 assert all(v['applied']and v['stage']=='current_image_verified'and v['errno']==0 for v in c['functions'])
add('newly_verified_batch',5,'functions_published_through_framework_entry',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/workers.csv.gz';cases=table(name);assert len(cases)==16
for i,v in enumerate(cases):assert v==dict(case=str(i),worker_cpu='3',unlinked_files='128',offline='1',online='1',child_status='0')
add('cpu3_removal_and_return',16,'cycles_per_execution; worker_affinity_and_data_checked',name)
add('unlinked_open_file_lifetimes',2048,'checked_files_per_execution',name)
for phase in ['first','restored']:
 name=root+'compiled/workers-'+phase+'.csv.gz';assert read(name)==read(root+'native/workers.csv.gz');add('hotplug_'+phase,16,'native_matching_cycles',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function,actual,'actual_published_entry_calls; zero_does_not_establish_body_execution_or_inlining',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==7;add('closed_component_descriptors',7,'descriptors',name)
for number,function,instructions in [(5,'rcu_segcblist_disable',10),(7,'ZSTD_resetDStream',13),(9,'ZSTD_DCtx_setMaxWindowSize',19),(11,'ZSTD_DCtx_setFormat',16),(13,'ZSTD_DCtx_setParameter',89)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
