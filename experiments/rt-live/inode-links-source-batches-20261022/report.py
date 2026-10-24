#!/usr/bin/env python3
"""Check live inode link writers, retained refusals and exact rollback."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-inode-links-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'drop_nlink','clear_nlink','set_nlink','inc_nlink'};refused=set();old={'__x64_sys_getuid','__x64_sys_geteuid'};active=fresh|old
initial=value('functions.json.gz');assert len(initial)==4 and all(v['status']=='native'and v['stage']=='admission'and v['reason']=='pointer store: destination is not writable'for v in initial)
for v in initial:add(v['function']+'_initial_refusal',v['reason'],'stock_verifier;superblock_write_outside_RCU','functions.json.gz')
if(r/'scoped-functions.json.gz').exists():
 partial=value('scoped-functions.json.gz');assert {v['function']for v in partial if v['status']=='emitted'}==fresh-{'inc_nlink'}
 assert next(v for v in partial if v['function']=='inc_nlink')['reason']=='pointer store: destination is not writable'
 add('intermediate_READ_ONCE_refusal',3,'three_admitted;inc_nlink_remains_outside_RCU_until_volatile_load_is_recognized','scoped-functions.json.gz')
prepared=value('read-once-functions.json.gz');assert len(prepared)==4 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
controls=value('read-once-scoped-test-command.json.gz');assert controls['rc']==0
controls=dict(line.split(',')for line in controls['stdout'].splitlines());assert len(controls)==40
for name in ['void-store','atomic32-kop','atomic64-kop','void-atomic-kop','atomic-kop-terminal','volatile-field']:assert controls[name]=='1'
for name in ['pointer-store','atomic-store','volatile-store','atomic','volatile','pointer-result','unknown-call','blocking-call','unknown-kop','atomic-kop-noreturn','void-unknown-call']:assert controls[name]=='0'
add('compiler_scope_controls',40,'accept_nonblocking_integer_or_void_bodies;retain_READ_ONCE;reject_atomic_loads_volatile_stores_pointer_escapes_and_unknown_effects','read-once-scoped-test-command.json.gz')
for row in value('read-once-pipeline/compiled.json.gz'):
 name='read-once-pipeline/compile/'+str(row['id'])+'/load-driver.json.gz';driver=value(name);assert driver['rc']==0 and 'NATIVE_QUERY_RCU '+row['function']in driver['stderr'];add(row['function']+'_single_source_scope',1,'stock_RCU_acquire_and_all_return_terminal_releases',name)
readback=value('scope-readback.json.gz');assert len(readback)==4 and {v['function']for v in readback}==fresh
for row in readback:
 assert row['compiled_source_body_bytes_unchanged']is True and row['scope_inserted_in_load_wrapper']==1 and row['volatile_loads']==(1 if row['function']=='inc_nlink'else 0)
 add(row['function']+'_source_readback',row['volatile_loads'],'unchanged_compiled_source_bytes;READ_ONCE_not_folded;scope_added_by_load_driver','scope-readback.json.gz')
root='guest-callers/';check_plan(value(root+'plan.json.gz'),r/'guest-callers')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,active),(6,set()),(7,active),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and not commands[2].get('partial',False)
for function in fresh:
 v=outcomes[function];assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='33',errors='0',linked_count='3',held_count='0',directory_count='2',alias_bytes='1',link_errno='1')
add('inode_link_cases',64,'per_execution;33_checks;hardlink_counts_1_2_3_2_1_0;rename_preserves_alias;held_unlinked_bytes;directory_counts_2_3_2;directory_hardlink_EPERM;cleanup',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases;new_helpers_unobserved',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_terminal_'+phase,192,'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(771 if function in old else 0);add(function+'_actual_calls',calls,'observed_compiled_entries;zero_new_counts_mean_publication_only',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==6;add('closed_component_descriptors',6,'all_published_descriptors_closed;rollback_restores_exact_bindings',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;not_new_helper_execution',name)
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
assert value('pipeline/summary.json.gz')==dict(selected=4,compiled=4,admitted=0)
if(r/'scoped-pipeline/summary.json.gz').exists():assert value('scoped-pipeline/summary.json.gz')==dict(selected=4,compiled=4,admitted=3)
assert value('read-once-pipeline/summary.json.gz')==dict(selected=4,compiled=4,admitted=4)
source=value('read-once-pipeline/verified.json.gz');assert len(source)==4 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
serials=list(r.rglob('*.serial.gz'));assert len(serials)>=2
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
relocations=value('generated-client-relocations.json.gz');assert len(relocations)==8;relocated=sum(v['bytes']for v in relocations);add('generated_client_bytes_relocated',relocated,'finished_generated_controllers_only;byte_mode_checked_atomic_symlinks;no_raw_or_canonical_inputs_moved','generated-client-relocations.json.gz')
history=value('relocation-history.json.gz');assert len(history)==12
for item in history:
 assert item['files']==len(item['records'])and item['bytes']==sum(v['bytes']for v in item['records'])
 add('generated_client_relocation_round_'+str(item['round']),item['files'],str(item['bytes'])+'bytes;initial_free_MB='+str(item['initial_free_MB'])+';'+item['experiment']+';'+item['note'],'relocation-history.json.gz')
add('all_recorded_kvm_boots',len(serials)+2,'source_guest_plus_separate_native_compiled_pair','pipeline/verify/kvm/named-source-list.serial.gz')
add('initial_local_tool_collision',1,'repair_orchestration_fixed_before_scoped_guest;preserve_built_test_and_link_only_missing_tools','repair-initial-error.txt.gz')
add('new_published_exports',4,'original_C_inode_link_writers;ordinary_call_cost_and_benefit_unmeasured','read-once-functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
