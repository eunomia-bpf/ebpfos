#!/usr/bin/env python3
"""Keep refused admission distinct from a passing atomic-refusal control."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-btf-lookup-batches-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='prepare/functions.json.gz';prepared=value(name);assert len(prepared)==3
for v in prepared:
 add(v['function'],v['status']+': '+v.get('reason',''),'preparation_status',name)
 if v['function']=='btf_find_by_name_kind':assert v['reason']=='emit: existing_packed_callers'
 else:assert v['status']=='emitted'
name='native-callers-command.json.gz';calls=value(name);assert calls['rc']==0
for function in ['btf_ctx_arg_idx','btf_check_sorted']:
 assert any('callq'in line and '<'+function+'>'in line for line in calls['stdout'].splitlines())
 add(function,1,'selected_native_direct_caller_witness',name)
for function,i in [('bpf_session_filter',7961),('bpf_d_path_allowed',8018)]:
 name='filters/prepare/functions.json.gz';entry=next(v for v in value(name)if v['function']==function)
 assert entry['status']=='native'and entry['reason']=='emit: 1'
 name=f'filters/prepare/{i}/component/storage-{i}.log.gz';text=read(name)
 assert 'live Linux allocation lacks real kernel storage'in text
 symbol='session_kfunc_set_ids'if i==7961 else'btf_allowlist_d_path'
 assert symbol in text
 add(function,symbol,'unbound_live_BTF_ID_table; no object or publication',name)
name='source-bounds-9591-command.json.gz';proof=value(name)
assert proof['rc']==0 and 'finite_memory_loop_iterator btf_ctx_arg_idx state_bits=16 digits=1'in proof['stderr']
add('outer_source_bound',16,'bits represented by one numeric iterator',name)
parser_raw=r.parent/'rt-integer-parser-batches-20261020-01'
path=parser_raw/'prepare/functions.json.gz'
parser_entries=json.loads(gzip.decompress(path.read_bytes()))
assert {v['function']for v in parser_entries}=={'_parse_integer','_parse_integer_limit'}
for v in parser_entries:
 assert v['status']=='native'and v['reason']=='native-entry: no_entry_trace_site'
 rows.append((v['function'],v['reason'],'host preparation refusal; not admitted or executed',str(path)))
name='initial-context-driver-build-command.json.gz';assert value(name)['rc']==1
add('initial_test_header',1,'host build failure; missing forward declaration corrected',name)
for run,expected in [('guest-checked',{'btf_ctx_arg_idx':-22,'btf_check_sorted':-13}),('guest-source-loop',{'btf_ctx_arg_idx':-7}),('guest-refusal',{'btf_ctx_arg_idx':-22,'btf_check_sorted':-13})]:
 root=run+'/'
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
 assert len(commands)==10
 for i in [0,1,3,4,5,6,7,8,9]:assert commands[i]['errno']==0
 refusal=commands[2];assert refusal['errno']==-125 and not refusal['partial']and not refusal['recovery_pending']
 assert {v['function']:v['errno']for v in refusal['functions']}==expected
 assert all(v['stage']=='program_load'and not v['applied']for v in refusal['functions'])
 assert refusal['bindings']==commands[0]['bindings']and refusal['active']==commands[0]['active']
 assert set(refusal['active'])=={'__x64_sys_getuid','__x64_sys_geteuid'}
 assert not commands[5]['bindings']and commands[6]['bindings']==refusal['bindings']and not commands[9]['bindings']
 add(run,-125,'atomic_refusal; both old bindings preserved, rollback and removal complete',name)
 add(run,0,'new_names_published',name)
 for function,error in expected.items():add(run+':'+function,error,'current_L1_admission_errno',name)
 for i in [1,3,4,7,8]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
 name=root+'native/contexts.csv.gz';cases=table(name);assert len(cases)==128
 assert {int(v['case'])for v in cases}==set(range(128))
 for offset in [0,8,4,-8]:
  selected=[v for v in cases if int(v['offset'])==offset];assert len(selected)==32
  assert all((v['accepted'],v['errno'])==(('1','0')if offset==0 else('0','13'))for v in selected)
  add(run+':offset'+str(offset),32,'native_tracing_program_load_cases_per_execution',name)
 for phase in ['first','restored']:
  name=root+'compiled/contexts-'+phase+'.csv.gz';assert read(name)==read(root+'native/contexts.csv.gz')
  add(run+':'+phase,128,'native_matching_cases; candidate functions not running',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
 assert {v['function']for v in counts}=={'__x64_sys_getuid','__x64_sys_geteuid'}
 for function in ['__x64_sys_getuid','__x64_sys_geteuid']:
  actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==771
  add(run+':'+function,actual,'actual_old_compiled_entry_calls',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
 assert all(v['transport_rc']==v['result']=='0'for v in journal)
 assert sum(v['step'].startswith('close-')for v in journal)==2
 add(run,2,'old_component_descriptors_closed',name)
 for phase in ['before','after','restored']:
  assert read(root+'compiled/credentials-'+phase+'.txt.gz')==read(root+'native/credentials.txt.gz')
 name=root+'compiled/session-0/commands.jsonl.gz'
 if run=='guest-refusal':
  name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==5 and all(v['equal']for v in diffs)
 add(run,5,'separate_native_matching_files',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version
  add(run+':'+arm,version,'guest_kernel_identity',name)
 for candidate,function,message,processed in ([(5,'btf_ctx_arg_idx','infinite loop detected',768),(6,'btf_check_sorted',"reference type('UNKNOWN ') size cannot be determined",2)]if run!='guest-source-loop'else[(5,'btf_ctx_arg_idx','8193 jumps',196699)]):
  name=root+f'compiled/session-0/candidate{candidate}.verifier.gz';text=read(name)
  assert message in text and f'processed {processed} insns (limit 1000000)'in text
  add(run+':'+function,message,'raw_verifier_refusal',name)
  add(run+':'+function,processed,'processed_instructions; unchanged 1000000 limit',name)
for name in ['initial-run-command.json.gz','source-loop-run-command.json.gz']:assert value(name)['rc']==1
name='run-command.json.gz';assert value(name)['rc']==0
add('explicit_refusal_control',0,'framework_run_rc; admission failure remains expected',name)
add('total_native_comparisons',15,'matching_files_across_three_separate_native/compiled_pairs','guest-refusal/differential.json.gz')
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
