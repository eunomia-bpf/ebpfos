#!/usr/bin/env python3
"""Extract publication, actual callers, BTF decisions and rollback evidence."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--raw',type=Path,default=Path('results/rt-type-name-batches-20261020-01'))
p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2
for v in prepared:
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
 if v['function']=='btf_name_valid_identifier':assert v['status']=='emitted'
 else:assert v['function']=='btf_integer_return'and v['reason']=='emit: existing_packed_callers'
name='callers-command.json.gz';calls=value(name);assert calls['rc']==0
for function,count in [('btf_name_valid_identifier',6),('btf_integer_return',3)]:
 actual=sum('callq'in line and '<'+function+'>'in line for line in calls['stdout'].splitlines());assert actual==count
 add(function,count,'selected_native_direct_call_sites',name)
name='initial-run-command.json.gz';assert value(name)['rc']==1
name='guest/native/launch.rc.gz';assert read(name).strip()=='1'
add('initial_ASCII_oracle',1,'native_launch_rc',name)
name='guest/native-serial.log.gz';assert 'case=192 form=0 length=2 valid=0 fd=3 errno=0'in read(name)
add('initial_ASCII_oracle',192,'first_native_accepted_Latin1_byte',name)
name='guest-latin1/compiled/session-0/commands.jsonl.gz';failed=[json.loads(x)for x in read(name).splitlines()]
assert failed[2]['errno']==-125 and len(failed[2]['active'])==2
assert failed[2]['functions'][0]['errno']==-7 and failed[2]['functions'][0]['stage']=='program_load'
add('initial_query_admission',-7,'kernel_program_load_errno_preserving_two_UID_bindings',name)
name='guest-latin1/compiled/session-0/candidate5.verifier.gz'
assert 'sequence of 8193 jumps is too complex'in read(name)
assert 'processed 50616 insns (limit 1000000)'in read(name)
add('initial_query_admission',8193,'unchanged_jump_sequence_limit_hit',name)
name='bounded/source-bounds-9653-command.json.gz';proof=value(name)
assert proof['rc']==0 and 'source_loop_bound btf_name_valid_identifier backedges=510'in proof['stderr']
add('source_proved_bound',510,'maximum_backedges_carried_to_an_integer_counter',name)
name='initial-test_exact_loop_counts-command.json.gz'
assert value(name)['rc']==1 and 'not found'in value(name)['stderr']
add('initial_host_regression_shape','C optimizer already normalized the pointer loop','replaced_with_retained_IR_shape',name)
name='initial-loop-test.json.gz';assert value(name)['exit_code']==1
add('initial_host_test_build',1,'compiler_dependency_setup_failure_rc',name)
for test in ('test_exact_loop_counts','test_constant_loop_counts'):
 name=test+'-command.json.gz';assert value(name)['rc']==0
 add(test,0,'compiler_diagnostic_rc',name)
root='guest-bounded/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(x)for x in read(name).splitlines()]
assert len(commands)==10 and all(x['errno']==0 for x in commands)
for i,expected in [(0,2),(2,3),(5,0),(6,3),(9,0)]:
 assert len(commands[i]['active'])==expected
 add('command_'+str(i)+'_'+commands[i]['op'],expected,'active_bindings',name)
assert len(commands[2]['functions'])==1
assert commands[2]['functions'][0]['function']=='btf_name_valid_identifier'
assert commands[2]['functions'][0]['applied']and commands[2]['functions'][0]['stage']=='current_image_verified'
add('new_names_published',1,'functions',name)
for i in (1,3,4,7,8):assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(x['equal']for x in diffs)
add('native_comparisons',5,'separate_native_matching_files',name)
name=root+'native/names.csv.gz';cases=table(name)
assert len(cases)==2096 and {(int(x['case']),int(x['form']))for x in cases}=={(i,f)for i in range(524)for f in range(4)}
assert sum(int(x['accepted'])for x in cases)==996
assert all((x['errno'],x['roundtrip'])==(('0','1')if x['accepted']=='1'else('22','0'))for x in cases)
for form in range(4):
 selected=[x for x in cases if x['form']==str(form)]
 assert sum(int(x['accepted'])for x in selected)==249
 assert next(x for x in selected if x['case']=='518')['accepted']=='1'
 assert next(x for x in selected if x['case']=='519')['errno']=='22'
 add('form_'+str(form),524,'byte_and_length_cases_per_execution',name)
add('length_boundary',512,'accepted_bytes_before_513_byte_refusal',name)
for phase in ('first','restored'):
 name=root+'compiled/names-'+phase+'.csv.gz';assert read(name)==read(root+'native/names.csv.gz')
 add(phase,2096,'native_matching_BTF_loads',name)
 add(phase,996,'accepted_BTF_byte_roundtrips',name)
 add(phase,1100,'expected_EINVAL_Invalid_name_refusals',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in (3,7):
 actual=sum(int(x['calls'])for x in counts if x['function']=='btf_name_valid_identifier'and int(x['pid'])==commands[i]['pid'])
 assert actual==3144
 add('command_'+str(i),actual,'actual_workload_process_name_query_calls',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function in ('btf_name_valid_identifier','__x64_sys_getuid','__x64_sys_geteuid'):
 actual=sum(int(x['calls'])for x in counts if x['function']==function)
 if function!='btf_name_valid_identifier':assert actual==771
 else:assert actual>=6288
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';assert len(table(name))==3 and all(x['rc']=='0'for x in table(name))
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(x['transport_rc']==x['result']=='0'for x in journal)
closed=sum(x['step'].startswith('close-')for x in journal);assert closed==3
add('closed_component_descriptors',closed,'descriptors',name)
for arm in ('native','compiled'):
 name=root+arm+'/version.gz';add(arm+'_image',read(name).strip(),'guest_kernel_version',name)
for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
 text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000'in text
 add(path.stem,1000000,'unchanged_L1_verifier_instruction_limit',str(path.relative_to(r)))
 if 'btf_name_valid_identifier'in text:
  assert 'processed 98659 insns (limit 1000000)'in text
  add('repaired_query',98659,'verifier_processed_instructions',str(path.relative_to(r)))
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
