#!/usr/bin/env python3
"""Check source closure and publication without giving cold code execution credit."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-robust-state-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'file_ra_state_init'};resident={'__x64_sys_getuid','__x64_sys_geteuid'};active=fresh|resident;refused={'__x64_sys_set_robust_list','__x64_sys_get_robust_list','inode_to_bdi'}
prepared=value('functions.json.gz');assert len(prepared)==4 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
assert value('pipeline/summary.json.gz')==dict(selected=2,compiled=1,admitted=0)
assert value('ra-pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=1)
for v in prepared:
 if v['function']=='__x64_sys_set_robust_list':assert v['stage']=='admission'and v['reason']=='pointer store: stored value is not a BTF pointer'
 elif v['function']=='__x64_sys_get_robust_list':assert v['stage']=='assembly-requirements'and 'CALL64pcrel32'in v['reason']and 'linked scalar C register ABI'in v['reason']
 elif v['function']=='inode_to_bdi':assert v['stage']=='admission'and v['reason']=='At subprogram exit the register R0 is not a scalar value (ptr_)'
 add(v['function']+'_preparation',v['status'],v.get('reason','original_C_prepared_for_named_verification'),'functions.json.gz')
first=value('ra-pipeline/independent-verified.json.gz');v=next(v for v in first if v['function']=='file_ra_state_init');assert not v['verdict']['admitted']and v['verdict']['verifier_class']=='unresolved_symbol'and 'inode_to_bdi'in v['verdict']['verifier_message']
attempts=value('ra-pipeline/source-providers/attempts.json.gz');assert any(v['function']=='file_ra_state_init'and v['providers']==['inode_to_bdi']and v['rc']==0 for v in attempts)
source=value('ra-pipeline/verified.json.gz');assert {v['function']for v in source if v['verdict'].get('admitted')}==fresh
add('source_provider_join',1,'original_backing_device_provider_closes_initializer;standalone_pointer_result_still_refuses','ra-pipeline/source-providers/attempts.json.gz')
root='guest-files/';check_plan(value(root+'plan.json.gz'),r/'guest-files')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,resident),(2,active),(6,set()),(7,active),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in resident]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']
v=outcomes['file_ra_state_init'];assert v['applied']and v['errno']==0 and v['stage']=='current_image_verified'
for function in refused:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
 assert v['preparation_stage']==('assembly-requirements'if function=='__x64_sys_get_robust_list'else'admission')
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='28',errors='0',independent_positions='1',shared_mapping='1',fork_readback='1',held_unlinked_bytes='1')
add('file_cases',64,'per_execution;28_checks;independent_positions;positional_reads;negative_seek;shared_mapping_visibility;fork_reopen;held_unlinked_bytes;no_readahead_field_value_observation',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,64,'separate_native_matching_cases;initializer_execution_not_established',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add('process_terminal_'+phase,192,'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
for function in sorted(active):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(771 if function in resident else 0);add(function+'_actual_calls',calls,'observed_compiled_entries;initializer_publication_only;no_execution_or_benefit_credit',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==3;add('closed_component_descriptors',3,'all_published_descriptors_closed;rollback_restores_exact_bindings',name)
for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
 exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
 if any(v['function']=='file_ra_state_init'for v in exports):break
else:raise AssertionError('initializer export missing')
assert any(v['function']=='file_ra_state_init'and int(v['btf_id'])>0 for v in exports)
log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert matched
loads=table(str(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz')).relative_to(r)));assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0
add('file_ra_state_init_named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit;new_admission_and_publication_only',str(log.relative_to(r)))
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;no_initializer_execution_or_readahead_policy_result',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
serials=list(r.rglob('*.serial.gz'));assert len(serials)==3
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
body=read('open-callers.disassembly.gz').split('<do_dentry_open>:',1)[1].split('\n\n',1)[0];assert not any('call'in v and '<file_ra_state_init>'in v for v in body.splitlines());add('native_open_initializer_calls',0,'selected_native_do_dentry_open_body_has_no_out_of_line_initializer_call','open-callers.disassembly.gz')
add('all_recorded_kvm_boots',len(serials)+2,'three_source_guests_and_separate_native_compiled_pair','.')
add('new_published_exports',1,'original_C_initializer;zero_actual_entries;ordinary_call_cost_and_benefit_unmeasured','functions.json.gz')
if (r/'delivery-staging-audit.json.gz').exists():
 audit=value('delivery-staging-audit.json.gz')
 assert not audit['index_written']and not audit['working_files_changed']
 add('delivery_shared_file_patches',len(audit['records']),'delivery_diagnostic_only;explicit_per_step_patches_replace_whole_file_staging;no_new_KVM_execution','delivery-staging-audit.json.gz')
 add('delivery_affected_steps',len({v['step']for v in audit['records']}),'queued_verified_steps_with_reviewed_shared_file_patches','delivery-staging-audit.json.gz')
 for entry in audit['records']:
  add('delivery_step_'+str(entry['step'])+'_'+entry['path'],entry['added']+entry['removed'],'changed_lines;'+entry['staging']+';'+entry['name'],'delivery-staging-audit.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
