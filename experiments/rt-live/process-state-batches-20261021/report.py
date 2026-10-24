#!/usr/bin/env python3
"""Check process-state admission and fork-isolation controls."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-process-state-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
catalog='recompiled/functions.json.gz'if(r/'recompiled/functions.json.gz').exists()else'functions.json.gz';prepared=value(catalog);fresh={'set_dumpable'};attempted=fresh;old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
refusals={name:'image-link: 7'for name in ['__x64_sys_umask','__x64_sys_personality','__x64_sys_set_tid_address']}
assert len(prepared)==4 and {v['function']for v in prepared if v['status']=='emitted'}==attempted
for v in prepared:
 if v['function']in refusals:assert v['reason']==refusals[v['function']]
 add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),catalog)
root='guest-current/';check_plan(value(root+'plan.json.gz'),r/'guest-current')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==attempted|set(refusals)and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function,reason in refusals.items():
 v=outcomes[function];assert v['stage']=='catalog'and v['errno']==-2 and not v['applied']and v['preparation_reason']==reason
add('new_verified_exports',1,'independent_component;resident_credential_bindings_preserved',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','child_checks','child_errors','parent_mode','child_mode','parent_mask_preserved','parent_personality_preserved','parent_dumpable_preserved']]==['20','0','22','0','448','509','1','1','1']
add('forked_process_state_cases',64,'per_execution;20_parent_checks_and_22_child_checks;permission_mask_low_9_bits_and_fork_isolation;UNAME26_toggle_and_restore;dumpability_set_clear_and_invalid_value;child_tid_register_and_clear;parent_state_preserved',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert actual==771
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;includes_controller_and_output;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid']
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in pid_counts if v['function']==function and v['pid']==str(pid)and v['tgid']==str(pid))
  add('command_'+str(index)+'_'+function+'_calls',actual,'actual_parent_entry_calls;includes_workload_output',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==3
add('closed_component_descriptors',3,'descriptors',name)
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
initial_boots=0
if(r/'guest-checked/native/launch.rc.gz').exists():
 initial_boots=2;initial='guest-checked/';check_plan(value(initial+'plan.json.gz'),r/'guest-checked')
 original=[json.loads(v)for v in read(initial+'compiled/session-0/commands.jsonl.gz').splitlines()];denied={v['function']:v for v in original[2]['functions']}['set_dumpable']
 assert denied['errno']==-13 and denied['stage']=='program_load'and not denied['applied']
 assert all(set(original[i]['active'])==old for i in [0,2,7])and original[6]['active']==original[11]['active']==[]
 name=initial+'compiled/session-0/candidate5.verifier.gz';text=read(name);assert 'pointer store: field authority missing for func#2 type=47719 off=1136 size=8'in text and 'processed 32 insns (limit 1000000)'in text
 add('initial_missing_field_authority',-13,'32_processed_instructions;unchanged_verifier_refuses_atomic_write',name)
 for arm,filename in [('native','console.csv'),('compiled','console-first.csv'),('compiled','console-restored.csv')]:assert read(initial+arm+'/'+filename+'.gz')==read(root+'native/console.csv.gz')
 name='field-tool-object-comparison.json.gz';assert value(name)['object_equal']is True;add('object_unchanged_after_field_tool_refresh',1,'entire_BPF_object_byte_equal',name)
 name='wave-final/13063/component/fields.tsv.gz';assert not list(csv.DictReader(read(name).splitlines(),delimiter='\t'));add('old_field_declarations',0,'rows',name)
 name='recompiled/wave-final/13063/component/fields.tsv.gz';declared=list(csv.DictReader(read(name).splitlines(),delimiter='\t'));assert any(v==dict(function='set_dumpable',btf_id='47719',offset='1136',size='8')for v in declared);add('refreshed_field_declarations',len(declared),'rows;includes_original_8_byte_atomic_span',name)
 name=initial+'differential.json.gz';assert len(value(name))==7 and all(v['equal']for v in value(name));add('initial_native_comparisons',7,'resident_credential_exports_only;new_writer_refused',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
add('final_kvm_boots',2,'one_native_and_one_compiled_boot',root+'differential.json.gz')
add('all_recorded_kvm_boots',2+initial_boots,'includes_original_pair_with_new_writer_refused',root+'differential.json.gz')
add('all_native_comparisons',7+(7 if initial_boots else 0),'separate_native_matching_outputs',root+'differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
