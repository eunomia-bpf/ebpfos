#!/usr/bin/env python3
"""Check typed map publication, real callback calls, refusal isolation and rollback."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-map-type-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(path):return gzip.decompress(path.read_bytes()).decode(errors='replace')
def value(path):return json.loads(read(path))
def table(path):return list(csv.DictReader(read(path).splitlines()))
def add(check,result,unit,path):rows.append((check,result,unit,str(path)))
path=r/'prepare/functions.json.gz';prepared=value(path);assert len(prepared)==2 and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',path)
root=r/'guest-checked';path=root/'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(path).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',path)
assert {v['function']for v in commands[2]['functions']}=={'array_map_check_btf','map_check_no_btf'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
add('new_names_published',2,'functions',path)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
path=root/'native/maps.csv.gz';cases=table(path);assert len(cases)==256
assert [int(v['case'])for v in cases]==list(range(256))
assert {e:sum(v['errno']==str(e)for v in cases)for e in [0,22,524]}=={0:64,22:128,524:64}
assert all(v['roundtrip']==('1'if v['errno']=='0'else'0')for v in cases)
assert sum(v['key_id']=='0'and v['value_id']=='9'and v['entries']=='1'and v['errno']=='0'for v in cases)==16
for check,count in [('typed_map_shapes',256),('accepted_metadata_and_data_roundtrips',64),('keyless_single_entry_data_maps',16),('expected_EINVAL',128),('perf_array_ENOTSUPP',64)]:add(check,count,'cases_per_execution',path)
for phase in ['first','restored']:
 path=root/('compiled/maps-'+phase+'.csv.gz');assert read(path)==read(root/'native/maps.csv.gz');add(phase,256,'native_matching_cases',path)
path=root/'compiled/session-0/call-counts.csv.gz';counts=table(path)
for function,expected in [('array_map_check_btf',288),('map_check_no_btf',128),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',path)
path=root/'compiled/session-0/call-counts-pid.csv.gz';counts=table(path)
for i in [3,7]:
 for function,expected in [('array_map_check_btf',144),('map_check_no_btf',64)]:
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==expected;add('command_'+str(i)+'_'+function,actual,'actual_workload_entry_calls',path)
path=root/'compiled/session-0/link-journal.csv.gz';journal=table(path);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',path)
for candidate,function,instructions in [(5,'array_map_check_btf',128),(7,'map_check_no_btf',13)]:
 path=root/f'compiled/session-0/candidate{candidate}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(path);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',path)
path=root/'differential.json.gz';diffs=value(path);assert len(diffs)==5 and all(v['equal']for v in diffs);add('typed_map_native_comparisons',5,'separate_native_matching_files',path)
path=r/'initial-prog-array-assumption/native/launch.rc.gz';assert read(path).strip()=='3';add('initial_prog_array_assumption_exit',3,'one_failed_native_boot; program_arrays_have_no_reject_BTF_callback',path)
path=r/'initial-prog-array-assumption/native-serial.log.gz';assert 'map case 12 type 3 key 1 value 1 entries 4 errno 0 expected 524'in read(path)
names=r.parent/'rt-map-entry-batches-20261020-01';path=names/'prepare/functions.json.gz';attempts=value(path);assert len(attempts)==2
for v in attempts:
 if v['function']=='bpf_obj_name_cpy':assert v['status']=='emitted'
 else:assert v['function']=='bpf_array_get_next_key'and v['reason']=='native-entry: emitted_native_contract_argument_2'
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',path)
path=names/'guest-checked/compiled/session-0/commands.jsonl.gz';replies=[json.loads(v)for v in read(path).splitlines()]
assert replies[2]['errno']==-125 and replies[2]['functions'][0]['errno']==-22
for i,count in [(0,2),(2,2),(5,0),(6,2),(9,0)]:assert len(replies[i]['active'])==count
add('name_copy_failed_batch',2,'old_bindings_preserved; zero_new_names',path)
path=names/'guest-checked/compiled/session-0/candidate5.verifier.gz';text=read(path);assert 'math between mem pointer and register with unbounded min value is not allowed'in text and 'processed 455 insns (limit 1000000)'in text
add('bpf_obj_name_cpy',-22,'L1_admission_refusal; unbounded_pointer_offset',path)
path=names/'guest-checked/compiled/session-0/call-counts.csv.gz';assert sum(int(v['calls'])for v in table(path)if v['function']=='bpf_obj_name_cpy')==0;add('bpf_obj_name_cpy',0,'actual_published_entry_calls',path)
path=names/'guest-checked/differential.json.gz';diffs=value(path);assert len(diffs)==5 and all(v['equal']for v in diffs);add('refused_batch_native_comparisons',5,'separate_native_matching_files; name_copy_remains_native',path)
path=names/'guest-checked/native/maps.csv.gz';namecases=table(path);assert len(namecases)==546
assert {e:sum(v['errno']==str(e)for v in namecases)for e in [0,22]}=={0:286,22:260};add('object_name_shapes',546,'map_and_tracepoint_program_names; all_bytes_and_lengths_0_through_16',path)
path=names/'refusal-check-command.json.gz';assert value(path)['rc']==0;add('negative_batch_recheck',0,'validated_expected_refusal_against_retained_KVM_outputs; no_new_boots',path)
path=names/'initial-socket-filter/native/launch.rc.gz';assert read(path).strip()=='3';add('initial_socket_filter_exit',3,'one_failed_native_boot; unsupported_program_type; 273_map_cases_complete',path)
path=names/'initial-socket-filter/native-serial.log.gz';assert 'name case 273 kind 1 form 0 byte 0 len 0 errno 22 valid 1'in read(path)
parsers=r.parent/'rt-signed-parser-batches-20261020-01';path=parsers/'prepare/functions.json.gz';attempts=value(path);assert len(attempts)==2
for v in attempts:
 assert v['function']in ['kstrtoll','match_u64']and v['reason']=='native-entry: no_entry_trace_site';add(v['function'],v['reason'],'host_preparation_refusal; no_L1_admission_or_execution',path)
for arm in ['native','compiled']:
 path=root/arm/'version.gz';version=read(path).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',path)
add('kvm_boots',6,'two_complete_pairs_plus_two_earlier_failed_native_fixture_boots',root/'differential.json.gz')
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
