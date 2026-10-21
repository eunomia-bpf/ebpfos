#!/usr/bin/env python3
"""Check VT cursor/translation entries through publication and rollback."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-vt-query-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'vc_cons_allocated','getconsxy','inverse_translate','conv_8bit_to_uni','conv_uni_to_pc'};name='functions.json.gz';prepared=value(name);assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
assert [(v['function'],v['reason'])for v in prepared if v['status']!='emitted']==[('screen_pos','native-entry: replacement_result_not_scalar_or_void')]
for v in prepared:add(v['function'],v['status'],v.get('reason','preparation_status'),name)
eligible=fresh;fresh={'inverse_translate','conv_8bit_to_uni','conv_uni_to_pc'};failed=eligible-fresh
initial='guest-checked/';initial_present=(r/(initial+'compiled/session-0/commands.jsonl.gz')).exists()
if initial_present:
 name='initial-run-command.json.gz';receipt=value(name);assert receipt['rc']==1 and 'named transition failed'in receipt['stderr'];add('initial_all_five_request',1,'original_expected_success_plan_failed;raw_failure_preserved',name)
 name=initial+'compiled/session-0/commands.jsonl.gz';before=[json.loads(v)for v in read(name).splitlines()];assert len(before)==12 and before[2]['errno']==-125 and all(not v['applied']for v in before[2]['functions'])and before[2]['bindings']==before[0]['bindings']and before[7]['bindings']==before[0]['bindings']and not before[11]['active']
 add('initial_atomic_refusal_preserves_bindings',2,'prior_UID_bindings',name)
 for v in before[2]['functions']:add('initial_'+v['function'],v['errno'],v['stage']+';not_published',name)
 for native,compiled in [('maps.csv','maps-first.csv'),('maps.csv','maps-restored.csv'),('console.csv','console-first.csv'),('console.csv','console-restored.csv'),('credentials.txt','credentials-before.txt'),('credentials.txt','credentials-after.txt'),('credentials.txt','credentials-restored.txt')]:
  assert read(initial+'native/'+native+'.gz')==read(initial+'compiled/'+compiled+'.gz')
 add('initial_native_comparisons',7,'captured_native_equal_files;original_host_validation_failed_at_atomic_refusal',initial+'compiled/console-first.csv.gz')
root='guest-final/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and commands[3]['errno']==-125 and all(v['errno']==0 for i,v in enumerate(commands)if i!=3)
for i,wanted in [(0,old),(2,allnames),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 rows_count,columns=int(v['rows']),int(v['columns']);row=i%rows_count+1;column=i%(columns-1)+1
 assert v==dict(case=str(i),rows=str(rows_count),columns=str(columns),row=str(row),column=str(column),cursor_x=str(column),cursor_y=str(row-1),character=str(ord('A')+i%26),attribute=v['attribute'],unicode_expected=str([65,163,233,937][i%4]),unicode_actual=str([65,163,233,937][i%4]),unicode_glyph=v['unicode_glyph'])
 assert 0<=int(v['attribute'])<=255 and 0<=int(v['unicode_glyph'])<=255
assert len({v['attribute']for v in cases})==40;add('console_cursor_color_cases',64,'per_execution;ASCII_cells_attributes_cursor_and_U0041_U00A3_U00E9_U03A9_through_VCSA_and_VCSU',name);add('distinct_screen_attributes',40,'64_RGB_foreground_background_pairs',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 assert actual==(771 if function in old else 256 if function=='conv_uni_to_pc'else 0)
 add(function,actual,'actual_published_entry_calls',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [5,10]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==(128 if function=='conv_uni_to_pc'else 0);add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,function,expected in [(5,'inverse_translate',463),(7,'conv_8bit_to_uni',1431),(9,'conv_uni_to_pc',93)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected;add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
assert {v['function']for v in commands[3]['functions']if v['errno']==-13}==failed and all(not v['applied']for v in commands[3]['functions'])
name=root+'compiled/session-0/candidate11.verifier.gz';assert "invalid variable offset"in read(name)and 'ptr___btf_global_storage_15666'in read(name);add('vc_cons_allocated',-13,'program_load_refusal;typed_global_storage_variable_offset;prior_bindings_preserved',name)
name=root+'compiled/session-0/candidate12.verifier.gz';assert 'invalid access to memory, mem_size=1 off=1 size=1'in read(name);add('getconsxy',-13,'program_load_refusal;second_byte_exceeds_one_byte_native_entry_span;prior_bindings_preserved',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',4 if initial_present else 2,'one_native_one_compiled_per_attempt;initial_atomic_refusal_retained',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
