#!/usr/bin/env python3
"""Check bounded inode and file-position source batches, publication and real callers."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-inode-position-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'__inode_add_bytes','__inode_sub_bytes','file_seek_cur_needs_f_lock'};refused={'generic_file_llseek_size','fixed_size_llseek','no_seek_end_llseek'};old={'__x64_sys_getuid','__x64_sys_geteuid'}
prepared=value('functions.json.gz');assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']in refused:assert "extern '_raw_spin_lock'"in v['reason']
 add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
comparisons=0
tags=(['guest-original']if(r/'guest-original').is_dir()else[])+['guest-current']
for tag in tags:
 published=fresh if tag=='guest-current'else fresh-{'file_seek_cur_needs_f_lock'};allnames=published|old;root=tag+'/'
 check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
  assert set(commands[index]['active'])==wanted;add(tag+'_command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==published|refused and commands[2]['partial']is True
 for function in published:
  v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
 for function in refused:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
  assert ("extern '_raw_spin_lock'"in v['preparation_reason'])if tag=='guest-current'else('failed to find BTF for extern'in v['preparation_reason'])
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):
  assert v['case']==str(index)and[v[k]for k in ['checks','errors','written_blocks','shrunk_blocks','empty_blocks','bytes','shared_position','independent_position','negative_errno','tail','unlinked']]==['38','0','16','16','0','1024','1024','4096','22',str(index*13&255),'0']
 add(tag+'_inode_accounting_and_position_cases',64,'per_execution;38_checks;duplicate_and_independent_positions;negative_seek_unchanged;shrink_grow_zero_tail;512_byte_accounting_edges;unlinked_open_inode',''+name)
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(tag+'_console_'+phase,len(table(name)),'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
  add(tag+'_process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
 for function in sorted(allnames):
  actual=sum(int(v['calls'])for v in counts if v['function']==function)
  if function in old:assert actual==771
  else:assert actual==0
  add(tag+'_'+function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==len(allnames)
 add(tag+'_closed_component_descriptors',len(allnames),'descriptors',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);comparisons+=len(diffs);add(tag+'_native_comparisons',7,'separate_native_matching_outputs',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(tag+'_'+arm,identity,'executed_kernel_identity',name)
root='guest-current/'
for function in sorted(fresh):
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
for phase,selected,admitted in [('pipeline',5,2),('current-closure-pipeline',6,3)]:
 summary=value(phase+'/summary.json.gz');assert summary==dict(selected=selected,compiled=selected,admitted=admitted)
 source=value(phase+'/independent-verified.json.gz');assert len(source)==selected
 assert {v['function']for v in source if v['verdict']['admitted']}==(fresh if admitted==3 else fresh-{'file_seek_cur_needs_f_lock'})
 for v in source:
  verdict=v['verdict'];accepted=verdict['admitted']
  if accepted:
   assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
   add(phase+'_'+v['function']+'_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted',phase+'/independent-verified.json.gz')
  else:add(phase+'_'+v['function']+'_source_refusal',0,'not_admitted;unresolved_compiled_dependency',phase+'/independent-verified.json.gz')
 serials=list((r/phase/'verify/kvm').glob('*.serial.gz'));assert len(serials)==1;serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
selection=value('current-closure-pipeline/source-selection.json.gz');assert len(selection)==6 and {Path(v['source_c']).name for v in selection}=={'stat.c','read_write.c','file.c'}
if(r/'closure-pipeline').exists():
 closed=value('closure-pipeline/summary.json.gz');assert closed==dict(selected=6,compiled=0,admitted=0)
 assert not list((r/'closure-pipeline/verify/kvm').glob('*.serial.gz'))
 for v in value('closure-pipeline/prepared.json.gz'):assert "Unknown command line argument '--direct-call-closure'"in v['reason']
 add('frozen_extractor_closure_stops',6,'host_only;no_verification_credit;current_extractor_rebuilt','closure-pipeline/prepared.json.gz')
assert value('units-build-command.json.gz')['rc']==0
if(r/'units-missing-header-command.json.gz').exists():assert value('units-missing-header-command.json.gz')['rc']!=0
native=value('native-seek-callers-command.json.gz');assert native['rc']==0
text=native['stdout'];assert '<shmem_file_llseek>:'in text and '<file_seek_cur_needs_f_lock>:'in text
body=text.split('<generic_file_llseek_size>:',1)[1].split('<file_seek_cur_needs_f_lock>:',1)[0]
assert '<file_seek_cur_needs_f_lock>'not in body and '<_raw_spin_lock>'in body and 'testb'in body and 'cmpq'in body
add('observed_seek_caller_has_folded_predicate',1,'selected_native_generic_seek_body_tests_file_fields_directly;separate_predicate_entry_not_called;no_execution_or_benefit_credit','native-seek-callers-command.json.gz')
add('new_published_exports',3,'real_original_C_bodies;UID_bindings_preserved;all_three_new_entries_remain_cold','guest-current/compiled/session-0/commands.jsonl.gz')
serials=list(r.rglob('*.serial.gz'));assert len(serials)==3
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text
 add('source_verification_boot',1,'includes_composed_provider_attempts',str(path.relative_to(r)))
add('all_recorded_kvm_boots',len(serials)+2*len(tags),'all_source_and_provider_verifications_plus_separate_native_compiled_pairs','current-closure-pipeline/verify/kvm/named-source-list.serial.gz')
add('total_native_comparisons',comparisons,'separate_native_matching_outputs','guest-current/differential.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
