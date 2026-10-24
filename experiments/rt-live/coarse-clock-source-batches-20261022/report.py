#!/usr/bin/env python3
"""Check source closure, live normalization calls, publication and exact rollback."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-coarse-clock-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'ktime_get_coarse_real_ts64','ktime_get_coarse_ts64','ktime_get_seconds','ktime_get_real_seconds','set_normalized_timespec64'};old={'__x64_sys_getuid','__x64_sys_geteuid'};active=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
assert value('pipeline/summary.json.gz')==dict(selected=5,compiled=5,admitted=5)
source=value('pipeline/verified.json.gz');assert len(source)==5 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
initial=value('pipeline/independent-verified.json.gz');missing=next(v for v in initial if v['function']=='ktime_get_coarse_ts64');assert not missing['verdict']['admitted']and 'set_normalized_timespec64'in missing['verdict']['libbpf_log']
providers=value('pipeline/source-providers/attempts.json.gz');assert any(v['function']=='ktime_get_coarse_ts64'and v['providers']==['set_normalized_timespec64']and v['rc']==0 for v in providers)
add('original_C_source_admission',5,'selected_compiled_and_admitted;normalization_provider_closes_original_monotonic_reader','pipeline/summary.json.gz')
root='guest-supported/';check_plan(value(root+'plan.json.gz'),r/'guest-supported')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,active),(6,set()),(7,active),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh and not commands[2]['partial']
for function in fresh:
 v=outcomes[function];assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='27',errors='0',seconds_bounds='1',monotonic_order='1',guarded_copy='1',unsupported_coarse='1',bad_pointer='1')
add('clock_cases',64,'per_execution;27_checks;time_syscall_seconds_bounds;monotonic_order;guarded_outputs;EINVAL_unsupported_coarse_clocks;EFAULT',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_terminal_'+phase,192,'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function)
 if function in old:assert calls==771
 elif function=='set_normalized_timespec64':assert calls>0
 else:assert calls==0
 add(function+'_actual_calls',calls,'observed_compiled_entries;zero_means_publication_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==7;add('closed_component_descriptors',7,'all_published_descriptors_closed;rollback_restores_exact_bindings',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;actual_execution_counted_separately',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(fresh):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
  if any(v['function']==function for v in exports):matches.append((path,exports))
 assert len(matches)==1;path,exports=matches[0];assert any(v['function']==function and int(v['btf_id'])>0 for v in exports)
 path=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.read_bytes()).decode());assert matched and int(matched[1])>0
 loads=table(str(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).relative_to(r)));assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(path.relative_to(r)))
serials=list(r.rglob('*.serial.gz'));assert len(serials)==3
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
disassembly=read('clock-callers.disassembly.gz');time_body=disassembly.split('<__x64_sys_time>:',1)[1].split('\n\n',1)[0];assert '<timekeeper_data+0x40>'in time_body and '<ktime_get_real_seconds>'not in time_body
initial_native=(r/'guest-clocks/native/launch.rc.gz').exists()
if initial_native:
 assert read('guest-clocks/native/launch.rc.gz').strip()=='1'and read('guest-clocks/native/console.csv.gz').count('\n')==1
 assert 'coarse clock case 0 check 1 errno 22'in read('guest-clocks/native-serial.log.gz')
 assert not(r/'guest-clocks/compiled/launch.rc.gz').exists()
 add('initial_native_fixture_refusal',1,'POSIX_TIMERS_disabled;coarse_clock_getres_returns_EINVAL;corrected_fixture_checks_actual_Linux_behavior;no_initial_compiled_boot','guest-clocks/native-serial.log.gz')
add('all_recorded_kvm_boots',len(serials)+2+int(initial_native),'source_guests_optional_failed_native_and_corrected_separate_native_compiled_pair','pipeline/verify/kvm/named-source-list.serial.gz')
if (r/'posix-clock-config.txt.gz').exists():
 assert read('posix-clock-config.txt.gz').strip()=='# CONFIG_POSIX_TIMERS is not set'
 add('coarse_syscall_backend','disabled','retained_L1_config;coarse_syscalls_refuse_before_reaching_reader_entries','posix-clock-config.txt.gz')
if (r/'report-corrections.json.gz').exists():
 corrections=value('report-corrections.json.gz');assert corrections['guest_results_unchanged']and len(corrections['host_report_expectations_corrected'])==2
 add('corrected_host_report_expectations',2,'zero_seconds_getter_calls_and_three_source_boots;no_guest_results_changed','report-corrections.json.gz')
add('new_published_exports',5,'original_C_time_entries;ordinary_call_cost_and_benefit_unmeasured','functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
