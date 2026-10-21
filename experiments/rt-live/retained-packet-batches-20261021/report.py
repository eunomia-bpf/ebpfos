#!/usr/bin/env python3
"""Check complete-unit linking and retained address initializer publication."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-retained-packet-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);selected=[v for v in prepared if v['status']=='emitted'];fresh={'bpf_dynptr_init','bpf_image_ksym_init','insn_init'}
assert {v['function']for v in selected}==fresh
assert next(v['reason']for v in prepared if v['function']=='__kfifo_init')=='native-entry: no_entry_trace_site'
assert next(v['reason']for v in prepared if v['function']=='freader_init_from_file')=='image-link: 7'
scheduler=value('../rt-scheduler-state-batches-20261021-01/prepare/functions.json.gz');scheduler=[v for v in scheduler if v['status']=='emitted'];selected+=scheduler
fresh|={v['function']for v in scheduler}
assert len(fresh)==7
for v in prepared:add(v['function'],v['status']if v['status']=='emitted'else v['reason'],'preparation_status;refused_functions_not_published',name)
root='guest-checked/';name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==0 for v in commands)
old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
for i,wanted in [(0,old),(2,old|{'bpf_dynptr_init','bpf_image_ksym_init','insn_init'}),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']
assert {v['function']for v in commands[2]['functions']}=={'bpf_dynptr_init','bpf_image_ksym_init','insn_init'} and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==128
for i,v in enumerate(cases[:64]):
 type=[1,22,23,27][i%4];entries=4096<<(i%3)if type==27 else 1+i%16
 assert v['kind']=='map'and v['case']==str(i)and int(v['type'])==type and int(v['entries'])==entries and v['errno']=='0'
 assert int(v['bytes'])>0 and v['bytes']==v['duplicate_bytes']
for i,v in enumerate(cases[64:]):assert v==dict(kind='pipe',case=str(i),type='0',entries='32',bytes=str(32000*i+496),duplicate_bytes=str(32000*i+496),errno='0')
for check,count,unit in [('map_accounting_cases',64,'per_execution;hash_queue_stack_ring;original_descriptor_closed'),('pipe_child_exchanges',64,'per_execution;empty_poll_readiness_reply_and_drained_child'),('pipe_words_checked',2048,'per_execution;ordered_256_byte_messages')]:add(check,count,unit,name)
name=root+'native/queries.csv.gz';cases=table(name);assert len(cases)==50
for i,v in enumerate(cases):
 variant=i%5;size=(1<<64)-22 if variant==4 else [0,1,16,32][variant]
 assert v==dict(case=str(i),variant=str(variant),errno='22'if variant==4 else'0',is_rdonly='0',size=str(size))
add('dynamic_pointer_cases',50,'per_execution;40_valid_local_buffers;10_EINVAL_null_descriptors;zero_one_16_32_byte_extents',name)
for phase in ['first','restored']:
 for workload,count in [('maps',128),('queries',50)]:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,count,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0);add(function,actual,'actual_published_entry_calls;zero_is_admission_credit_only',name)
resident=next(v for v in commands[3]['functions']if v['function']=='bpf_image_ksym_init');assert resident['stage']=='resident'and resident['reason']=='already_linked'and not resident['applied']and resident['errno']==0
add('second_batch_keeps_resident_initializer',1,'already_linked;four_scheduler_additions_applied',root+'compiled/session-0/commands.jsonl.gz')
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[3]['functions']if v['function']!='bpf_image_ksym_init')
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==9;add('closed_component_descriptors',9,'descriptors',name)
for index,v in enumerate(selected):
 name=root+f'compiled/session-0/candidate{5+2*index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(v['function'],int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('final_native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
for prefix in [v for v in ['unsized-entry-refusal','packet-only-refusal']if(r/v).exists()]:
 name=prefix+'/compiled/session-0/commands.jsonl.gz';failed=[json.loads(v)for v in read(name).splitlines()];assert failed[2]['errno']==-125 and failed[2]['active']==failed[0]['active']and failed[2]['bindings']==failed[0]['bindings']
 assert not any(v['applied']for v in failed[2]['functions'])and all(v['errno']==-22 if prefix=='unsized-entry-refusal'else v['errno']in [-13,-22]for v in failed[2]['functions'])
 add(prefix,3,'unpublished_additions;existing_UID_bindings_preserved',name)
 for candidate in [5,6,7]:
  name=prefix+f'/compiled/session-0/candidate{candidate}.verifier.gz';log=read(name)
  if prefix=='unsized-entry-refusal':assert 'reference type' in log and 'size cannot be determined'in log
  else:assert any(error in log for error in ['stored value is not a BTF pointer','access beyond the end of member','size cannot be determined'])
  add(prefix+'_candidate'+str(candidate),-22 if 'size cannot be determined'in log else -13,'actual_L1_refusal_before_complete_unit_linker;unchanged_semantics',name)
assert value('validation-command.json.gz')['rc']==0
validation=value('validation.json.gz');assert validation['actual_guest_errors']==0 and validation['original_requests_preserved']
add('obsolete_host_refusal_expectation_corrected',int(validation['corrected_errno_expectation']),'saved_guest_operations_all_succeeded;original_requests_preserved;no_guest_rerun','validation.json.gz')
add('kvm_boots',2+2*sum((r/v).exists()for v in ['unsized-entry-refusal','packet-only-refusal']),'one_successful_pair_plus_retained_refused_pairs',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
