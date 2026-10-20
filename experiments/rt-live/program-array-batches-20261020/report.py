#!/usr/bin/env python3
"""Separate admitted/published functions from actual executed entries."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-program-array-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';before=value(name)
for v in before:
 add(v['function'],v['status']+': '+v.get('reason',''),'initial_preparation_status',name)
 if v['function']in ('bpf_prog_array_length','bpf_prog_array_is_empty'):assert v['reason']=='emit: 1'
 elif v['function']=='check_attach_modify_return':assert v['reason']=='emit: missing_source_or_native_entry'
 else:assert v['function']=='btf_member_is_reg_int'and v['status']=='emitted'
for i in (8371,8373):
 name=f'prepare/{i}/component/storage-{i}.log.gz';text=read(name);assert 'source layout mismatch'in text and 'dummy_bpf_prog'in text
 add(str(i),'unobserved nested source layout','initial_storage_refusal',name)
 name=f'fixed/prepare/{i}/component/storage-{i}.log.gz';text=read(name);assert 'typed kernel symbol'in text and 'dummy_bpf_prog'in text
 add(str(i),'unique real allocation; base-pointer equality only','fixed_storage_binding',name)
name='fixed/prepare/functions.json.gz';after=value(name);assert len(after)==2 and all(v['status']=='emitted'for v in after)
for v in after:add(v['function'],'emitted','fixed_preparation_status',name)
name='enum/prepare/functions.json.gz';refused=value(name);assert len(refused)==1 and refused[0]['reason']=='emit: used_pointer_became_scalar'
add('bpf_core_calc_enumval_relo',refused[0]['reason'],'additional_scoped_preparation_refusal',name)
name='old-pahole-storage-controls-command.json.gz';assert value(name)['rc']==1 and 'unrecognized option'in value(name)['stderr']
add('system_pahole','unsupported BTF feature option','host_control_fixture_failure',name)
name='empty-barrier-control-command.json.gz';assert value(name)['rc']==1 and "'opaque'"in value(name)['stderr']
add('empty_barrier','known empty assembly barrier is not opaque','host_control_fixture_failure',name)
for name in ('storage-controls-command.json.gz','equality-controls-command.json.gz'):
 v=value(name);assert v['rc']==0
 add(name.removesuffix('-command.json.gz'),v['stdout'].strip(),'host_compiler_controls',name)
name='equality-controls-details.json.gz';details=value(name);assert all(v['rc']==0 for v in details)
assert sum('llvm-diff-18'in v['argv'][0]for v in details)==2
add('equality_control_source_operations',2,'unchanged_function_bodies',name)
name='native-direct-call-selection.json.gz';calls=value(name)['calls']
for function in ('bpf_prog_array_length','bpf_prog_array_is_empty'):
 assert not calls[function]
 add(function,0,'direct_CALL_candidates_to_original_entry_in_native_text',name)
root='guest-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()]
assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
assert {v['function']for v in commands[2]['functions']}=={'bpf_prog_array_length','bpf_prog_array_is_empty'}
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in (1,3,4,7,8):assert commands[i]['children_drained']and commands[i]['differential']['equal']
add('new_names_published',2,'functions; execution counted separately',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('bpf_prog_array_length',0),('bpf_prog_array_is_empty',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected
 add(function,actual,'actual_published_entry_calls',name)
name=root+'native/arrays.csv.gz';cases=table(name);assert len(cases)==204
assert {int(v['case'])for v in cases}==set(range(204))and all(v['ids_match']=='1'for v in cases)
assert max(int(v['members'])for v in cases)==64
assert {e:sum(v['errno']==str(e)for v in cases)for e in (0,7,17,28)}=={0:135,7:3,17:2,28:64}
assert cases[-1]['members']=='0'and cases[-1]['result']=='0'
for phase in ('first','restored'):
 name=root+'compiled/arrays-'+phase+'.csv.gz';assert read(name)==read(root+'native/arrays.csv.gz')
 for label,count in [('native_matching_array_cases',204),('E2BIG_capacity_or_query_refusals',3),('EEXIST_duplicate_or_rebind_refusals',2),('ENOSPC_short_queries',64),('removed_odd_members_then_readded',32),('reuse_after_complete_removal',1)]:add(phase+'_'+label,count,'cases',name)
name=root+'differential.json.gz';diff=value(name);assert len(diff)==5 and all(v['equal']for v in diff)
add('native_comparisons',5,'separate_native_matching_files',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
for arm in ('native','compiled'):
 name=root+arm+'/version.gz';text=read(name).strip();assert 'Linux version 7.1.8 'in text and 'clang version 18.1.3'in text
 add(arm+'_image',text,'guest_kernel_version',name)
for path in sorted((r/root/'compiled/session-0').glob('candidate*.verifier.gz')):
 text=gzip.decompress(path.read_bytes()).decode();match=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert match
 add(path.stem,int(match[1]),'verifier_processed_instructions; unchanged_limit_1000000',str(path.relative_to(r)))
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
