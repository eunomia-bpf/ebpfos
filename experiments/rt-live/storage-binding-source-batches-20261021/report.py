#!/usr/bin/env python3
"""Check source identity forwarding, real storage binding and named publication."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-storage-binding-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'make_vfsuid','make_vfsgid'};refused={'anon_inode_getattr','generic_fillattr','fill_mg_cmtime'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('identity-pipeline/prepared.json.gz');assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 function=v['function'];reason=v.get('reason','original_C_prepared_for_named_admission')
 if function in {'anon_inode_getattr','generic_fillattr'}:assert "extern 'inode_query_iversion'"in reason
 elif function=='fill_mg_cmtime':assert "extern '__SCT__tp_func_fill_mg_cmtime'"in reason
 add(function,v['status'],reason,'identity-pipeline/prepared.json.gz')
name='identity-test-command.json.gz';controls=value(name);assert controls['rc']==0
cases=dict(line.split(',')for line in controls['stdout'].splitlines());assert len(cases)==18 and {k for k,v in cases.items()if v=='1'}=={'equal','ignore','middle','fanout'}
for case,result in cases.items():add('opaque_source_'+case,result,'host_analysis_control;IR_unchanged;not_kernel_execution',name)
name='pipeline/source-providers/join/2/source-imports.json.gz';frozen=value(name);assert frozen['rc']==1 and '--source-closure: error: Could not open input file'in frozen['stderr'];add('frozen_source_linker',1,'recorded_toolkit_stop',name)
name='current-pipeline/source-providers/attempts.json.gz';attempts=value(name);assert {(v['function'],v['rc'])for v in attempts}=={('generic_fillattr',0),('anon_inode_getattr',1)}
add('before_forwarding_analysis',1,'outer_source_join_refused',name)
name='current-pipeline/source-providers/join/1/source-imports.json.gz';before=value(name);assert before['rc']==1 and 'incompatible logical source prototype'in before['stderr'];add('incomplete_source_prototype',1,'observed_compiler_counterexample',name)
name='identity-pipeline/source-providers/attempts.json.gz';attempts=value(name);assert len(attempts)==2 and all(v['rc']==0 for v in attempts)
for v in attempts:add(v['function']+'_source_join',v['rc'],'original_source_graph_composed;not_admitted',name)
for index in [1,2]:
 name=f'identity-pipeline/source-providers/compile/{index}/kernel-globals.gz';records=[json.loads(line)for line in read(name).splitlines()];assert records[0]['rc']==0
 bindings={v['symbol']:v for v in records[1]['bindings']};assert records[1]['native_kernel_storage']
 for symbol in ['nop_mnt_idmap','invalid_mnt_idmap']:
  binding=bindings[symbol];assert binding['status']=='typed kernel symbol'and int(binding['storage'])>0 and int(binding['var'])>0 and not binding['storage_view']
  add('graph_'+str(index)+'_'+symbol,1,'bound_to_real_typed_kernel_storage;source_definition_in_composed_graph',name)
root='guest-callers/';check_plan(value(root+'plan.json.gz'),r/'guest-callers')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function in refused:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v==dict(case=str(index),checks='19',errors='0',uid=str(100+index),gid=str(200+index),mode='640',bytes='1',links_after_unlink='0',anonymous_type='0')
add('ownership_cases',64,'per_execution;19_checks;changed_UID_GID;fd_dup_O_PATH_path_stat;unlinked_owned_file;held_bytes;BPF_map_inode',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function+'_actual_calls',actual,'observed_compiled_entries;zero_helpers_mean_publication_only_not_executed_helper_semantics',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==4
add('closed_component_descriptors',4,'descriptors',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;helper_calls_unobserved',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(fresh):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
for phase,compiled in [('pipeline',4),('current-pipeline',4),('identity-pipeline',5)]:
 assert value(phase+'/summary.json.gz')==dict(selected=5,compiled=compiled,admitted=2)
 source=value(phase+'/verified.json.gz');assert len(source)==5 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
 for v in source:
  if v['function']in fresh:
   verdict=v['verdict'];assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
   add(phase+'_'+v['function']+'_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted',phase+'/verified.json.gz')
serials=list(r.rglob('*.serial.gz'));assert len(serials)==5
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text
 add('source_verification_boot',1,'all_recorded_verification_guests',str(path.relative_to(r)))
add('new_published_exports',2,'two_original_C_entries;resident_UID_bindings_preserved;ordinary_call_cost_unmeasured','identity-pipeline/prepared.json.gz')
add('all_recorded_kvm_boots',len(serials)+2,'all_verification_guests_plus_separate_native_compiled_pair','identity-pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
