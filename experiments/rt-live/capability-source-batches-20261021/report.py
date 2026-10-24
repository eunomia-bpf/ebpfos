#!/usr/bin/env python3
"""Check nonblocking fills, capability state changes and native-entry publication."""
import argparse,csv,gzip,json,re,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-capability-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'cap_task_fix_setuid'};refused={'may_setgroups','ns_capable_setid','cap_capable','cap_capget','cap_capset'};old={'__x64_sys_getuid','__x64_sys_geteuid'}
prepared=value('scoped-functions.json.gz');assert len(prepared)==6 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 reason=v.get('reason','original_C_prepared_for_named_verification')
 if v['function']in {'may_setgroups','cap_capable','cap_capset'}:assert "extern '__SCT__tp_func_cap_capable'"in reason
 elif v['function']=='ns_capable_setid':assert "extern '_printk'"in reason
 elif v['function']=='cap_capget':assert 'unlowered x86 assembly: opcode=CALL64pcrel32'in reason
 add(v['function'],v['status'],reason,'scoped-functions.json.gz')
name='pipeline/source-providers/attempts.json.gz';attempts=value(name);assert len(attempts)==2 and all(v['rc']==0 for v in attempts)
assert {(v['function'],tuple(v['providers']))for v in attempts}=={('ns_capable_setid',('cap_capable',)),('may_setgroups',('ns_capable_setid',))}
for v in attempts:add(v['function']+'_source_join',v['rc'],'original_C_composition;later_trace_or_printing_refusal_retained',name)
name='scoped-test-command.json.gz';test=value(name);assert test['rc']==0;controls=dict(line.split(',')for line in test['stdout'].splitlines());assert len(controls)==32
assert {k for k,v in controls.items()if v=='1'}=={'read','branch','terminal','store','store-branch','store-terminal','current-task','memset','memset-zero','memset-terminal'}
for case,result in controls.items():add('scope_'+case,result,'host_compiler_control;not_kernel_execution',name)
name='scope-readback.json.gz';scope=value(name);assert scope==dict(pre_entry_input_bytes_equal=True,pipeline=dict(lock_calls=0,unlock_calls=0,memset_calls=1),**{'scoped-pipeline':dict(lock_calls=1,unlock_calls=10,memset_calls=1)})
add('same_pre_entry_input',1,'same_generated_input_bytes;fill_retained;one_acquire_ten_exit_releases_added',name)
native_cases=None
for tag,repaired in [('guest-callers',False),('guest-scoped',True)]:
 root=tag+'/';active=old|fresh if repaired else old;check_plan(value(root+'plan.json.gz'),r/tag)
 name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
 for index,wanted in [(0,old),(2,active),(6,set()),(7,active),(11,set())]:
  assert set(commands[index]['active'])==wanted;add(tag+'_command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
 assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
 outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
 writer=outcomes['cap_task_fix_setuid'];assert(writer['errno'],writer['stage'],writer['reason'],writer['applied'])==((0,'current_image_verified','linked',True)if repaired else(-95,'cold_link','execution_context',False))
 add(tag+'_writer_publication',writer['errno'],writer['stage']+':'+writer['reason'],name)
 for function in refused:
  v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
 name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
 for index,v in enumerate(cases):
  keep=index%2;assert v==dict(case=str(index),checks=str(22+keep),errors='0',keepcaps=str(keep),root_restored=str(keep),raise_errno=str(0 if keep else 1),final_effective='0',final_permitted='0',final_inheritable='0',final_raise_errno='1')
 if native_cases is None:native_cases=read(name)
 else:assert read(name)==native_cases
 add(tag+'_capability_cases',64,'32_cases_each_with_22_or_23_checks;capget_guards_and_version_error;effective_UID_drop_restore;permitted_capability_retention;keepcaps_full_UID_drop;allowed_or_denied_restore;final_cleared_sets_cannot_elevate;child_reaping',name)
 for phase in ['first','restored']:
  name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add(tag+'_console_'+phase,64,'separate_native_matching_cases',name)
  name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64;add(tag+'_process_terminal_'+phase,192,'separate_native_matching_cases',name)
 name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==active
 for function in sorted(active):
  calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==(452 if function in fresh else 771);add(tag+'_'+function+'_actual_calls',calls,'observed_compiled_entries',name)
 if repaired:
  name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=[v for v in table(name)if v['function']=='cap_task_fix_setuid'];assert collections.Counter(v['calls']for v in counts)=={'3':64,'4':64,'1':4}and all(v['pid']==v['tgid']for v in counts)
  add('writer_child_entries',448,'128_child_PIDs;64_each_execute_3_or_4_entries;four_additional_control_entries_retained',name)
 name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']=='0'for v in journal)and not any(v['step'].startswith('refused-close-')for v in journal)
 assert {(v['step'],v['result'])for v in journal if v['result']!='0'}==(set()if repaired else{('prepare-cap_task_fix_setuid-v1','-95')})
 closed=sum(v['step'].startswith('close-')for v in journal);assert closed==len(active);add(tag+'_closed_descriptors',closed,'all_owned_descriptors;no_unowned_close',name)
 name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add(tag+'_native_comparisons',7,'separate_native_matching_outputs;initial_writer_unpublished',name)
 for arm in ['native','compiled']:
  name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(tag+'_'+arm,identity,'executed_kernel_identity',name)
 matches=[]
 for path in(r/root/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  if any(v['function']=='cap_task_fix_setuid'for v in csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines())):matches.append(path)
 assert len(matches)==1;path=matches[0].with_name(matches[0].name.replace('.exports.csv.gz','.verifier.gz'));matched=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.read_bytes()).decode());assert matched and int(matched[1])==(165 if repaired else 139)
 add(tag+'_writer_named_verifier',int(matched[1]),'processed_instructions;unchanged_1000000_limit;context_check_still_required',str(path.relative_to(r)))
for phase in ['pipeline','scoped-pipeline']:assert value(phase+'/summary.json.gz')==dict(selected=6,compiled=5,admitted=1)
source=value('pipeline/verified.json.gz');assert len(source)==6 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
serials=list(r.rglob('*.serial.gz'));assert len(serials)==2
for path in serials:
 text=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in text and 'Linux (none) 7.1.8 #6 'in text;add('source_verification_boot',1,'all_recorded_source_guests',str(path.relative_to(r)))
add('all_recorded_kvm_boots',len(serials)+4,'two_source_guests_plus_initial_and_repaired_native_compiled_pairs','pipeline/verify/kvm/named-source-list.serial.gz')
add('new_published_exports',1,'original_C_credential_writer;actual_calls_witnessed;individual_call_cost_unmeasured','scoped-functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
