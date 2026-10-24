#!/usr/bin/env python3
"""Check terminal/file publication, retained compiler stops and scalar-writer RCU repair."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-pty-flag-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'hung_up_tty_compat_ioctl','tty_hung_up_p','vfs_setpos','generic_check_addressable'};missing={'pty_get_lock','pty_get_pktmode'};assembly={'pty_set_lock','pty_set_pktmode'};refused=missing|assembly;old={'__x64_sys_getuid','__x64_sys_geteuid'}
prepared=value('functions.json.gz');assert len(prepared)==8 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']in missing:assert v['reason']=='no native archive definition'
 if v['function']in assembly:assert 'opcode=CALL64pcrel32; call requires a linked scalar C register ABI'in v['reason']
 add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
tags=[v for v in ['guest-callers','guest-scoped']if(r/v).is_dir()]+['guest-current'];comparisons=0
for tag in tags:
 current=tag=='guest-current';published=fresh if current else fresh-{'vfs_setpos'};allnames=published|old;root=tag+'/'
 check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
  assert set(commands[index]['active'])==wanted;add(tag+'_command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
 for function in published:
  v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
 for function in missing:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='native_entry'and v['reason']=='missing_native_entry'
 for function in assembly:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and 'linked scalar C register ABI'in v['preparation_reason']
 if not current:
  v=outcomes['vfs_setpos'];assert not v['applied']and v['errno']==-95 and v['stage']=='cold_link'and v['reason']=='execution_context'
  add(tag+'_vfs_setpos_cold_refusal',-95,'independently_verified;not_published;existing_native_context_check',name)
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):
  assert v['case']==str(index)and[v[k]for k in ['checks','errors','lock','packet','locked_errno','get_fault','set_fault','packet_bytes','plain_bytes','position','negative_errno','hangup_errno']]==['50','0','0','0','5','14','14','5','4','4','22','5']
 add(tag+'_terminal_and_position_cases',64,'per_execution;50_checks;shared_lock_packet_flags;read_only_and_inaccessible_user_buffers;packet_header;plain_data;hangup;duplicate_file_positions;negative_seek_refusal',name)
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(tag+'_console_'+phase,len(table(name)),'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
  add(tag+'_process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
 for function in sorted(allnames):
  actual=sum(int(v['calls'])for v in counts if v['function']==function);assert actual==(771 if function in old else 0)
  add(tag+'_'+function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']=='0'for v in journal)
 errors=[(v['step'],v['result'])for v in journal if v['result']!='0'];assert errors==([]if current else[('prepare-vfs_setpos-v1','-95'),('refused-close-vfs_setpos','-9')])
 assert sum(v['step'].startswith('close-')for v in journal)==len(allnames);add(tag+'_closed_component_descriptors',len(allnames),'published_descriptors',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);comparisons+=len(diffs);add(tag+'_native_comparisons',len(diffs),'separate_native_matching_outputs',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(tag+'_'+arm,identity,'executed_kernel_identity',name)
root='guest-current/'
for function in sorted(fresh):
 matches=[]
 for path in (r/root/'compiled/session-0').glob('candidate*.verifier.gz'):
  export=path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz'));exported=list(csv.DictReader(gzip.decompress(export.read_bytes()).decode().splitlines()))if export.exists()else[]
  if any(v['function']==function for v in exported):matches.append((path,exported))
 assert len(matches)==1;path,exported=matches[0];text=gzip.decompress(path.read_bytes()).decode();matched=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert matched and int(matched[1])>0
 loads=list(csv.DictReader(gzip.decompress(path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz')).read_bytes()).decode().splitlines()))
 assert loads[-1]['load_rc']=='0'and int(loads[-1]['program_fd'])>=0 and any(v['function']==function and int(v['btf_id'])>0 for v in exported)
 add(function+'_named_verifier',int(matched[1]),'processed_instructions;admitted;unchanged_L1_1000000_limit',str(path.relative_to(r)))
source=value('state-pipeline/independent-verified.json.gz');assert len(source)==4 and {v['function']for v in source}==fresh
selection=value('state-pipeline/source-selection.json.gz');assert len(selection)==4 and {Path(v['source_c']).name for v in selection}=={'tty_io.c','read_write.c','libfs.c'}
for v in source:
 verdict=v['verdict'];assert verdict['admitted']is True and verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
 add(v['function']+'_independent_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','state-pipeline/independent-verified.json.gz')
initial=value('pipeline/summary.json.gz');assert initial==dict(selected=4,compiled=0,admitted=0)
assert not list((r/'pipeline/verify/kvm').glob('*.serial.gz'));add('flag_intake_stops',4,'host_preparation_only;no_verifier_or_execution_credit','pipeline/independent-verified.json.gz')
serials=list((r/'state-pipeline/verify/kvm').glob('*.serial.gz'));assert len(serials)==1;serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
phase='scope-current'if(r/'scope-current').exists()else'state-pipeline';name=phase+'/entry/3/component/driver.log.gz';assert 'NATIVE_QUERY_RCU vfs_setpos'in read(name);add('scalar_writer_explicit_rcu',1,'ordinary_stock_kfunc_scope;native_context_check_unchanged',name)
if(r/'scope-prepare').exists():
 name='scope-prepare/entry/3/component/driver.log.gz';assert 'component-driver-query'in read(name)and 'NATIVE_QUERY_RCU vfs_setpos'not in read(name);add('misdirected_driver_replay_retained',1,'old_driver_used;no_repair_credit_for_this_pair',name)
test=value('query-scope-test-command.json.gz');controls=list(csv.reader(test['stdout'].splitlines()));assert test['rc']==0 and len(controls)==25 and all(len(v)==2 for v in controls)
positive={'read','branch','terminal','store','store-branch','store-terminal','current-task'};assert {v[0]for v in controls if v[1]=='1'}==positive
add('host_compiler_scope_controls',25,'compiler_eligibility_only;balanced_exits;pointer_escape_atomic_volatile_unknown_calls_excluded;plain_stores_gain_no_scope','query-scope-test-command.json.gz')
add('new_published_exports',4,'independently_verified_bodies;native_context_repair;resident_UID_bindings_preserved','guest-current/compiled/session-0/commands.jsonl.gz')
add('all_recorded_kvm_boots',1+2*len(tags),'source_admission_plus_separate_native_compiled_pairs','state-pipeline/verify/kvm/named-source-list.serial.gz')
add('total_native_comparisons',comparisons,'separate_native_matching_outputs','guest-current/differential.json.gz')
if(r/'generated-client-relocations.json.gz').exists():
 moved=value('generated-client-relocations.json.gz');assert len(moved)==4 and all(v['source_is_symlink']for v in moved);add('relocated_executable_bytes',sum(v['bytes']for v in moved),'logical_bytes;four_completed_controllers;paths_content_modes_preserved','generated-client-relocations.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
