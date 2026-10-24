#!/usr/bin/env python3
"""Check original-C file callbacks, live framework publication and real callers."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-file-callback-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'stream_open','nonseekable_open','noop_llseek'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==3 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:add(v['function'],v['status'],'original_C_prepared_for_named_admission','functions.json.gz')
tags=([('guest-checked',37)]if(r/'guest-checked').is_dir()else[])+[('guest-callers',44)]
for tag,checks_per_case in tags:
 root=tag+'/';check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
  assert set(commands[index]['active'])==wanted;add(tag+'_command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh and commands[2]['partial']is False
 for function in fresh:
  v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):
  assert v['case']==str(index)and[v[k]for k in ['checks','errors','seek_errno','pread_errno','pwrite_errno','full_position']]==[str(checks_per_case),'0','29','29','29','0']
  assert all(int(v[k])==index+1 for k in ['pipe_byte','fifo_byte','pty_byte'])
  if tag=='guest-callers':assert v['random_position']=='0'
 add(tag+'_file_callback_cases',64,f'per_execution;{checks_per_case}_checks;pipe_FIFO_terminal_ESPIPE;bidirectional_terminal_bytes;duplicate_device_positions',name)
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(tag+'_console_'+phase,len(table(name)),'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
  add(tag+'_process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
 for function in sorted(allnames):
  actual=sum(int(v['calls'])for v in counts if v['function']==function)
  wanted=771 if function in old else 384 if tag=='guest-callers'and function=='noop_llseek'else 0
  assert actual==wanted,(tag,function,actual,wanted)
  add(tag+'_'+function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
 if tag=='guest-callers':
  name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
  for index in [4,9]:
   pid=commands[index]['pid'];actual=sum(int(v['calls'])for v in pid_counts if v['function']=='noop_llseek'and v['pid']==v['tgid']==str(pid));assert actual==192
   add('command_'+str(index)+'_noop_llseek_calls',actual,'actual_console_parent_entries;64_cases_three_seeks',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5
 add(tag+'_closed_component_descriptors',5,'descriptors',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add(tag+'_native_comparisons',7,'separate_native_matching_outputs',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(tag+'_'+arm,identity,'executed_kernel_identity',name)
root='guest-callers/'
for function in sorted(fresh):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
source=value('pipeline/independent-verified.json.gz');assert len(source)==3 and {v['function']for v in source}==fresh
selection=value('pipeline/source-selection.json.gz');assert len(selection)==3 and len({v['source_c']for v in selection})==2
assert {Path(v['source_c']).name for v in selection}=={'open.c','read_write.c'}
for v in source:
 verdict=v['verdict'];assert verdict['admitted']is True and verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted'
 matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
 add(v['function']+'_independent_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','pipeline/independent-verified.json.gz')
serials=list((r/'pipeline/verify/kvm').glob('*.serial.gz'));assert len(serials)==1
serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
add('new_verified_exports',3,'original_C_ABIs;resident_UID_bindings_preserved','functions.json.gz')
add('independent_source_kvm_boots',1,'three_roots_two_C_TUs','pipeline/verify/kvm/named-source-list.serial.gz')
add('all_recorded_kvm_boots',1+2*len(tags),'source_admission_plus_separate_native_compiled_pairs','pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
