#!/usr/bin/env python3
"""Distinguish initializer publication from zero observed body calls and a caller refusal."""
import argparse,csv,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-offset-initializer-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==2 and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'preparation_status',name)
root='guest-cookie-checked/'
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==10 and all(v['errno']==0 for v in commands)
for i,count in [(0,2),(2,4),(5,0),(6,4),(9,0)]:
 assert len(commands[i]['active'])==count;add('command_'+str(i)+'_'+commands[i]['op'],count,'active_bindings',name)
names={'simple_offset_init','__init_rwsem'}
assert {v['function']for v in commands[2]['functions']}==names
assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions']);add('new_names_published',2,'functions; no_observed_body_execution',name)
for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/directories.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):assert v==dict(case=str(i),initial_entries='12',cookie_resume='1',deleted_holes='6',new_entries='4',rename_inode='1',unlinked_open_directory='1')
for check,count in [('directory_lifetime_cases',64),('initial_names_checked',768),('deleted_cookie_holes',384),('new_names_checked_after_rewind',256),('renames_preserving_inode',64),('unlinked_directories_retained_by_open_descriptor',64)]:add(check,count,'per_native_matching_execution; not_compiled_body_evidence',name)
for phase in ['first','restored']:
 name=root+'compiled/directories-'+phase+'.csv.gz';assert read(name)==read(root+'native/directories.csv.gz');add(phase,64,'native_matching_cases; published_bodies_unreached',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
for function,expected in [('simple_offset_init',0),('__init_rwsem',0),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==expected;add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==4;add('closed_component_descriptors',4,'descriptors',name)
for number,function,instructions in [(5,'simple_offset_init',9),(7,'__init_rwsem',14)]:
 name=root+f'compiled/session-0/candidate{number}.verifier.gz';assert f'processed {instructions} insns (limit 1000000)'in read(name);add(function,instructions,'processed_instructions_at_L1_admission; unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs);add('native_comparisons',5,'matching_files; no_initializer_execution_claim',name)
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='21';add('initial_saved_cookie_fixture',21,'native_status; assumed_new_entries_followed_saved_position; corrected_using_sibling_traversal',name)
name='with-caller/prepare/functions.json.gz';probe=value(name);v=next(v for v in probe if v['function']=='anon_vma_ctor');assert v['status']=='native'and v['reason']=='native-entry: emitted_native_contract_argument_0';add(v['function'],v['reason'],'host_only_caller_refusal; zero_published_calls',name)
name='with-caller/compose-constructor-command.json.gz';composition=value(name);assert composition['rc']==0 and all('global_call_contract '+n in composition['stdout']for n in ['__init_rwsem','anon_vma_ctor']);add('constructor_selected_source_functions',2,'composition_inputs; emitted_call_graph_has_no_edges; native_void_argument_transport_refused',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'initial_failed_native_then_complete_native_compiled_pair',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
