#!/usr/bin/env python3
"""Check time conversion publication, real timestamp entries and exact rollback."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-time-conversion-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'nsecs_to_jiffies','clock_t_to_jiffies','nsec_to_clock_t','jiffies_to_timespec64','ktime_get_coarse_real_ts64_mg'};refused={'ns_to_timespec64'};old={'__x64_sys_getuid','__x64_sys_geteuid'};active=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for row in prepared:
 if row['function']=='ns_to_timespec64':assert row['stage']=='emit'and row['reason']=='emit: native_omits_used_formal'
 add(row['function'],row['status'],row.get('reason','original_C_prepared_for_named_verification'),'functions.json.gz')
root='guest-corrected/';check_plan(value(root+'plan.json.gz'),r/'guest-corrected')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,active),(6,set()),(7,active),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
for function in refused:
 row=outcomes[function];assert not row['applied']and row['errno']==-2 and row['stage']=='catalog'and row['reason']=='not_verified_current_image'and row['preparation_stage']=='emit'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='26',errors='0',timestamp_bounds='1',ctime_order='1',mtime_order='1',interval_bounds='1',guarded_copy='1',held_bytes='1')
add('timestamp_cases',64,'per_execution;26_checks;bounded_real_time_metadata;ordered_ctime_mtime;guarded_clock_output;valid_zero_RR_interval;EFAULT;process_ticks;held_unlinked_bytes',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases;real_coarse_timestamp_calls_counted',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_terminal_'+phase,192,'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(771 if function in old else 4041 if function=='ktime_get_coarse_real_ts64_mg'else 0);add(function+'_actual_calls',calls,'observed_compiled_entries;coarse_provider_executes;other_new_entries_publication_only',name)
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
assert value('pipeline/summary.json.gz')==dict(selected=6,compiled=6,admitted=6)
source=value('pipeline/verified.json.gz');assert len(source)==6 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh|refused
serials=list(r.rglob('*.serial.gz'));assert len(serials)==2
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
relocations=value('generated-client-relocations.json.gz');assert len(relocations)>0;relocated=sum(v['bytes']for v in relocations);add('generated_client_bytes_relocated',relocated,'finished_generated_controllers_only;byte_mode_checked_atomic_symlinks;no_raw_or_canonical_inputs_moved','generated-client-relocations.json.gz')
assert read('guest-callers/native/launch.rc.gz').strip()=='1'and read('guest-callers/native/console.csv.gz').count('\n')==1
assert 'time conversion case 0 check 14 errno 0'in read('guest-callers/native-serial.log.gz')
assert not(r/'guest-callers/compiled/launch.rc.gz').exists()
add('initial_native_fixture_refusal',1,'nonzero_RR_interval_was_incorrect_for_idle_SCHED_OTHER;corrected_fixture_accepts_zero;no_compiled_boot_for_initial_pair','guest-callers/native-serial.log.gz')
assert '<ktime_get_coarse_real_ts64_mg>'in read('timestamp-callers.disassembly.gz')
add('all_recorded_kvm_boots',len(serials)+3,'source_guests_initial_failed_native_and_corrected_separate_native_compiled_pair','pipeline/verify/kvm/named-source-list.serial.gz')
add('new_published_exports',5,'original_C_time_entries;ordinary_call_cost_and_benefit_unmeasured','functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
