#!/usr/bin/env python3
"""Compare a closed three-object exec migration, partial refusal and current-state retry in KVM."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression','wheel-regression'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attempts',nargs='*',type=Path,default=[]);a=p.parse_args()
 baseline=ROOT/'results/rt-binprm-prepared-abort-20261014-01';wheel=ROOT/'results/rt-wheel-prepared-abort-20261013-01'
 checks=[];results=[];programs=[];verifier=[];contexts=[];timings=[];traces=[];attempts=[];pointers=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv');wheel_streams=streams+('migrations.csv','arrivals.csv','arrival-verdict.csv','load-failures.csv','load-failure-verdict.csv','prepared-aborts.csv','prepared-abort-verdict.csv')
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 arrival_streams=streams+('migrations.csv','arrivals.csv','arrival-verdict.csv')
 load_streams=arrival_streams+('load-failures.csv','load-failure-verdict.csv')
 prepared_streams=load_streams+('prepared-aborts.csv','prepared-abort-verdict.csv')
 cohorts=((a.run,prepared_streams+('objects.csv',),None),(a.regression,prepared_streams,baseline),(a.wheel_regression,wheel_streams,wheel))
 for run,names,previous in cohorts:
  for name in names:
   assert raw(run/'compiled',name) and raw(run/'native',name)==raw(run/'compiled',name),(run,name)
   if previous:assert raw(run/'compiled',name)==raw(previous/'compiled',name),(run,name)
   check(run,name,len(rows(run/'compiled',name)),'complete native/eBPF stream'+(' and retained preceding history' if previous else ''))
  contexts.append(dict(run=run.name,**json.loads(raw(run,'context.json'))))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';verdict=rows(guest,'verdict.csv')[0];assert verdict['failures']=='0';results.append(dict(run=run.name,mode=mode,**verdict))
   data=rows(guest,'programs.csv');expected=17;assert len(data)==len({r['program_id'] for r in data})==expected and len({r['map_id'] for r in data})==(2 if run in (a.run,a.regression,a.wheel_regression) else 1);programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv')+(('layout-timings.csv','load-failure-timings.csv','prepared-abort-timings.csv') if run==a.run else ()):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   rejected_logs=list(guest.glob('rejected-*-verifier.log.gz'));assert len(rejected_logs)==8
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);diagnostic='';is_rejected=log.name.startswith('rejected-')
    if is_rejected:
     trial=int(log.name.split('-')[1]);diagnostic='R9 !read_ok' if trial%2 else 'unknown opcode ff';assert diagnostic in text,(log,text)
     if count:assert count[1]==str(trial%2)
    else:assert count
    if count:assert count[2]=='1000000'
    verifier.append(dict(run=run.name,mode=mode,program=log.name,result='rejected' if is_rejected else 'admitted',processed=count[1] if count else '',limit=count[2] if count else '',diagnostic=diagnostic,kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native BusyBox kernel activity; source component entry remains private'))
   if run==a.run:
    assert {k:int(v) for k,v in verdict.items()}==dict(loads=17,closes=17,publications=9,source_calls=208,held_calls=8,refusals=373,rollbacks=8,inverse_refusals=9,pointer_refusals=16,failures=0)
    records=rows(guest,'pointer-raw.csv');assert len(records)==8
    for r in records:
     assert r['result']=='-34' and r['pointer_present']=='1' and r['source_before']==r['source_after'] and r['target_before']==r['target_after']
     assert len(bytes.fromhex(r['source_before']))==408 and int.from_bytes(bytes.fromhex(r['source_before'])[96:104],'little')!=0
     pointers.append(dict(run=run.name,mode=mode,trial=r['trial'],result=r['result'],pointer_present=1,complete_source_unchanged=1,complete_inactive_unchanged=1,source_bytes=408,target_bytes=len(bytes.fromhex(r['target_before']))))
    check(run,'pointer-raw.csv',len(records),'per-guest complete source/inactive byte preservation; addresses retained raw')
 context=json.loads(raw(a.run,'context.json'));assert context['binprm'] and context['layout'] and context['arrivals'] and context['load_failure'] and context['prepared_abort'] and context['objects']==3
 migration=json.loads(raw(a.run,'migration.json'));assert migration['old_size']==408 and migration['new_size']==416 and migration['from']!=migration['to'] and migration['copied']==1 and migration['requires_null_pointers'] and migration['guarded_leaves']==28 and migration['inverse_requires_current_default']
 generated=raw(a.run,'generated.c');assert generated.count('return -34;')==19 and generated.count('target->state.have_execfd=source->state.have_execfd;')==2
 contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)];versions=[json.loads(r['type_versions']) for r in contracts];assert versions[0]['rt_binprm_record']==migration['from'] and versions[1]['rt_binprm_record_v2']==migration['to'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 owned=rows(a.run/'compiled','ownership.csv');data=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');cases=rows(a.run/'compiled','cases.csv');entries=rows(a.run/'compiled','entries.csv')
 assert len(owned)==len(data)==135 and len(effects)==540 and len(cases)==208 and len(entries)==416
 offsets={name:int(value) for name,value in re.findall(r'SOURCE_OFFSET_linux_binprm_(\w+) = (\d+)',raw(a.run,'binprm_types.h'))};initial=bytes.fromhex(owned[0]['owned_storage']);assert len(initial)==408 and initial[40]==37 and any(initial[152:])
 def storage(r):
  expected=bytearray(initial)
  for name in ('argmin','p','argc','envc','stack_limit'):
   struct.pack_into('<i' if name in ('argc','envc') else '<Q',expected,offsets['rlim_stack' if name=='stack_limit' else name],int(r[name]))
  if r.get('event')!='initial':struct.pack_into('<Q',expected,offsets['rlim_stack']+8,(1<<64)-1)
  assert bytes.fromhex(r['owned_storage'])==expected,r
 for r in owned:storage(r)
 before={i:0x12345678 for i in range(3)};categories={}
 for r in cases:
  storage(r);object=int(r['object']);assert r['before']==r['after']==r['variant'] and int(r['before_argmin'])==before[object]
  p,limit,argc,envc=[int(r[k]) for k in ('p','stack_limit','argc','envc')];limit=max(min(6291456,limit//4),131072);reservation=(max(argc,1)+envc)*8
  reason='negative count' if argc<0 or envc<0 else 'pointer space' if limit<=reservation else 'low stack pointer' if p<limit-reservation else 'success';wanted=-7 if reason!='success' else 0;argmin=before[object] if wanted else p-limit+reservation
  assert int(r['status'])==wanted and int(r['argmin'])==argmin;before[object]=argmin;categories[reason]=categories.get(reason,0)+1
 assert len({(r['trial'],r['iteration']) for r in cases})==208
 for trial in range(8):
  e={r['event']:r for r in data if r['trial']==str(trial)};o={r['event']:r for r in owned if r['trial']==str(trial)};active='new_storage' if trial%2 else 'old_storage';target='old_storage' if trial%2 else 'new_storage'
  assert o['held_refuses']['holder0']=='1' and o['held_refuses']['closed']=='1'
  assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
  assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
  assert e['cancel_begin'][target]==('5a'*408 if trial%2 else 'a5'*416)
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):
   r=e[event];assert bytes.fromhex(r['old_storage'])==bytes.fromhex(r['new_storage'])[8:] and r['new_reserved']=='0'
  resumed=next(r for r in cases if r['trial']==str(trial) and r['iteration']==str(3000+trial))
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):assert o[event]['owned_storage']==resumed['owned_storage']
  assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['publication_copied']['phase']=='1' and e['publication_copied']['completed']=='3'
  assert e['published']['phase']=='3' and e['published']['token']==e['publication_copied']['token'] and e['published']['selected']==o['published']['binding']==str(2*trial+3) and o['published']['closed']=='0'
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)];assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(2*trial+3) and r['cell_incarnation']==e['published']['token'] for r in selected)
  if trial%2:assert e['reverse_refused']['new_reserved']=='7' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage']
 assert owned[-1]['event']=='removed' and owned[-1]['binding']==owned[-1]['handle0']==owned[-1]['handle1']=='0'
 for i in range(0,len(entries),2):
  a0,z0=entries[i:i+2];assert a0['event']=='executing' and z0['event']=='returned' and a0['ticket']==z0['ticket'] and a0['code_version']==a0['binding'] and z0['code_version']=='0' and z0['holders']=='0'
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');old=retained_work_members(baseline,objects+('workload',));current=retained_work_members(a.run,objects+('workload',))
 for run,previous in ((a.regression,baseline),(a.wheel_regression,wheel)):
  source=retained_work_members(previous,objects+('workload',));fresh=retained_work_members(run,objects+('workload',))
  for name in objects:assert executable(source[name])==executable(fresh[name]);check(run,name,len(executable(source[name])),'unchanged preceding admitted executable')
  assert source['workload']==fresh['workload']==current['workload'];check(run,'workload',128,'unchanged BusyBox producer')
 for name in ('v1.o','v2.o'):assert executable(old[name])==executable(current[name]);check(a.run,name,len(executable(current[name])),'unchanged original Linux provider executable')
 for name in ('source-input.bc','source.bc','linux-time-native-input.bc','linux-time-native.bc'):assert gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((baseline/(name+'.gz')).read_bytes());check(a.run,name,1,'exact preceding selected source/native IR')
 for run,previous in ((a.run,baseline),(a.regression,baseline),(a.wheel_regression,wheel)):
  for name in (('generated.c','migration.json') if run==a.run else ('generated.c','migration.json','contract1.json','contract2.json')):assert raw(run,name)==raw(previous,name);check(run,name,1,'unchanged preceding generated copy or BTF contract')
 for name,path in [('binprm_objects_control.h',HERE/'binprm_objects_control.h'),('time_prepared_abort_control.h',HERE/'time_prepared_abort_control.h'),('time_load_failure_control.h',HERE/'time_load_failure_control.h'),('binprm_layout_control.h',HERE/'binprm_layout_control.h'),('run_time.py',HERE/'run_time.py'),('binprm_component.c',HERE/'binprm_component.c'),('binprm_component.h',HERE/'binprm_component.h'),('binprm_layout_types.h',HERE/'binprm_layout_types.h'),('binprm_layout_schema.c',HERE/'binprm_layout_schema.c'),('binprm_layout_storage.c',HERE/'binprm_layout_storage.c'),('binprm_control.cpp',HERE/'binprm_control.cpp'),('binprm_arrival_control.h',HERE/'binprm_arrival_control.h'),('arrival_triplet.h',ROOT/'runtime/link/compiled/arrival_triplet.h'),('arrival_triplet.c',ROOT/'runtime/link/compiled/arrival_triplet.c'),('entry_set_runtime.h',HERE/'entry_set_runtime.h'),('entry_set_runtime.c',HERE/'entry_set_runtime.c'),('typed_migration.cpp',ROOT/'tools/componentizer/migrate/typed_migration.cpp'),('write_contract.cpp',ROOT/'tools/componentizer/idioms/write_contract.cpp'),('runtime_contract.cpp',ROOT/'tools/componentizer/component_link/runtime_contract.cpp')]:assert gzip.decompress((a.run/(name+'.gz')).read_bytes())==path.read_bytes(),name
 arrivals=rows(a.run/'compiled','arrivals.csv');assert len(arrivals)==263
 assert [{k:v for k,v in r.items() if k!='object'} for r in cases if r['object']=='0']==rows(baseline/'compiled','cases.csv');check(a.run,'object-0 source cases',160,'all preceding object-0 fields retained; 48 independent additional-object calls checked separately')
 stable_events=('partial_objects_preserve_input','prepared_abort_reopens_old_entry','prepared_abort_defers_input_without_replay','fresh_candidate_keeps_aborted_input','load_retry_preserves_input','accepted_busybox_request_while_closed','duplicate_accept_preserves_input','closed_dispatch_preserves_input','deferred_scalar_input_has_no_old_layout_reference','duplicate_defer_refused','pointer_refusal_preserves_input','migration_begin_preserves_input','owned_migration_defers_dispatch','owned_writer_preserves_rejected_acceptance','copied_before_cancel','cancellation_preserves_input','copied_before_partial_publication','partial_rollback_preserves_input','copied_before_commit','publication_preserves_input','old_retirement_preserves_input')
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'arrival-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(accepted=8,deferred=16,completed=8,source_calls=8,acknowledged=8,failures=0);results.append(dict(run=a.run.name,mode=mode,**verdict))
 for trial in range(8):
  cohort=[r for r in arrivals if r['trial']==str(trial)];e={r['event']:r for r in cohort};accepted=e['accepted_busybox_request_while_closed'];pending=e['old_registered_input_pending'];fresh=e['same_busybox_input_selects_new_layout'];returned=e['accepted_source_returned_before_completion'];done=e['busybox_input_completed_once'];ack=e['busybox_request_acknowledged']
  assert int(accepted['operation'])==(trial+1)*16 and accepted['closed']=='1' and accepted['claimant']=='0' and accepted['input_state']=='1'
  for event in stable_events:
   r=e[event];assert r['input_storage']==accepted['input_storage'] and r['input_state']=='1' and r['claimant']=='0' and r['slot_holder']=='0' and r['target']==r['registration']=='0'
  assert pending['input_state']=='2' and pending['slot_holder']=='4' and pending['claimant']==pending['slot_ticket']==pending['result'] and pending['target']==pending['slot_version']==str(2*trial+1)
  assert e['pending_input_blocks_layout_switch']['input_storage']==pending['input_storage'] and e['pending_input_blocks_layout_switch']['slot_holder']=='4'
  assert fresh['input_state']=='2' and fresh['slot_holder']=='4' and fresh['claimant']==fresh['slot_ticket']==fresh['result'] and fresh['target']==fresh['slot_version']==fresh['binding']==str(2*trial+3) and int(fresh['slot_ticket'])>int(pending['slot_ticket'])
  for event in ('old_finish_preserves_new_claim','claimed_input_cannot_dispatch_again'):assert e[event]['input_storage']==fresh['input_storage']
  assert e['executing_input_cannot_defer']['slot_holder']=='1' and e['executing_input_cannot_defer']['source_calls']==str(trial)
  assert returned['input_storage']==fresh['input_storage'] and returned['slot_holder']=='1' and returned['source_calls']==str(trial+1)
  assert done['input_state']=='3' and done['slot_holder']==done['slot_version']=='0' and done['claimant']==fresh['claimant'] and done['source_calls']==str(trial+1)
  for event in ('duplicate_completion_preserves_done_input','done_input_cannot_dispatch_again','busybox_request_acknowledged'):assert e[event]['input_storage']==done['input_storage'] and e[event]['execution_storage']==done['execution_storage'] and e[event]['source_calls']==done['source_calls']
  for r in cohort:
   assert all(r[k]==accepted[k] for k in ('acceptance','operation','first','second','third'))
   packed=struct.pack('<QQQQQI4xQ',*[int(r[k]) for k in ('first','second','operation','acceptance','claimant','input_state','third')]);assert bytes.fromhex(r['input_storage'])==packed and len(packed)==56
  source=next(r for r in cases if r['iteration']==str((trial+1)*16));argc,envc=struct.unpack('<ii',struct.pack('<Q',int(accepted['third'])));assert int(source['argc'])==argc and int(source['envc'])==envc and source['p']==accepted['first'] and source['stack_limit']==accepted['second'] and source['variant']==str(((trial%2)^1)+1) and source['argmin']==done['argmin']
  m=next(r for r in data if r['trial']==str(trial) and r['event']=='published');assert fresh['registration']==m['token']
  if trial:assert e['previous_acceptance_cannot_take_current_input']['result']=='-116' and e['previous_acceptance_cannot_take_current_input']['input_storage']==accepted['input_storage']
 assert sum(r['event']=='executing' and r['slot']=='0' for r in entries)==64 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==144
 assert sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 failures=rows(a.run/'compiled','load-failures.csv');assert len(failures)==32
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'load-failure-verdict.csv')[0];assert verdict==dict(rejected_loads='8',failures='0');results.append(dict(run=a.run.name,mode=mode,**verdict))
 for trial in range(8):
  before,rejected,restored,retry=[r for r in failures if r['trial']==str(trial)]
  assert [r['event'] for r in (before,rejected,restored,retry)]==['before_rejected_load','rejected_load_preserves_old_call_and_input','exact_instruction_restored','valid_retry_loaded']
  assert rejected['result']==str(-13 if trial%2 else -22)
  assert all(r['complete_control_state']==before['complete_control_state'] for r in (rejected,restored))
  assert all(r['candidate_handle']==r['candidate_state']=='0' and r['next_handle']==before['next_handle'] for r in (before,rejected,restored))
  accepted=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='accepted_busybox_request_while_closed')
  assert all(r['binding']==str(2*trial+1) and r['closed']==r['holder']=='1' and r['input_storage']==accepted['input_storage'] and r['old_storage']==before['old_storage'] and r['new_storage']==before['new_storage'] for r in (before,rejected,restored,retry))
  assert len(bytes.fromhex(before['input_storage']))==56 and len(bytes.fromhex(before['old_storage']))==408 and len(bytes.fromhex(before['new_storage']))==416
  assert retry['candidate_handle']==retry['next_handle']==str(2*trial+2) and retry['candidate_state']=='1' and int(retry['next_handle'])==int(before['next_handle'])+1
 check(a.run,'load-failures.csv',32,'complete owner, both layouts and three-word input preserved by actual rejected loads')
 aborts=rows(a.run/'compiled','prepared-aborts.csv');assert len(aborts)==88;reuse=[]
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'prepared-abort-verdict.csv')[0];assert verdict==dict(discarded='8',reopened='8',failures='0');results.append(dict(run=a.run.name,mode=mode,**verdict))
  by_handle={int(r['handle']):r for r in rows(a.run/mode,'programs.csv')};assert set(by_handle)==set(range(1,18))
  for trial in range(8):
   discarded=by_handle[2*trial+2];fresh=by_handle[2*trial+3]
   reuse.append(dict(mode=mode,trial=trial,discarded_handle=discarded['handle'],fresh_handle=fresh['handle'],discarded_fd=discarded['fd'],fresh_fd=fresh['fd'],descriptor_reused=discarded['fd']==fresh['fd'],discarded_program=discarded['program_id'],fresh_program=fresh['program_id'],stale_handle_result=-116))
 for trial in range(8):
  old=str(2*trial+1);discarded=str(2*trial+2);fresh=str(2*trial+3)
  group=[r for r in aborts if r['trial']==str(trial)];e={r['event']:r for r in group};assert len(e)==11
  before=e['prepared_candidate_before_abort'];closed=e['candidate_closed_old_call_retained'];reopened=e['old_entry_reopened_with_active_call'];pending=e['accepted_input_reserves_reopened_old_entry'];blocked=e['both_old_holders_block_retirement'];deferred=e['aborted_pending_claim_cleared'];retry=e['discarded_handle_refuses_fresh_candidate'];published=e['delayed_abort_preserves_published_layout']
  accepted=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='accepted_busybox_request_while_closed')
  assert before['candidate_handle']==discarded and before['candidate_state']=='1' and before['holder0']=='1' and before['holder1']=='0'
  assert closed['candidate_handle']==closed['candidate_state']=='0' and closed['holder0']==closed['closed']=='1'
  assert reopened['candidate_handle']=='0' and reopened['closed']=='0' and reopened['holder0']=='1'
  assert pending['holder0']=='1' and pending['holder1']=='4' and pending['closed']=='0'
  assert blocked['holder0']=='1' and blocked['holder1']=='4' and blocked['closed']=='1' and blocked['input_storage']==pending['input_storage']
  assert deferred['holder0']=='1' and deferred['holder1']=='0' and deferred['closed']=='1' and deferred['input_storage']==accepted['input_storage']
  assert retry['candidate_handle']==fresh and retry['candidate_state']=='1' and retry['result']=='-116'
  assert published['binding']==published['candidate_handle']==fresh and published['candidate_state']=='2' and published['closed']==published['holder0']==published['holder1']=='0' and published['result']=='-116'
  assert all(r['old_handle']==old and r['discarded_handle']==discarded for r in group)
  for r in group[:-1]:
   assert r['binding']==old and r['execution0_storage']==before['execution0_storage'] and r['old_storage']==before['old_storage'] and r['new_storage']==before['new_storage']
   assert r['input_storage']==(pending['input_storage'] if r['event'] in ('accepted_input_reserves_reopened_old_entry','both_old_holders_block_retirement') else accepted['input_storage'])
  assert e['candidate_layout_refused']['result']=='-71' and e['wrong_reopen_refused']['result']==e['discarded_execution_and_release_refused']['result']=='-116'
  prepared=bytes.fromhex(pending['input_storage']);assert len(prepared)==56
  fields=struct.unpack('<QQQQQI4xQ',prepared);assert fields[:4]==tuple(int(accepted[k]) for k in ('first','second','operation','acceptance')) and fields[4]==int(pending['result']) and fields[5]==2 and fields[6]==int(accepted['third'])
  selected=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='same_busybox_input_selects_new_layout');assert int(selected['claimant'])>fields[4]
  done=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='busybox_input_completed_once');assert published['input_storage']==done['input_storage'] and done['input_state']=='3'
  completed_source=next(r for r in cases if r['trial']==str(trial) and r['iteration']==str((trial+1)*16))
  active=bytes.fromhex(published['old_storage'] if trial%2 else published['new_storage'])[0 if trial%2 else 8:]
  assert active==bytes.fromhex(completed_source['owned_storage'])
 check(a.run,'prepared-aborts.csv',88,'complete old frame, both objects and accepted three-word input preserved across withdrawal, reopen and stale commands')
 object_rows=rows(a.run/'compiled','objects.csv');assert len(object_rows)==405
 case_index={(r['trial'],r['iteration']):i for i,r in enumerate(cases)}
 early={'old_reentered','reverse_refused','reverse_aborted','reverse_input_restored','pointer_refused_and_cleared','cancel_begin','cancel_copied','cancel_aborted'}
 for r in object_rows:
  trial=int(r['trial']);event=r['event'];object=int(r['object'])
  if event=='initial':cut=-1
  elif trial==8:cut=len(cases)-1
  elif event in ('held_refuses','inverse_refused'):cut=case_index[(str(trial),'0')]
  elif event in early:cut=case_index[(str(trial),str(2000+trial))]
  elif event=='cancel_old_updated':cut=case_index[(str(trial),str(3000+trial))]
  elif event=='retired':cut=case_index[(str(trial),str(1000+trial))]
  else:cut=case_index[(str(trial),str(4100+trial*3+2))]
  previous=[c for c in cases[:cut+1] if int(c['object'])==object]
  expected=bytes.fromhex(previous[-1]['owned_storage']) if previous else initial
  assert bytes.fromhex(r['owned_storage'])==expected,(trial,event,object)
  storage(r)
  active=bytes.fromhex(r['new_storage'])[8:] if r['variant']=='2' else bytes.fromhex(r['old_storage']);assert active==expected
 for trial in range(8):
  by={(r['event'],r['object']):r for r in object_rows if r['trial']==str(trial)}
  active='new_storage' if trial%2 else 'old_storage';target='old_storage' if trial%2 else 'new_storage';poison='5a'*408 if trial%2 else 'a5'*416
  for object in range(3):
   obj=str(object);begin=by[('cancel_begin',obj)];copied=by[('cancel_copied',obj)];cancelled=by[('cancel_aborted',obj)]
   assert begin[target]==poison and begin[active]==copied[active]==cancelled[active] and copied[target]==cancelled[target]
   if object==0:assert bytes.fromhex(copied['old_storage'])==bytes.fromhex(copied['new_storage'])[8:]
   else:assert copied[target]==poison
   for event in ('failed_publication_copied','publication_copied','published'):
    snapshot=by[(event,obj)];assert bytes.fromhex(snapshot['old_storage'])==bytes.fromhex(snapshot['new_storage'])[8:] and int.from_bytes(bytes.fromhex(snapshot['new_storage'])[:8],'little')==0
  m={r['event']:r for r in data if r['trial']==str(trial)};assert m['cancel_copied']['expected']=='3' and m['cancel_copied']['completed']=='1' and m['partial_objects_refused_and_cleared']['completed']=='2' and m['partial_objects_refused_and_cleared']['phase']=='2' and m['partial_objects_refused_and_cleared']['error']=='-125' and m['published']['completed']==m['published']['expected']=='3'
 check(a.run,'objects.csv',405,'all three complete active records replay source progress; inactive partial copies/cancellation and full publication checked')
 partial_pointers=[]
 for mode in ('native','compiled'):
  pointers_raw=rows(a.run/mode,'objects-pointer-raw.csv');assert len(pointers_raw)==24
  for r in pointers_raw:
   trial=int(r['trial']);obj=int(r['object']);active='new' if trial%2 else 'old';target='old' if trial%2 else 'new';source_before=bytes.fromhex(r[active+'_before']);source_after=bytes.fromhex(r[active+'_after']);target_before=bytes.fromhex(r[target+'_before']);target_after=bytes.fromhex(r[target+'_after'])
   assert r['result']=='-34' and r['completed']=='2' and source_before==source_after
   source=source_before[8:] if trial%2 else source_before
   if obj==2:assert target_before==target_after and int.from_bytes(source[96:104],'little')!=0
   else:assert (target_after if trial%2 else target_after[8:])==source
   partial_pointers.append(dict(mode=mode,trial=trial,object=obj,result=-34,completed=2,source_unchanged=1,target_unchanged=int(target_before==target_after),source_bytes=len(source_before),target_bytes=len(target_before)))
 check(a.run,'objects-pointer-raw.csv',48,'per-guest whole sources preserved; copied targets0/1 correct and refused target2 unchanged')
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native').exists();attempts.append(dict(run=run.name,scope='host preparation; no KVM',diagnostic=next(r for r in raw(run,'failure.log').splitlines() if r.startswith('RuntimeError:'))))
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,migration=[migration],failures=failures,aborts=aborts,reuse=reuse,objects=[{k:v for k,v in r.items() if k not in ('old_storage','new_storage')} for r in object_rows],object_storage=[dict(trial=r['trial'],event=r['event'],object=r['object'],layout=layout,storage=r[layout+'_storage']) for r in object_rows for layout in ('old','new')],partial_pointers=partial_pointers,cases=cases,ownership=owned,effects=effects,entries=entries,migrations=data,held=rows(a.run/'compiled','held.csv'),contracts=contracts,pointers=pointers,arrivals=arrivals,coverage=[dict(category=k,calls=v) for k,v in categories.items()])
 if attempts:output['attempts']=attempts
 for name,data in output.items():write(HERE/('binprm-objects-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=208,objects=3,aborts_per_guest=8,arrival_observations=len(arrivals),descriptor_reuse=sum(r['descriptor_reused'] for r in reuse),categories=categories,medians_us={mode:{**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'layout-timings.csv'))/1000 for k in ('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns')},'ordinary_call_us':statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000,'rejected_load_us':statistics.median(int(r['rejected_load_ns']) for r in rows(a.run/mode,'load-failure-timings.csv'))/1000,**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'prepared-abort-timings.csv'))/1000 for k in ('discard_ns','reopen_ns')}} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
