#!/usr/bin/env python3
"""Check selected source composition, publication and native directory behavior."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-directory-mutation-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
new={'inode_needs_sync','inode_nohighmem'};published=new|{'drop_nlink'};old={'__x64_sys_getuid','__x64_sys_geteuid'};active=published|old
initial=value('pipeline-functions.json.gz');assert len(initial)==5 and all(v['status']=='native'and 'only small returns supported'in v['reason']for v in initial)
for row in initial:add(row['function']+'_initial_refusal',row['reason'],'codegen;timestamp_provider_absent_from_selected_cut','pipeline-functions.json.gz')
assert value('pipeline/summary.json.gz')==dict(selected=5,compiled=0,admitted=0)
assert value('composed/summary.json.gz')==dict(selected=8,compiled=8,admitted=2)
for phase in ['caller-pipeline','legalized-pipeline','final-pipeline']:assert value(phase+'/summary.json.gz')==dict(selected=11,compiled=8,admitted=3)
final=value('final-pipeline-functions.json.gz');assert len(final)==11 and {v['function']for v in final if v['status']=='emitted'}==published
refused={v['function']for v in final if v['status']!='emitted'}
for row in final:
 if row['function']in ['simple_unlink','simple_rmdir','d_make_discardable']:assert row['stage']=='types'and'unresolved indirect call'in row['reason']
 elif row['function']not in published:assert row['stage']=='admission'and"extern 'ns_to_timespec64'"in row['reason']
 add(row['function'],row['status'],row.get('reason','original_C_prepared_for_named_verification'),'final-pipeline-functions.json.gz')
for phase in ['caller-pipeline','legalized-pipeline']:
 prior=value(phase+'/prepared.json.gz');assert all(row['stage']=='codegen'and'only small returns supported'in row['reason']for row in prior if row['function']in ['simple_unlink','simple_rmdir'])
for row in value('final-pipeline/source-providers/compiled.json.gz'):
 if row['function']in ['simple_unlink','simple_rmdir']:assert row['stage']=='types'and'unresolved indirect call'in row['diagnostic']
add('refused_graph_diagnostic_refresh',2,'formerly_stale_codegen_rows_now_name_actual_joined_callback_target_refusals;admitted_callers_still_preserved','final-pipeline/prepared.json.gz')
for name in ['final-result-imports-test-command.json.gz','source-provider-tests-command.json.gz']:assert value(name)['rc']==0
controls=value('final-result-test-summary.json.gz');assert controls==dict(ordinary_link_bytes_unchanged=True,joined_aggregate_call_legalized=True,volatile_effects_retained=True,host_return_and_state_pairs=2050,source_result_mismatch_refused=True)
add('host_return_and_state_pairs',2050,'two_1025_case_oracles;both_result_words_and_volatile_counter_retained;ordinary_join_bytes_unchanged;wrong_result_layout_refuses','final-result-test-summary.json.gz')
assert 'Ran 17 tests'in value('source-provider-tests-command.json.gz')['stderr'];add('source_provider_controls',17,'orchestration_only;refused_graph_progress;failed_replacements_preserve_admitted_graphs','source-provider-tests-command.json.gz')
inline=0
for path in(r/'final-pipeline/source-providers/join').rglob('source-imports.json.gz'):
 q=json.loads(gzip.decompress(path.read_bytes()));assert q['rc']==0
 inline+=q['stderr'].count('REGISTER_RESULT_INLINE ')
assert inline>0;add('joined_aggregate_calls_legalized',inline,'existing_LLVM_body_inlining_after_source_and_register_ABI_checks;debug_scopes_effects_and_verifier_limits_retained','final-pipeline/source-providers/attempts.json.gz')
callers=value('native-caller-readback.json.gz');assert callers['rc']==0 and len(callers['rows'])==8 and all(not row['link_helper_calls']for row in callers['rows']);add('inspected_native_callbacks_and_proc_readers',8,'no_calls_to_four_link_count_exports;bounded_readback_not_a_whole_image_census','native-caller-readback.json.gz')
assert '<d_make_discardable>'in read('native-callers.disassembly.gz');add('discardable_dentry_native_callers',1,'real_callback_calls_exist_but_unresolved_target_sets_keep_this_entry_unpublished','native-callers.disassembly.gz')
root='guest-callers/';check_plan(value(root+'plan.json.gz'),r/'guest-callers');name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(line)for line in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,active),(6,set()),(7,active),(11,set())]:assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==published|refused and commands[2]['partial']is True
for function in published:assert outcomes[function]['applied']and outcomes[function]['errno']==0 and outcomes[function]['stage']=='current_image_verified'
for function in refused:assert not outcomes[function]['applied']and outcomes[function]['errno']==-2 and outcomes[function]['stage']=='catalog'and outcomes[function]['reason']=='not_verified_current_image'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='42',errors='0',linked_count='3',held_count='0',directory_count='2',alias_bytes='1',link_errno='1')
add('directory_and_symlink_cases',64,'per_execution;42_checks;hardlinks_rename_held_unlinked_bytes_directory_counts_and_EPERM;512_byte_symlinks_hardlinked_unlinked_and_read_with_guards_and_truncation',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'native_matching_cases;new_entry_counts_checked_separately',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192;add('process_terminal_'+phase,192,'native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(771 if function in old else 0);add(function+'_actual_calls',calls,'observed_entries;zero_means_publication_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5;add('closed_component_descriptors',5,'exact_rollback_bindings;all_published_descriptors_closed',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert'Linux version 7.1.8 'in identity and'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(published):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  if any(v['function']==function for v in csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines())):matches.append(path)
 assert len(matches)==1;path=matches[0].with_name(matches[0].name.replace('.exports.csv.gz','.verifier.gz'));text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched;add(function+'_named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit',str(path.relative_to(r)))
serials=list(r.rglob('*.serial.gz'));assert len(serials)==8
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert'WK_COMPLETE'in text and'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
add('all_recorded_kvm_boots',len(serials)+2,'source_guests_plus_separate_native_compiled_pair','final-pipeline/summary.json.gz')
add('new_linked_names',2,'two_new_inode_entries;drop_nlink_previously_admitted;ordinary_call_cost_and_benefit_unmeasured','final-pipeline-functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
