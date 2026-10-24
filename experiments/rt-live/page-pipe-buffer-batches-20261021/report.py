#!/usr/bin/env python3
"""Keep stock pointer refusals separate from newly admitted scalar predicates."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-page-pipe-buffer-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'too_many_pipe_buffers_soft','too_many_pipe_buffers_hard'};old={'__x64_sys_getuid','__x64_sys_geteuid'};failed={'generic_pipe_buf_release','generic_pipe_buf_try_steal','generic_pipe_buf_get','page_cache_pipe_buf_release','page_cache_pipe_buf_confirm'};missing='user_page_pipe_buf_try_steal'
prepared=value('functions.json.gz');assert len(prepared)==8 and {v['function']for v in prepared if v['status']=='emitted'}==fresh|failed
assert next(v for v in prepared if v['function']==missing)['status']=='missing'
for v in prepared:add(v['function'],v['status'],v.get('reason','host_preparation_only;guest_admission_checked_separately'),'functions.json.gz')
for root,accepted in [('initial-refused/',old),('guest-checked/',old|fresh)]:
 check_plan(value(root+'plan.json.gz'),r/root)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 assert set(commands[0]['active'])==old and set(commands[2]['active'])==accepted and commands[7]['bindings']==commands[2]['bindings']and commands[6]['bindings']==commands[11]['bindings']==[]
 assert [v for v in commands[2]['bindings']if v['function']in old]==commands[0]['bindings']
 outcomes={v['function']:v for v in commands[2]['functions']};assert all(outcomes[n]['errno']==-13 and outcomes[n]['stage']=='program_load'and outcomes[n]['applied']is False for n in failed)
 unavailable=outcomes[missing];assert unavailable['errno']==-2 and unavailable['stage']=='catalog'and unavailable['preparation_stage']=='source'and unavailable['preparation_reason']=='source: missing_unit'and unavailable['applied']is False
 if root=='guest-checked/':
  for n in fresh:assert outcomes[n]['errno']==0 and outcomes[n]['stage']=='current_image_verified'and outcomes[n]['applied']is True
 else:assert commands[2]['bindings']==commands[0]['bindings']and all(v['applied']is False for v in outcomes.values())
 for index in [1,3,4,5,8,9,10]:assert commands[index]['children_drained']is True and commands[index]['differential']['equal']is True
 add(root+'linked_new_exports',len(accepted-old),'actual_verifier_admitted_and_published_exports',name)
 cases=table(root+'native/console.csv.gz');assert len(cases)==64
 for index,v in enumerate(cases):assert v==dict(case=str(index),checks='45',errors='0',input_bytes='12288',input_offset='8192',input_position='17',output_bytes='4116',tail_bytes='8188',duplicate_suffix='4093',zero_bytes='4096',empty_errno='11')
 add(root+'pipe_cases',64,'per_execution;45_checks;file_page_references_duplicated;17_byte_prefix_consumed;4099_byte_move;8175_byte_tail;4093_byte_duplicate_suffix;explicit_offsets_zero_prefixes_and_guards;zero_device_splice;EAGAIN_and_EOF',root+'native/console.csv.gz')
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(root+'console_'+phase,64,'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==accepted
 for n in accepted:
  actual=sum(int(v['calls'])for v in counts if v['function']==n);assert actual==(771 if n in old else 0);add(root+n+'_actual_calls',actual,'observed_entry_calls;zero_is_admission_and_publication_only',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['result']==v['transport_rc']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==len(accepted)
 add(root+'closed_component_descriptors',len(accepted),'descriptors',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add(root+'native_comparisons',7,'separate_native_matching_outputs',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(root+arm,identity,'executed_kernel_identity',name)
 directory=r/root/'compiled/session-0';seen=set()
 for path in directory.glob('candidate*.verifier.gz'):
  text=gzip.decompress(path.read_bytes()).decode();name=next((n for n in fresh|failed if f'Validating {n}() func#1'in text or f"Func#1 ('{n}')"in text),None)
  if name is None:continue
  assert name not in seen;seen.add(name);match=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert match
  if name in failed:
   assert ("invalid mem access 'scalar'"in text if name!='page_cache_pipe_buf_release'else 'pointer arithmetic on untrusted_ptr_or_null_'in text)
   add(root+name+'_refusal',-13,'stock_verifier_refusal;processed='+match[1]+';unchanged_limit_1000000;no_new_body_execution_credit',str(path.relative_to(r)))
  else:assert int(match[1])==23;add(root+name+'_admission',23,'processed_instructions;unchanged_limit_1000000',str(path.relative_to(r)))
 assert seen==(failed if root=='initial-refused/'else failed|fresh)
initial=value('initial-missing-unit.json.gz');assert initial['tool_exit_code']==1 and initial['kvm_boots']==0
add('initial_missing_source_abort',1,'host_failure;missing_unit_now_retained_as_a_refused_offer','initial-missing-unit.json.gz')
initial=value('initial-offset-type-console-build-command.json.gz');assert initial['rc']==1 and "unknown type name 'loff_t'"in initial['stderr']
add('initial_host_offset_typename_failure',1,'host_build_only;corrected_to_libc_off_t;zero_guests','initial-offset-type-console-build-command.json.gz')
reuse=value('directory-reuse.json.gz');assert reuse['initial_exports_overwritten']is True and reuse['source_scripts_restored_from_HEAD']is True
add('original_initial_exports_lost',1,'accidental_existing_directory_reuse;published_original_CSV_preserved;original_final_exports_preserved;new_initial_pair_extracted_into_fresh_directory','directory-reuse.json.gz')
retained=value('preserved-original-final-check-command.json.gz');assert retained['rc']==0;add('original_final_pair_replay',7,'existing_separate_native_comparisons_still_pass;no_new_KVM_credit','preserved-original-final-check-command.json.gz')
tests=value('host-tests-command.json.gz');assert tests['rc']==0 and 'Ran 15 tests'in tests['stderr'];add('host_tests',15,'passed;nonempty_output_refuses_before_staging;fresh_and_empty_outputs_supported;launcher_and_native_oracle_checks','host-tests-command.json.gz')
add('new_kvm_boots',4,'two_native_compiled_pairs;original_retained_final_replay_is_not_a_new_boot','guest-checked/differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
