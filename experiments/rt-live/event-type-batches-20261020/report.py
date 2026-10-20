#!/usr/bin/env python3
"""Extract actual published calls and separate native workload comparisons."""
import argparse,csv,gzip,io,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,default=Path('results/rt-event-type-batches-20261020-01'))
p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode()
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(io.StringIO(read(name))))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==3
for v in prepared:
    add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
    if v['function']=='is_flex_arr':assert v['reason']=='emit: opaque_address_access'
    else:assert v['status']=='emitted'
name='callers-command.json.gz';calls=value(name);assert calls['rc']==0
for function,expected in [('btf_types_are_same',6),('perf_event_validate_size',1)]:
    assert len(calls['calls'][function])==expected
    add(function,expected,'native_direct_call_sites',name)
name='first-typed-build-command.json.gz';assert value(name)['rc']==1 and '__kernel_size_t'in value(name)['stderr']
add('initial_fixture_headers','UAPI 32-bit size versus image 64-bit size','host_compile_refusal_before_KVM',name)
name='second-typed-build-command.json.gz';assert value(name)['rc']==1 and '__s32'in value(name)['stderr']
add('standalone_header_prerequisite','missing __s32','host_compile_refusal_before_KVM',name)
for arm in ['guest','guest-checked']:
    name=arm+'/compiled/session-0/commands.jsonl.gz';commands=[json.loads(x)for x in read(name).splitlines()]
    assert len(commands)==12 and all(x['errno']==0 for x in commands)
    assert [len(commands[i]['active'])for i in [0,2,6,7,11]]==[2,4,0,4,0]
    assert {x['function']for x in commands[2]['functions']}=={'btf_types_are_same','perf_event_validate_size'}
    assert all(x['applied'] and x['stage']=='current_image_verified'for x in commands[2]['functions'])
    if arm=='guest-checked':
        add('new_names_published',2,'functions',name)
        for i in [0,2,6,7,11]:add('command_'+str(i)+'_'+commands[i]['op'],len(commands[i]['active']),'active_bindings',name)
    for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained'] and commands[i]['differential']['equal']
    name=arm+'/differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(x['equal']for x in diffs)
    add(arm,7,'separate_native_matching_files',name)
    name=arm+'/compiled/session-0/call-counts.csv.gz';counts=table(name)
    for function,expected in [('btf_types_are_same',6),('perf_event_validate_size',1556),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
        actual=sum(int(x['calls'])for x in counts if x['function']==function);assert actual==expected
        add(arm+'_'+function,actual,'actual_published_entry_calls',name)
    name=arm+'/compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
    for i,function,expected in [(3,'perf_event_validate_size',778),(8,'perf_event_validate_size',778),(4,'btf_types_are_same',3),(9,'btf_types_are_same',3)]:
        actual=sum(int(x['calls'])for x in counts if x['function']==function and int(x['pid'])==commands[i]['pid']);assert actual==expected
        if arm=='guest-checked':add('command_'+str(i)+'_'+function,actual,'actual_workload_process_calls',name)
root='guest-checked/'
for arm in ['native','compiled']:
    name=root+arm+'/version.gz';text=read(name).strip();assert 'Linux version 7.1.8 'in text and 'clang version 18.1.3'in text
    add(arm+'_image',text,'guest_kernel_version',name)
    name=root+arm+'/wrong-types.log.gz';text=read(name)
    assert 'R1 is of type task_struct but vm_area_struct is expected'in text and 'Caller passes invalid args'in text
    add(arm+'_wrong_pointer','task_struct versus vm_area_struct','verifier_argument_refusal',name)
    name=root+arm+'/right-types.log.gz';assert "('inspect') is safe"in read(name)
    add(arm+'_correct_pointer','accepted','typed_global_function_load',name)
name=root+'native/events.csv.gz';events=table(name);assert len(events)==33
assert {x['format']for x in events[:-1]}=={str(i|8)for i in range(32)}
assert all(x['readback']=='1'for x in events)
assert events[-1]==dict(case='32',members='682',format='28',first_rejected='1',leader_rejected='1',readback='1')
add('group_boundary',682,'retained_events_at_16376_byte_read_size',name)
name=root+'native/typed.csv.gz';typed=table(name);assert len(typed)==512 and all(x['typed_pid_matches']==x['wrong_type_refused']=='1'for x in typed)
for phase in ['first','restored']:
    name=root+'compiled/events-'+phase+'.csv.gz';assert read(name)==read(root+'native/events.csv.gz')
    add(phase,33,'native_matching_event_group_cases',name)
    add(phase,2,'expected_E2BIG_creation_refusals',name)
    add(phase,34,'expected_ENOSPC_short_reads',name)
    add(phase,776,'successful_event_creations',name)
    add(phase,1,'event_slot_reuse_after_removal',name)
    name=root+'compiled/typed-'+phase+'.csv.gz';assert read(name)==read(root+'native/typed.csv.gz')
    add(phase,512,'typed_PID_checks_through_loaded_global',name)
    add(phase,1,'wrong_type_load_refused',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';assert len(table(name))==4 and all(x['rc']=='0'for x in table(name))
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(x['transport_rc']==x['result']=='0'for x in journal)
assert len([x for x in journal if x['step'].startswith('close-')])==4
add('closed_component_descriptors',4,'descriptors',name)
for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
    text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000'in text
    if 'Func#3'in text:add(path.stem,1000000,'unchanged_L1_verifier_instruction_limit',str(path.relative_to(r)))
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as f:
    writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
