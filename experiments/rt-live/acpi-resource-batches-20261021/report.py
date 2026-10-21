#!/usr/bin/env python3
"""Check compiled ACPI imports, staged publication and atomic refusal."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-acpi-resource-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='wave-0/functions.json.gz';initial=value(name);assert sum(v['status']=='emitted'for v in initial)==2
assert sum(v.get('reason')=='emit: missing_compiled_dependency'for v in initial)==4
add('independent_preparation',2,'emitted_leaves;four_callers_require_compiled_dependencies',name)
name='functions.json.gz';prepared=value(name);assert len(prepared)==6 and sum(v['status']=='emitted'for v in prepared)==5
assert [(v['function'],v['reason'])for v in prepared if v['status']!='emitted']==[('acpi_get_resource_memory','native-entry: emitted_native_contract_argument_1')]
for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
for i in [16200,16205]:
 name=f'wave-1/{i}/component/providers-0.json.gz';providers=value(name);assert set(providers)=={'acpi_dev_ioresource_flags'}
 assert providers['acpi_dev_ioresource_flags']['ir'].endswith('/wave-0/16201/component/component-final.bc')
 add('compiled_import_'+str(i),1,'checked_compiled_flag_callee_with_field_metadata',name)
name='wave-2/16204/component/providers-0.json.gz';assert set(value(name))=={'acpi_decode_space'};add('compiled_import_16204',1,'prepared_decoder_callee;root_later_refused_at_load',name)
root='admitted-final/';old={'__x64_sys_getuid','__x64_sys_geteuid'};leaves={'acpi_dev_resource_memory','acpi_dev_ioresource_flags'};fresh=leaves|{'acpi_dev_resource_io','acpi_decode_space'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,old|leaves),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']
resident=next(v for v in commands[3]['functions']if v['function']=='acpi_dev_ioresource_flags');assert resident['stage']=='resident'and resident['reason']=='already_linked'and not resident['applied']
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[3]['functions']if v is not resident)
add('resident_callee_reused',1,'already_linked_not_republished',name)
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
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,function,expected in [(5,'acpi_dev_resource_memory',210),(7,'acpi_dev_ioresource_flags',232),(9,'acpi_dev_resource_io',333),(11,'acpi_decode_space',656)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected
 add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'final_pair_separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
root='nested-authority-refusal/guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert commands[3]['errno']==-125 and commands[3]['active']==commands[2]['active']and commands[3]['bindings']==commands[2]['bindings']
refused=next(v for v in commands[3]['functions']if v['function']=='acpi_dev_resource_ext_address_space');assert refused['errno']==-13 and refused['stage']=='program_load'and not refused['applied']
add('mixed_caller_batch_refusal',-125,'earlier_bindings_unchanged;no_partial_publication',name)
name=root+'compiled/session-0/candidate11.verifier.gz';assert 'pointer store: field authority missing for func#1 type=53637 off=24 size=8'in read(name)
add('acpi_dev_resource_ext_address_space',-13,'program_load_refusal;nested_resource_win_write_authority_missing;not_published',name)
add('kvm_boots',4,'two_native_two_compiled;includes_refused_attempt',name)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
