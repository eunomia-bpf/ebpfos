#!/usr/bin/env python3
"""Check publication and actual directory seek execution against separate Linux."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-directory-cookie-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh='generic_llseek_cookie';resident={'__x64_sys_getuid','__x64_sys_geteuid'};active=resident|{fresh};helpers={'must_set_pos','vfs_setpos_cookie'}
prefixes=[v for v in ['', 'scoped/','closed/','readers/']if (r/v/'guest-directories/compiled/session-0/commands.jsonl.gz').exists()]
assert 'readers/'in prefixes
for prefix in prefixes:
 prepared=value(prefix+'functions.json.gz');assert len(prepared)==3
 assert {v['function']for v in prepared if v['status']=='emitted'}=={fresh}
 for v in prepared:
  if v['function']in helpers:assert v['stage']=='source-intake'and v['reason']=='no native archive definition'
 assert value(prefix+'pipeline/summary.json.gz')==dict(selected=3,compiled=1,admitted=1)
 root=prefix+'guest-directories/';check_plan(value(root+'plan.json.gz'),r/root)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()]
 assert len(commands)==12 and all(v['errno']==0 for v in commands)
 expected=active if prefix=='readers/'else resident
 for index,wanted in [(0,resident),(2,expected),(6,set()),(7,expected),(11,set())]:assert set(commands[index]['active'])==wanted
 assert commands[2]['bindings']==commands[7]['bindings']
 assert commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in resident]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==helpers|{fresh}and commands[2]['partial']
 for function in helpers:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='native_entry'and v['reason']=='missing_native_entry'
 v=outcomes[fresh]
 if prefix=='readers/':assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
 else:assert not v['applied']and v['errno']==-95 and v['stage']=='cold_link'and v['reason']=='execution_context'
 add((prefix or 'initial/')+'publication',v['errno'],'new_seek_entry;only_readers_arm_published;earlier_arms_are_refusal_diagnostics',name)
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='27',errors='0',task_entries='3',resumed_entries='3',rewind_entries='3',shared_position='1')
 for phase in ['first','restored']:
  assert read(root+f'compiled/console-{phase}.csv.gz')==read(name)
  assert read(root+f'compiled/maps-{phase}.csv.gz')==read(root+'native/maps.csv.gz')
  cases=table(root+f'compiled/maps-{phase}.csv.gz');assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs)
 add((prefix or 'initial/')+'native_comparisons',7,'separate_native_matching_outputs;earlier_refused_arms_get_no_new_execution_credit',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==expected
 for function in sorted(expected):
  calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(1536 if function==fresh else 771)
  if prefix=='readers/':add(function+'_actual_calls',calls,'observed_compiled_entries;no_ordinary_call_cost_or_benefit_measurement',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
 failures=[v for v in journal if v['result']!='0'];assert not failures if prefix=='readers/'else len(failures)==1 and failures[0]['step']=='prepare-'+fresh+'-v1'and failures[0]['result']=='-95'and failures[0]['descriptor']=='-1'
 assert all(v['transport_rc']=='0'for v in journal)
 assert sum(v['step'].startswith('close-')for v in journal)==len(expected)
 add((prefix or 'initial/')+'closed_descriptors',len(expected),'all_owned_entry_descriptors;failed_preparation_acquired_none;exact_binding_rollback',name)
 for path in (r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
  if any(v['function']==fresh for v in exports):break
 else:raise AssertionError('seek export missing')
 assert any(v['function']==fresh and int(v['btf_id'])>0 for v in exports)
 log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
 loads=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0
 add((prefix or 'initial/')+'named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit;admission_alone_is_not_publication',str(log.relative_to(r)))
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity
  if prefix=='readers/':add(arm,identity,'executed_kernel_identity',name)
name='readers/guest-directories/compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
commands=[json.loads(v)for v in read('readers/guest-directories/compiled/session-0/commands.jsonl.gz').splitlines()]
for index in [4,9]:
 pid=commands[index]['pid'];observed=[v for v in counts if v['function']==fresh and int(v['pid'])==pid]
 assert len(observed)==1 and int(observed[0]['calls'])==768 and int(observed[0]['tgid'])==pid
 add('directory_command_'+str(index)+'_compiled_calls',768,'64_cases;12_operations_per_case_reach_seek_entry;invalid_whence_refuses_before_entry',name)
name='readers/guest-directories/compiled/session-0/sample-misses.csv.gz';misses=table(name);assert len(misses)==3 and all(v['recursion_misses']=='0'for v in misses)
add('observer_recursion_misses',0,'all_three_compiled_entry_observers',name)
for label,expected in [('old-controls',40),('reader-controls',15)]:
 name=label+'.json.gz';v=value(name);assert v['rc']==0 and len(v['stdout'].splitlines())==expected
 add(label,expected,'host_compiler_controls;not_execution_evidence',name)
name='readers/pipeline/entry/1/component/driver.log.gz';log=read(name);assert 'NATIVE_QUERY_RCU generic_llseek_cookie'in log and '/repair/component-driver-current'in log
add('outlined_reader_scope',1,'whole_reader_closure_checked;volatile_reads_and_terminal_failures_preserved;no_caller_RCU_assumed',name)
for phase in ['scoped','closed']:
 name=phase+'-publish.json.gz'
 if not (r/name).exists():continue
 v=value(name);assert v['rc']==1 and 'AssertionError'in v['stderr'];add(phase+'_publication_assertion','refused','output_equality_did_not_hide_absent_publication',name)
name='seek-caller.disassembly.gz';assert re.search(r'callq[^\n]+<generic_llseek_cookie>',read(name));add('native_proc_directory_caller',1,'real_out_of_line_call_remains_in_proc_dir_llseek',name)
serials=list(r.rglob('*.serial.gz'));assert serials
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text
add('all_recorded_kvm_boots',len(serials)+2*len(prefixes),'source_guests_and_separate_native_compiled_pairs;all_recorded_refused_publication_attempts_retained','.')
add('directory_cases_per_execution',64,'27_checks;saved_cookie;three_live_tasks;resume;rewind;negative_seek;shared_duplicate_position','readers/guest-directories/native/console.csv.gz')
add('new_published_exports',1,'original_C_directory_seek_body;two_static_helpers_are_not_independent_archive_entries','readers/functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
