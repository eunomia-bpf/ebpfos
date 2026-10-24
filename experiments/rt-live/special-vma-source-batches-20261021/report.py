#!/usr/bin/env python3
"""Check original-C VMA publication and actual special mapping split callbacks."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-special-vma-source-batches-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
fresh={'vma_is_stack_for_current','vma_is_special_mapping','special_mapping_split'};missing={'vm_mixed_zeropage_allowed'};indirect={'special_mapping_mremap'};refused=missing|indirect;old={'__x64_sys_getuid','__x64_sys_geteuid'};allnames=fresh|old
prepared=value('functions.json.gz');assert len(prepared)==5 and {v['function']for v in prepared if v['status']=='emitted'}==fresh
for v in prepared:
 if v['function']in missing:assert v['reason']=='no native archive definition'
 if v['function']in indirect:assert 'unresolved indirect call in special_mapping_mremap'in v['reason']and v['stage']=='types'
 add(v['function'],v['status'],v.get('reason','original_C_prepared_for_named_admission'),'functions.json.gz')
root='guest-current/';check_plan(value(root+'plan.json.gz'),r/'guest-current')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,old),(2,allnames),(6,set()),(7,allnames),(11,set())]:
 assert set(commands[index]['active'])==wanted;add('command_'+str(index)+'_'+commands[index]['op'],len(wanted),'active_bindings',name)
assert commands[2]['bindings']==commands[7]['bindings']and commands[0]['bindings']==[v for v in commands[2]['bindings']if v['function']in old]
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==fresh|refused and commands[2]['partial']is True
for function in fresh:
 v=outcomes[function];assert v['applied']is True and v['errno']==0 and v['stage']=='current_image_verified'
for function in missing:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='native_entry'and v['reason']=='missing_native_entry'
for function in indirect:
 v=outcomes[function];assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'and 'unresolved indirect call'in v['preparation_reason']
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):
 assert v['case']==str(index)and[v[k]for k in ['checks','errors','vdso_bytes','protect_errno','unmap_errno','shrink_errno','anonymous_bytes','retained_byte','stack_entries']]==['21','0','8192','22','22','22','12288',str(index+3),'1']
add('special_mapping_cases',64,'per_execution;21_checks;VDSO_partial_protect_unmap_shrink_refused;headers_and_boundaries_preserved;anonymous_splits_succeed;stack_query_readback',name)
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('console_'+phase,len(table(name)),'separate_native_matching_cases',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_and_terminal_'+phase,len(cases),'separate_native_matching_cases',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==allnames
for function in sorted(allnames):
 actual=sum(int(v['calls'])for v in counts if v['function']==function);wanted=771 if function in old else 384 if function=='special_mapping_split'else 0;assert actual==wanted
 add(function+'_actual_calls',actual,'all_observed_compiled_entry_calls;zero_is_publication_only',name)
name=root+'compiled/session-0/call-counts-pid.csv.gz';pid_counts=table(name)
for index in [4,9]:
 pid=commands[index]['pid'];actual=sum(int(v['calls'])for v in pid_counts if v['function']=='special_mapping_split'and v['pid']==v['tgid']==str(pid));assert actual==192
 add('command_'+str(index)+'_split_calls',actual,'actual_console_entries;64_cases_three_split_requests',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==5
add('closed_component_descriptors',5,'descriptors',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_matching_outputs',name)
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
summary=value('pipeline/summary.json.gz');assert summary==dict(selected=5,compiled=3,admitted=3)
source=value('pipeline/independent-verified.json.gz');assert len(source)==5 and {v['function']for v in source if v['verdict'].get('admitted')}==fresh
selection=value('pipeline/source-selection.json.gz');assert len(selection)==5 and {Path(v['source_c']).name for v in selection if 'source_c'in v}=={'util.c','mmap.c'}
for v in source:
 verdict=v['verdict']
 if v['function']in fresh:
  assert verdict['load_verification']=='admitted'and verdict['own_body_verdict']=='admitted';matched=re.search(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert matched
  add(v['function']+'_independent_source_verifier',int(matched[1]),'processed_instructions;original_configured_C;admitted','pipeline/independent-verified.json.gz')
 else:
  assert verdict.get('admitted')is not True and verdict['own_body_verdict']=='not_compiled';add(v['function']+'_source_stop',0,'host_intake_only;no_verifier_or_execution_credit','pipeline/independent-verified.json.gz')
serials=list((r/'pipeline/verify/kvm').glob('*.serial.gz'));assert len(serials)==1;serial=gzip.decompress(serials[0].read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in serial and 'Linux (none) 7.1.8 #6 'in serial
add('new_published_exports',3,'original_C_ABIs;resident_UID_bindings_preserved;two_queries_remain_cold','functions.json.gz')
add('all_recorded_kvm_boots',3,'one_source_admission_and_separate_native_compiled_pair','pipeline/verify/kvm/named-source-list.serial.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
