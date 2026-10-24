#!/usr/bin/env python3
"""Separate original source admission, member linking, publication refusal and native controls."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-error-sequence-source-batches-20261022-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();r=a.raw;rows=[]
def read(name):return gzip.decompress((r/name).read_bytes()).decode(errors='replace')
def value(name):return json.loads(read(name))
def table(name):return list(csv.DictReader(read(name).splitlines()))
def add(check,result,unit,name):rows.append((check,result,unit,str(r/name)))
helpers={'errseq_set','errseq_sample','errseq_check','errseq_check_and_advance'};caller='__x64_sys_syncfs';residents={'__x64_sys_getuid','__x64_sys_geteuid'};processed={'errseq_set':70,'errseq_sample':18,'errseq_check':24,'errseq_check_and_advance':24}
assert value('pipeline/summary.json.gz')==dict(selected=4,compiled=4,admitted=4)
assert value('caller-pipeline/summary.json.gz')==dict(selected=5,compiled=4,admitted=4)
for phase in ['pipeline','caller-pipeline']:
 name=phase+'/verified.json.gz';verified=value(name);assert {v['function']for v in verified if v['verdict'].get('admitted')}==helpers
 for v in verified:
  if v['function']not in helpers:continue
  d=v['verdict'];assert v['ready']and d['rc']==0 and d['global_root_verified']and d['load_verification']=='admitted'
  matched=re.search(r'processed (\d+) insns \(limit 1000000\)',d['verifier_log']);assert matched and int(matched[1])==processed[v['function']]
  add(phase+'_'+v['function']+'_source_verifier',int(matched[1]),'processed_instructions;complete_original_C_body_admitted;unchanged_1000000_limit;not_native_entry_execution',name)
prepared=value('functions.json.gz');assert len(prepared)==5 and all(v['status']=='native'for v in prepared)
for v in prepared:
 if v['function']in helpers:assert v['stage']=='emit'and v['reason']=='native-entry: no_entry_trace_site'
 else:assert v['function']==caller and v['stage']=='types'and 'unresolved indirect call in sync_filesystem'in v['reason']and 'line=56'in v['reason']and 'line=66'in v['reason']
 add(v['function']+'_preparation_refusal',v['stage'],v['reason'],'functions.json.gz')
name='caller-pipeline/source-providers/attempts.json.gz';attempts=value(name);assert any(v['function']==caller and v['providers']==['errseq_check_and_advance']and v['stage']=='source-imports'and v['rc']==0 for v in attempts)
root=next(v for v in value('caller-pipeline/verified.json.gz')if v['function']==caller);assert root['source_component_imports']==['errseq_check_and_advance']and not root['ready']and root['verdict']['own_body_verdict']=='not_compiled'
add('checked_original_C_member_join',1,'errseq_check_and_advance_joined_into_syncfs;caller_still_refuses_unresolved_filesystem_callbacks',name)
name='entry-bodies.disassembly.gz';bodies=read(name)
for function in sorted(helpers):
 body=bodies.split('<'+function+'>:',1)[1].split('\n\n',1)[0]
 instructions=[v.split(':',1)[1].strip()for v in body.splitlines()if re.match(r'^[0-9a-f]+:',v)]
 assert len(instructions)>=2 and instructions[0]=='endbr64'and instructions[1].startswith('movl')
 add(function+'_native_entry_site','unreserved','native_body_exists;ENDBR_is_followed_by_real_load;no_instruction_overwrite_attempt',name)
root='guest-errors/';check_plan(value(root+'plan.json.gz'),r/'guest-errors')
name=root+'compiled/session-0/commands.jsonl.gz';commands=[json.loads(v)for v in read(name).splitlines()];assert len(commands)==12 and all(v['errno']==0 for v in commands)
for index,wanted in [(0,residents),(2,residents),(6,set()),(7,residents),(11,set())]:assert set(commands[index]['active'])==wanted
assert commands[0]['bindings']==commands[2]['bindings']==commands[7]['bindings']
outcomes={v['function']:v for v in commands[2]['functions']};assert set(outcomes)==helpers|{caller}and commands[2]['partial']
for function,v in outcomes.items():
 assert not v['applied']and v['errno']==-2 and v['stage']=='catalog'and v['reason']=='not_verified_current_image'
 assert v['preparation_stage']==('emit'if function in helpers else'types')
add('refused_framework_offers',5,'all_remain_unpublished;resident_bindings_and_exact_rollback_preserved',name)
name=root+'native/console.csv.gz';cases=table(name);assert len(cases)==64
for index,v in enumerate(cases):assert v==dict(case=str(index),checks='30',errors='0',bytes='4096',position='17',readonly_errno='9',closed_fsync='9',closed_fdatasync='9',closed_syncfs='9',unlinked='1',first=str(index*11&255),last=str((index*11+4095*7)&255))
for phase in ['first','restored']:
 name=root+f'compiled/console-{phase}.csv.gz';assert read(name)==read(root+'native/console.csv.gz');add('file_'+phase,64,'30_checks;syncfs_fsync_fdatasync_bytes_duplicate_and_independent_positions_held_unlinked_file;no_compiled_error_sequence_execution_credit',name)
 name=root+f'compiled/maps-{phase}.csv.gz';assert read(name)==read(root+'native/maps.csv.gz');cases=table(name);assert len(cases)==192 and sum(v['kind']=='process'for v in cases)==128 and sum(v['kind']=='terminal'for v in cases)==64
 add('process_terminal_'+phase,192,'separate_native_matching_cases;resident_getters_remain_live',name)
name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name);assert {v['function']for v in counts}==residents
for function in sorted(residents):
 calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==771;add(function+'_actual_calls',calls,'only_resident_getters_observed;error_sequence_functions_were_not_published_or_observed',name)
name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name);assert all(v['transport_rc']==v['result']=='0'for v in journal)and sum(v['step'].startswith('close-')for v in journal)==2
add('closed_resident_descriptors',2,'all_owned_descriptors;source_admission_did_not_create_callable_native_entry',name)
name=root+'differential.json.gz';diffs=value(name);assert len(diffs)==7 and all(v['equal']for v in diffs);add('native_comparisons',7,'separate_native_file_process_terminal_and_credential_outputs;no_error_sequence_semantic_or_error_injection_claim',name)
for arm in ['native','compiled']:
 name=root+arm+'/version.gz';identity=read(name).strip();assert 'Linux version 7.1.8 'in identity and 'clang version 18.1.3'in identity;add(arm,identity,'executed_kernel_identity',name)
serials=list(r.rglob('*.serial.gz'));assert len(serials)==2
for path in serials:
 s=gzip.decompress(path.read_bytes()).decode(errors='replace');assert 'WK_COMPLETE'in s and 'Linux (none) 7.1.8 #6 'in s
add('all_recorded_kvm_boots',4,'two_source_verification_guests_and_separate_native_compiled_pair','.')
add('unique_original_error_sequence_bodies_admitted',4,'previous_missing_unit_records_replaced_by_real_original_C_loads;not_a_whole_image_measurement','pipeline/verified.json.gz')
add('new_published_exports',0,'native_library_entry_sites_unreserved;caller_member_join_stops_at_unresolved_callbacks;no_new_execution_or_benefit_credit','functions.json.gz')
with a.out.open('w')as stream:
 writer=csv.writer(stream,lineterminator='\n');writer.writerow(['check','value','unit','evidence']);writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
