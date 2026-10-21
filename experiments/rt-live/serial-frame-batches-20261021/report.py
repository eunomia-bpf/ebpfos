#!/usr/bin/env python3
"""Check TTY leaves, a compiled timeout caller, serial readback and rollback."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-serial-frame-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'tty_get_char_size','tty_get_frame_size','tty_termios_baud_rate','uart_update_timeout'};leaves=fresh-{'uart_update_timeout'}
name='wave-0/functions.json.gz';initial=value(name);assert {v['function']for v in initial if v['status']=='emitted'}==leaves
assert [(v['function'],v['reason'])for v in initial if v['status']!='emitted']==[('uart_update_timeout','emit: missing_compiled_dependency')]
add('independent_preparation',3,'emitted_leaves;timeout_caller_requires_compiled_frame_size',name)
name='functions.json.gz';prepared=value(name);assert {v['function']for v in prepared}==fresh and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'prepared_not_yet_admitted',name)
name='wave-1/18109/component/providers-0.json.gz';providers=value(name);assert set(providers)=={'tty_get_frame_size'}and providers['tty_get_frame_size']['ir'].endswith('/wave-0/17702/component/component-final.bc');add('compiled_timeout_import',1,'checked_compiled_frame_size_callee_with_field_metadata',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==0 for v in commands)
for i,wanted in [(0,old),(2,old|leaves),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']
for v in commands[3]['functions']:
 if v['function']=='tty_get_frame_size':assert v['stage']=='resident'and v['reason']=='already_linked'and not v['applied']
 else:assert v['function']=='uart_update_timeout'and v['applied']and v['stage']=='current_image_verified'
add('resident_frame_size_reused',1,'already_linked_not_republished',name)
for i in [1,4,5,6,9,10,11]:assert commands[i]['children_drained']and commands[i]['differential']['equal']
name=root+'native/maps.csv.gz';cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_and_terminal_cases',192,'native_cases_per_execution',name)
name=root+'native/serial.csv.gz';cases=table(name);assert len(cases)==64
for i,v in enumerate(cases):
 size,stop,parity,rate=i%4,i//4%2,i//8%2,i//16;flags=size*16+stop*64+parity*256;baud=[13,14,15,4098][rate]
 assert v==dict(case=str(i),size_index=str(size),stop_bits=str(1+stop),parity=str(parity),rate_index=str(rate),requested_flags=str(flags),actual_flags=str(flags),input_rate=str(baud),output_rate=str(baud))
add('serial_frame_cases',64,'per_execution;four_character_widths;one_two_stop_bits;parity_off_on;four_rates;original_settings_restored',name)
for workload in ['maps','serial']:
 for phase in ['first','restored']:
  name=root+f'compiled/{workload}-{phase}.csv.gz';assert read(name)==read(root+f'native/{workload}.csv.gz');add(workload+'_'+phase,len(table(name)),'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 130 if function=='tty_get_frame_size'else 0)
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [5,10]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==(65 if function=='tty_get_frame_size'else 0);add('command_'+str(i)+'_'+function,actual,'actual_serial_parent_entries;64_changes_plus_restore',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,function,expected in [(5,'tty_get_char_size',22),(7,'tty_get_frame_size',54),(9,'tty_termios_baud_rate',66),(11,'uart_update_timeout',59)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected;add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
