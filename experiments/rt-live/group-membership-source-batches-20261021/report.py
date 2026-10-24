#!/usr/bin/env python3
"""Separate source closure, group entry context and actual permission checks."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-group-membership-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'groups_search'};cold={'in_group_p','in_egroup_p'};missing={'may_setgroups'};old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==4 and {v['function']for v in prepared if v['status']=='emitted'}==fresh|cold
for v in prepared:
 if v['function']in missing:assert "extern 'ns_capable_setid'"in v['reason']
 add(v['function'],v['status'],v.get('reason','source_admitted;entry_still_requires_guest_checks'),'functions.json.gz')
attributes=value('attribute-pipeline/prepared.json.gz');assert len(attributes)==7 and {v['function']for v in attributes if v['status']=='emitted'}=={'make_vfsuid','make_vfsgid','inode_query_iversion'}
for v in attributes:
 if v['status']!='emitted':assert "extern '__SCT__tp_func_fill_mg_cmtime'"in v['reason']
 add('attribute_'+v['function'],v['status'],v.get('reason','already_covered_helper;not_new_published_name'),'attribute-pipeline/prepared.json.gz')
name='attribute-pipeline/source-providers/attempts.json.gz';attempts=value(name);assert len(attempts)>=3 and all(v['rc']==0 for v in attempts)
assert any(v['function']=='generic_fillattr'and 'inode_query_iversion'in v['providers']for v in attempts)
for v in attempts:add(v['function']+'_source_join',v['rc'],'finite_original_C_dependency_graph;trace_dependency_remains',name)
root='guest-callers/';check_plan(value(root+'plan.json.gz'),r/'guest-callers')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|cold|missing and commands[2]['partial']is True
assert outcomes['groups_search']['applied']is True and outcomes['groups_search']['stage']=='current_image_verified'and outcomes['groups_search']['errno']==0
for function in cold:
 v=outcomes[function];assert not v['applied']and v['errno']==-95 and v['stage']=='cold_link'and v['reason']=='execution_context';add(function+'_publication',v['errno'],'unchanged_execution_context_refusal;source_admission_is_insufficient',name)
v=outcomes['may_setgroups'];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v==dict(case=str(index),checks='25',errors='0',uid=str(5000+index),allowed_gid=str(1001+4*index),group_count='4',duplicate_count='2',denied_read_errno='13',denied_chown_errno='1',denied_setgroups_errno='1')
add('supplementary_group_cases',64,'per_execution;25_checks;sorted_duplicates;short_list_EINVAL_preserves_output;allowed_denied_open_access_chown;unprivileged_setgroups_setgid_refused;child_reaping_cleanup',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases;compiled_search_unobserved',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
 add(function+'_actual_calls',actual,'observed_compiled_entries;zero_search_means_publication_only',name)
name='native-group-callers.json.gz';native=value(name);assert native['rc']==0 and '<in_group_p>:'in native['stdout']and '<in_egroup_p>:'in native['stdout']
calls=sum('groups_search'in line and 'call'in line for line in native['stdout'].splitlines());assert calls==0;add('native_group_search_calls',calls,'readback_of_both_real_source_callers;binary_search_inlined;not_compiled_execution',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==3
failures={(v['step'],v['result'])for v in journal if v['result']!='0'};assert failures=={('refused-close-'+function,'-9')for function in cold}|{('prepare-'+function+'-v1','-95')for function in cold}
add('initial_invalid_descriptor_closes',2,'observed_EBADF_cleanup_bug;original_context_refusals_preserved',name);add('initial_closed_component_descriptors',3,'published_descriptors',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs;not_a_search_body_differential',name)
cleanup='guest-cleanup/';check_plan(value(cleanup+'plan.json.gz'),r/'guest-cleanup')
name=cleanup+'compiled/session-0/commands.jsonl.gz';replay=[json.loads(v)for v in read(name).splitlines()];assert len(replay)==12 and all(v['errno']==0 for v in replay)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:assert set(replay[index]['active'])==wanted
assert replay[2]['bindings']==replay[7]['bindings']and replay[0]['bindings']==[v for v in replay[2]['bindings']if v['function']in old]
assert {(v['function'],v['stage'],v['errno'],v['applied'])for v in replay[2]['functions']}=={(v['function'],v['stage'],v['errno'],v['applied'])for v in commands[2]['functions']}
name=cleanup+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==3
assert not any(v['step'].startswith('refused-close-')for v in journal)
assert {(v['step'],v['result'])for v in journal if v['result']!='0'}=={('prepare-'+function+'-v1','-95')for function in cold}
add('repaired_invalid_descriptor_closes',0,'no_close_requested_for_unowned_descriptor;context_refusals_unchanged',name);add('repaired_closed_component_descriptors',3,'all_published_descriptors_closed',name)
for phase in ['first','restored']:
 for kind in ['console','maps']:
  name=cleanup+f'compiled/{kind}-{phase}.csv.gz';assert read(name)==read(cleanup+f'native/{kind}.csv.gz')==read(root+f'native/{kind}.csv.gz');add('repaired_'+kind+'_'+phase,len(table(name)),'separate_native_matching_cases',name)
name=cleanup+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0);add('repaired_'+function+'_actual_calls',actual,'observed_compiled_entries;search_remains_unobserved',name)
name=cleanup+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('repaired_native_comparisons',7,'separate_native_matching_outputs',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
for function in sorted(fresh|cold):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.read_bytes()).decode());assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;load_admitted;publication_requires_context;unchanged_1000000_limit',str(path.relative_to(r)))
for phase,selected,compiled,admitted in [('attribute-pipeline',7,7,{'make_vfsuid','make_vfsgid','inode_query_iversion'}),('group-pipeline',4,4,fresh|cold)]:
 assert value(phase+'/summary.json.gz')==dict(selected=selected,compiled=compiled,admitted=len(admitted))
 source=value(phase+'/verified.json.gz');assert len(source)==selected and {v['function']for v in source if v['verdict'].get('admitted')}==admitted
 for v in source:
  if v['function']in admitted:
   verdict=v['verdict'];assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
   add(phase+'_'+v['function']+'_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted',phase+'/verified.json.gz')
serials=list(r.rglob('*.serial.gz'));assert len(serials)==3
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_verification_guests',str(path.relative_to(r)))
relocations=value('generated-client-relocations.json.gz');assert len(relocations)==8 and sum(v['bytes']for v in relocations)==57605696;add('generated_client_bytes_relocated',sum(v['bytes']for v in relocations),'finished_generated_controllers_only;byte_mode_checked_atomic_symlinks;no_raw_or_canonical_inputs_moved','generated-client-relocations.json.gz')
add('new_published_exports',1,'groups_search;ordinary_call_cost_and_benefit_unmeasured','functions.json.gz')
add('all_recorded_kvm_boots',len(serials)+4,'all_verification_guests_plus_two_separate_native_compiled_pairs','attribute-pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
