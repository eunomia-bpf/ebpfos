#!/usr/bin/env python3
"""Check mapping-state publication with a reused resident entry."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-mapping-preparation-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
for prefix,count in [('',4),('combined/',7),('events/',4),('final/',11)]:
 name=prefix+'functions.json.gz';prepared=value(name);assert len(prepared)==count
 for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
name='final/functions.json.gz';prepared=value(name);fresh=[v for v in prepared if v['status']=='emitted'];assert [v['function']for v in fresh]==['unlink_file_vma_batch_init']
refusals={v['function']:v['reason']for v in prepared if v['status']!='emitted'}
assert refusals.pop('prep_new_page')=='image-link: 7'
assert {k for k,v in refusals.items()if v=='emit: missing_compiled_dependency'}=={'mmap_action_prepare','simple_ioremap_prepare'}
assert sum(v=='native-entry: no_entry_trace_site'for v in refusals.values())==7
name='final/wave-0/12445/image-link.log.gz';assert 'image-link: unmatched source storage type 54422 task_struct'in read(name);add('prep_new_page',7,'host_source_task_storage_refusal;no_load_or_KVM_credit',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};resident={'acpi_dev_ioresource_flags'};allnames=old|resident|{'unlink_file_vma_batch_init'}
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,old|resident),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']
assert len(commands[3]['functions'])==2
for v in commands[3]['functions']:
 if v['function']=='acpi_dev_ioresource_flags':assert v['stage']=='resident'and v['reason']=='already_linked'and not v['applied']
 else:assert v['function']=='unlink_file_vma_batch_init'and v['applied']and v['stage']=='current_image_verified'
add('resident_member_reused',1,'already_linked_not_republished',name)
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
for workload,count in [('maps',192),('hotplug',16)]:
 name=root+'native/'+workload+'.csv.gz';cases=table(name);assert len(cases)==count
 if workload=='maps':assert sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 else:assert all(v['worker_cpu']=='3'and v['unlinked_files']=='128'and v['offline']==v['online']=='1'and v['child_status']=='0'for v in cases)
 add(workload,count,'native_cases_per_execution',name)
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,count,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for index,function,expected in [(5,'acpi_dev_ioresource_flags',232),(7,'unlink_file_vma_batch_init',6)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected
 add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
