#!/usr/bin/env python3
"""Check original-C device callback admission and Linux callers."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-full-device-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
prepared_name='current-functions.json.gz'if(r/'current-functions.json.gz').exists()else'functions.json.gz';prepared=value(prepared_name);fresh={'write_full','mmap_zero_private_success'};attempted=fresh;old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
refusals={}
assert len(prepared)==2 and {v['function']for v in prepared if v['status']=='emitted'}==attempted
for v in prepared:
 if v['function']in refusals:assert v['reason']==refusals[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),prepared_name)
root='guest-checked/';check_plan(value(root+'plan.json.gz'),r/'guest-checked')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==attempted|set(refusals)and commands[2]['partial']is False
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function,reason in refusals.items():
 v=outcomes[function];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
add('new_verified_exports',2,'independent_component;resident_credential_bindings_preserved',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','write_errno','pwrite_errno','writev_errno','closed_errno','private_byte']]==['21','0','28','28','28','9','11']and int(v['shared_byte'])==71+index
add('full_and_zero_device_cases',64,'per_execution;21_checks;write_pwrite_writev_ENOSPC;zero_reads;zero_file_position;closed_write_EBADF;private_and_shared_zero_mappings;fork_COW_and_shared_visibility;mapping_survives_fd_close',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 if function=='write_full':assert actual==384
 if function=='mmap_zero_private_success':assert actual==128
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid']
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==str(pid)and v['tgid']==str(pid))
  add('command_'+str(index)+'_'+function+'_calls',actual,'actual_parent_entry_calls;includes_workload_output',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
for function in sorted(attempted):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'))
  exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  text=gzip.decompress(path.read_bytes()).decode()
  if any(v['function']==function for v in exported)or "('"+function+"')"in text or 'Validating '+function+'()'in text:matches.append((path,text,exported))
 assert len(matches)==1;path,text,exported=matches[0];matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched
 assert int(matched[1])>0
 attempts=path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz'));loads=list(csv.DictReader(gzip.decompress(attempts.read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('named_kvm_boots',2,'one_native_and_one_compiled_boot',root+'differential.json.gz')
source_rows=value('pipeline/independent-verified.json.gz');assert len(source_rows)==2 and {v['function']for v in source_rows}==fresh
selection=value('pipeline/source-selection.json.gz');assert len(selection)==2 and len({v['source_c']for v in selection})==1 and all(v['source_c'].endswith('/drivers/char/mem.c')for v in selection)
for v in source_rows:
 verdict=v['verdict'];assert verdict['admitted']is True and verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted'
 matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
 add(v['function']+'_independent_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','pipeline/independent-verified.json.gz')
serials=list((r/'pipeline/verify/kvm').glob('*.serial.gz'));assert len(serials)==1
serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
add('independent_source_kvm_boots',len(serials),'explicit_two_function_cut;one_C_TU','pipeline/verify/kvm/named-source-list.serial.gz')
add('all_recorded_kvm_boots',2+len(serials),'boots;source_admission_plus_separate_native_and_compiled_named_arms','pipeline/verify/kvm/named-source-list.serial.gz')
if(r/'reprepare-command.json.gz').exists():
 assert value('reprepare-command.json.gz')['rc']==0
 original=value('functions.json.gz');assert len(original)==2 and all(v['reason']=='image-instruction-bindings: 1'for v in original)
 for ident in [1,2]:
  name=f'pipeline/entry/{ident}/image-instruction-bindings.log.gz';assert "unknown pass name 'ebpfos-complete-koperation-bindings'"in read(name)
  add('initial_entry_'+str(ident)+'_stop',1,'old_plugin_missing_required_pass;source_admission_succeeded;no_named_publication_credit',name)
 test=value('host-source-handoff-command.json.gz');assert test['rc']==0 and 'Ran 3 tests'in test['stderr']
 add('source_handoff_host_regressions',3,'passed;runtime_toolkit_instruction_pass_forwarded','host-source-handoff-command.json.gz')
if(r/'archive-collisions.json.gz').exists():
 collisions=value('archive-collisions.json.gz');assert len(collisions)==2
 for collision in collisions:
  receipt=json.loads(gzip.decompress(Path(collision['command_receipt']).read_bytes()));result=json.loads(gzip.decompress(Path(collision['compressed_result']).read_bytes()))
  assert receipt['rc']==0 and result['accepted']is True
 add('command_result_collisions_preserved',len(collisions),'separate_compressed_records;no_receipt_overwrite','archive-collisions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
