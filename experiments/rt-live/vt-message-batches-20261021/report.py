#!/usr/bin/env python3
"""Check VT message routing, output flow and font helper publication."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-vt-message-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
name='functions.json.gz';prepared=value(name);fresh={v['function']for v in prepared if v['status']=='emitted'};assert len(prepared)==5 and fresh=={'vc_font_pitch','vc_font_size','vt_kmsg_redirect','con_write_room','con_ldisc_ok'}
for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_not_yet_admitted'),name)
name='initial-run-command.json.gz';initial=value(name);assert initial['rc']==1 and 'native oracle launch failed'in initial['stderr'];add('initial_native_oracle',1,'failed_before_any_compiled_launch',name)
name='guest-checked/native/launch.rc.gz';assert read(name).strip()=='3';add('initial_native_exit',3,'zero_font_query_capacities',name)
name='guest-checked/native/console.csv.gz';failed=table(name);assert len(failed)==1 and failed[0]['errors']=='1'and all(failed[0][k]=='0'for k in ['width','height','charcount'])
name='guest-checked/native-serial.log.gz';assert 'query installed console font errno 28'in read(name);add('initial_native_font_query',28,'ENOSPC;query_width_and_height_are_input_capacities;fixture_corrected',name)
root='guest-final/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[7]['bindings']==commands[2]['bindings']
assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
assert {v['function']for v in commands[2]['functions']}==fresh and all(v['applied']and v['stage']=='current_image_verified'for v in commands[2]['functions'])
for i in [1,3,4,5,8,9,10]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 assert v['case']==str(i)and v['checks']=='12'and v['errors']=='0'and v['first']==str(i%2)and v['second']==str(1-i%2)and [v[k]for k in ['ready','stopped','resumed']]==['1','0','1']and v['ldisc_errno']=='22' and all(int(v[k])>0 for k in ['width','height','charcount'])
for key in ['width','height','charcount']:
 assert len({v[key]for v in cases})==1;add('installed_font_'+key,cases[0][key],'native_geometry',name)
add('VT_message_flow_font_cases',64,'per_execution;routing_replaced_and_restored;output_poll_tracks_stop_resume;unsupported_discipline_refused_without_change;installed_font_geometry_queried',name)
for workload in ['maps','console']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function)
 assert actual==({'con_write_room':384,'con_ldisc_ok':128}.get(function,771 if function in old else 0))
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,9]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual=={'con_write_room':192,'con_ldisc_ok':64}.get(function,0);add('command_'+str(i)+'_'+function,actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==7;add('closed_component_descriptors',7,'descriptors',name)
name=root+'compiled/session-0/sample-attachments.csv.gz';attachments=table(name);assert {v['function']for v in attachments}==allnames and all(v['rc']=='0'and v['version']=='1'for v in attachments)
for index,function in [(5,'vc_font_pitch'),(7,'vc_font_size'),(9,'vt_kmsg_redirect'),(11,'con_write_room'),(13,'con_ldisc_ok')]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched;add(function,int(matched[1]),'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',3,'initial_native_fixture_failure_then_one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
