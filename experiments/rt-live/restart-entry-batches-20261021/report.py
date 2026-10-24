#!/usr/bin/env python3
"""Separate verified publication from observed restart and disabled-call execution."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-restart-entry-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
prepared=value('functions.json.gz');fresh={'do_no_restart_syscall','__x64_sys_ni_syscall','sys_ni_syscall'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
assert len(prepared)==4 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:add(v['function'],v['status'],v.get('reason','prepared_for_guest_admission'),'functions.json.gz')
assert next(v for v in prepared if v['function']=='__x64_sys_restart_syscall')['reason']=='image-link: 7'
assert 'unmatched source storage type 72935 task_struct'in read('wave-final/3238/image-link.log.gz')
root='guest-checked/';check_plan(value(root+'plan.json.gz'),r/'guest-checked')
commands=[json.loads(v)for v in read(root+'compiled/session-0/commands.jsonl.gz').splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',root+'compiled/session-0/commands.jsonl.gz')
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
linked={v['function']:v for v in commands[2]['functions']};assert commands[2]['partial']is True
for name in fresh:assert linked[name]['applied']is True and linked[name]['errno']==0 and linked[name]['stage']=='current_image_verified'
refused=linked['__x64_sys_restart_syscall'];assert refused['stage']=='catalog'and refused['errno']==-2 and not refused['applied']and refused['preparation_reason']=='image-link: 7'
add('new_verified_exports',3,'independent_components;unchanged_resident_credential_bindings',root+'compiled/session-0/commands.jsonl.gz')
for index in [1,3,4,5,8,9,10]:assert commands[index]['children_drained']is True and commands[index]['differential']['equal']is True
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','restart_errno','socket_errno','socketpair_errno','epoll_errno','eventfd_errno','signalfd_errno','unknown_errno','guard_bytes']]==['74','0','4','38','38','38','38','38','38','4096']
add('restart_and_disabled_call_cases',64,'per_execution;74_checks;default_restart_EINTR;five_disabled_syscalls_and_unknown_number_ENOSYS;socketpair_buffer_unchanged;inaccessible_signalfd_address_not_read;protected_zero_page_retained',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
expected={'do_no_restart_syscall':128,'__x64_sys_ni_syscall':0,'sys_ni_syscall':0,'__x64_sys_getuid':771,'__x64_sys_geteuid':771}
for function,wanted in expected.items():
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==wanted
 add(function+'_actual_calls',actual,'observed_compiled_entry_calls;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
for index in [4,9]:
 actual=sum(int(v['calls'])for v in counts if v['function']=='do_no_restart_syscall'and int(v['pid'])==int(v['tgid'])==commands[index]['pid']);assert actual==64
 add('command_'+str(index)+'_default_restart_calls',actual,'actual_console_parent_entries',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)
assert sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'descriptors',name)
for index,v in enumerate([v for v in prepared if v['status']=='emitted'],2):
 name=root+f'compiled/session-0/candidate{2*index+1}.verifier.gz';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',read(name));assert matched
 add(v['function']+'_admission',int(matched[1]),'processed_instructions;unchanged_L1_1000000_limit',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
manifest=value('initial-id-mismatch-manifest.json.gz');assert [(v['id'],v['function'])for v in manifest]==[(3238,'__x64_sys_restart_syscall'),(3239,'do_no_restart_syscall'),(1323,'__x64_sys_ni_syscall'),(3714,'sys_ni_syscall')]
initial=value('initial-id-mismatch-functions.json.gz');assert sum(v['status']=='emitted'for v in initial)==1
add('initial_source_collection_id_mismatch',1,'host_preparation_only;names_now_resolved_in_source_collection_table;three_unrelated_units_refused;no_KVM_admission_credit','initial-id-mismatch-functions.json.gz')
initial=value('initial-source-bank-failure.json.gz');assert initial['tool_exit_code']==1 and initial['kvm_boots']==0
add('initial_source_bank_missing_unit',1,'host_preparation_failure;no_guest_started','initial-source-bank-failure.json.gz')
add('kvm_boots',2,'one_native_one_compiled',root+'differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
