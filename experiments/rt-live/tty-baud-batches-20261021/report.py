#!/usr/bin/env python3
"""Check TTY termios leaves, typed wrapper refusal and rollback."""
import argparse,csv,gzip,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-tty-baud-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(n):return gzip.decompress((r/n).read_bytes()).decode(errors='replace')
def value(n):return json.loads(read(n))
def table(n):return list(csv.DictReader(read(n).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'tty_termios_copy_hw','tty_termios_hw_change','tty_termios_encode_baud_rate','tty_termios_input_baud_rate'};wrapper='tty_encode_baud_rate';leaves=fresh
name='wave-0/functions.json.gz';initial=value(name);assert {v['function']for v in initial if v['status']=='emitted'}==leaves
assert [(v['function'],v['reason'])for v in initial if v['status']!='emitted']==[(wrapper,'emit: missing_compiled_dependency')]
add('independent_preparation',4,'emitted_leaves;wrapper_requires_compiled_termios_encoder',name)
name='functions.json.gz';prepared=value(name);assert {v['function']for v in prepared}==fresh|{wrapper} and all(v['status']=='emitted'for v in prepared)
for v in prepared:add(v['function'],v['status'],'prepared_not_yet_admitted',name)
name='wave-1/17801/component/providers-0.json.gz';providers=value(name);assert set(providers)=={'tty_termios_encode_baud_rate'}and providers['tty_termios_encode_baud_rate']['ir'].endswith('/wave-0/17799/component/component-final.bc');add('compiled_wrapper_import',1,'checked_compiled_termios_encoder;root_later_refused_at_load',name)
root='guest-checked/';old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=old|fresh
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==13 and all(v['errno']==(-125 if i==3 else 0)for i,v in enumerate(commands))
for i,wanted in [(0,old),(2,old|leaves),(3,allnames),(7,set()),(8,allnames),(12,set())]:
 assert set(commands[i]['active'])==wanted;add('command_'+str(i)+'_'+commands[i]['op'],len(wanted),'active_bindings',name)
assert commands[8]['bindings']==commands[3]['bindings']
assert commands[3]['active']==commands[2]['active']and commands[3]['bindings']==commands[2]['bindings']
for v in commands[3]['functions']:
 if v['function']=='tty_termios_encode_baud_rate':assert v['stage']=='resident'and v['reason']=='already_linked'and not v['applied']
 else:assert v['function']==wrapper and v['errno']==-22 and v['stage']=='program_load'and not v['applied']
add('wrapper_publication',-125,'atomic_refusal_preserves_earlier_bindings',name)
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
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 130 if function=='tty_termios_encode_baud_rate'else 386 if function=='tty_termios_input_baud_rate'else 0)
 add(function,actual,'actual_published_entry_calls;zero_is_admission_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for i in [4,5,9,10]:
 for function in sorted(fresh):
  actual=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==commands[i]['pid']);assert actual==(65 if i in [5,10]and function in ['tty_termios_encode_baud_rate','tty_termios_input_baud_rate']else 128 if i in [4,9]and function=='tty_termios_input_baud_rate'else 0);add('command_'+str(i)+'_'+function,actual,'actual_workload_parent_entries;serial_64_changes_plus_restore;terminal_128_initializations',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'descriptors',name)
for index,function,expected in [(5,'tty_termios_copy_hw',21),(7,'tty_termios_hw_change',32),(9,'tty_termios_encode_baud_rate',1169),(11,'tty_termios_input_baud_rate',110)]:
 name=root+f'compiled/session-0/candidate{index}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched and int(matched[1])==expected;add(function,expected,'processed_instructions_at_L1_admission;unchanged_1000000_limit',name)
name=root+'compiled/session-0/candidate13.verifier.gz';failure=read(name);assert 'arg#0 fixed memory cannot erase typed write authority'in failure and 'Caller passes invalid args into func#4'in failure
add(wrapper,-22,'load_refusal;typed_tty_subobject_cannot_be_erased_into_fixed_memory;not_published',name)
name='run-command.json.gz';original=value(name)
if original['rc']:
 assert original['rc']==1 and 'named transition failed'in original['stderr'];add('initial_success_expectation',1,'host_check_refusal_preserved;guest_outputs_unchanged',name)
 name='verify-command.json.gz';assert value(name)['rc']==0;add('checked_negative_expectation',0,'tools_rt_check;recomputes_native_differentials_and_transaction_history_from_saved_bytes',name)
else:add('checked_negative_expectation',0,'original_run_declared_expected_refusal',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_files',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';version=read(name).strip();assert 'Linux version 7.1.8 'in version and 'clang version 18.1.3'in version;add(arm,version,'guest_kernel_identity',name)
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
