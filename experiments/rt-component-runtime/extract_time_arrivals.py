#!/usr/bin/env python3
"""Extract BusyBox FIFO input conservation across compiled time-component layout changes."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression','counterexample'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();baseline=ROOT/'results/rt-time-layout-20261013-04'
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv','migrations.csv','arrivals.csv','arrival-verdict.csv')
 checks=[];results=[];programs=[];verifier=[];timings=[];contexts=[];traces=[]
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for name in streams:
  assert raw(a.run/'native',name) and raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(a.run,name,len(rows(a.run/'compiled',name)),'complete native/eBPF stream')
 context=json.loads(raw(a.run,'context.json'));assert context['arrivals'] and context['layout'] and context['effects'];contexts.append(dict(run=a.run.name,**context))
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  for name in ('verdict.csv','arrival-verdict.csv'):
   result=rows(guest,name)[0];results.append(dict(run=a.run.name,mode=mode,stream=name,**result));assert result['failures']=='0'
  assert {k:int(v) for k,v in rows(guest,'verdict.csv')[0].items()}==dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=237,rollbacks=8,inverse_refusals=9,failures=0)
  assert {k:int(v) for k,v in rows(guest,'arrival-verdict.csv')[0].items()}==dict(accepted=8,deferred=8,completed=8,source_calls=8,acknowledged=8,failures=0)
  data=rows(guest,'programs.csv');assert len(data)==9 and len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==2 and all(r['slots']=='141' and r['functions']=='3' for r in data);programs.extend(dict(run=a.run.name,mode=mode,**r) for r in data)
  for name in ('timings.csv','ordinary.csv','layout-timings.csv'):timings.extend(dict(run=a.run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
  for log in sorted(guest.glob('*verifier.log.gz')):
   count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=a.run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
  target=raw(guest,'trace-target').strip();traces.append(dict(run=a.run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='separate native kernel BusyBox activity; no component routing'))
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==160
 for r in cases:
  seconds=int(r['seconds'])+int(r['nanoseconds'])//1000000000;nanoseconds=int(r['nanoseconds'])%1000000000
  assert int(r['result_seconds'])==int(r['owned_seconds'])==seconds and int(r['result_nanoseconds'])==int(r['owned_nanoseconds'])==nanoseconds and r['before']==r['after']==r['variant']
 assert sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 arrivals=rows(a.run/'compiled','arrivals.csv');assert len(arrivals)==215
 stable_events=('accepted_busybox_request_while_closed','duplicate_accept_preserves_input','closed_dispatch_preserves_input','deferred_scalar_input_has_no_old_layout_reference','duplicate_defer_refused','migration_begin_preserves_input','owned_migration_defers_dispatch','owned_writer_preserves_rejected_acceptance','copied_before_cancel','cancellation_preserves_input','copied_before_partial_publication','partial_rollback_preserves_input','copied_before_commit','publication_preserves_input','old_retirement_preserves_input')
 for trial in range(8):
  cohort=[r for r in arrivals if r['trial']==str(trial)];e={r['event']:r for r in cohort};accepted=e['accepted_busybox_request_while_closed'];pending=e['old_registered_input_pending'];deferred=e['deferred_scalar_input_has_no_old_layout_reference'];fresh=e['same_busybox_input_selects_new_layout'];returned=e['accepted_source_returned_before_completion'];done=e['busybox_input_completed_once'];ack=e['busybox_request_acknowledged']
  assert int(accepted['operation'])==(trial+1)*16 and accepted['closed']=='1' and accepted['claimant']=='0' and accepted['input_state']=='1'
  for event in stable_events:
   r=e[event];assert r['input_storage']==accepted['input_storage'] and r['input_state']=='1' and r['claimant']=='0' and r['slot_holder']=='0' and r['target']==r['registration']=='0'
  assert pending['input_state']=='2' and pending['slot_holder']=='4' and pending['claimant']==pending['slot_ticket']==pending['result'] and pending['target']==pending['slot_version']==str(trial+1)
  assert e['pending_input_blocks_layout_switch']['input_storage']==pending['input_storage'] and e['pending_input_blocks_layout_switch']['slot_holder']=='4' and e['pending_input_blocks_layout_switch']['closed']=='1'
  assert deferred['input_storage']==accepted['input_storage'] and deferred['slot_version']=='0'
  assert fresh['input_state']=='2' and fresh['slot_holder']=='4' and fresh['claimant']==fresh['slot_ticket']==fresh['result'] and fresh['target']==fresh['slot_version']==fresh['binding']==str(trial+2) and int(fresh['slot_ticket'])>int(pending['slot_ticket'])
  assert e['old_finish_preserves_new_claim']['input_storage']==fresh['input_storage'] and e['claimed_input_cannot_dispatch_again']['input_storage']==fresh['input_storage']
  executing=e['executing_input_cannot_defer'];assert executing['input_state']=='2' and executing['slot_holder']=='1' and executing['source_calls']==str(trial)
  assert returned['input_storage']==fresh['input_storage'] and returned['slot_holder']=='1' and returned['source_calls']==str(trial+1)
  assert done['input_state']=='3' and done['slot_holder']==done['slot_version']=='0' and done['claimant']==fresh['claimant'] and done['source_calls']==str(trial+1)
  for event in ('duplicate_completion_preserves_done_input','done_input_cannot_dispatch_again','busybox_request_acknowledged'):assert e[event]['input_storage']==done['input_storage'] and e[event]['execution_storage']==done['execution_storage'] and e[event]['source_calls']==done['source_calls']
  assert ack['input_storage']==done['input_storage']
  for r in cohort:
   assert r['acceptance']==accepted['acceptance'] and r['operation']==accepted['operation'] and r['first']==accepted['first'] and r['second']==accepted['second']
   expected=struct.pack('<QQQQQI4x',int(r['first']),int(r['second']),int(r['operation']),int(r['acceptance']),int(r['claimant']),int(r['input_state']));assert bytes.fromhex(r['input_storage'])==expected
  if trial:assert e['previous_acceptance_cannot_take_current_input']['input_storage']==accepted['input_storage'] and e['previous_acceptance_cannot_take_current_input']['result']=='-116'
  source=next(r for r in cases if int(r['iteration'])==(trial+1)*16);assert source['variant']==str(((trial%2)^1)+1) and source['owned_seconds']==done['seconds'] and source['owned_nanoseconds']==done['nanoseconds']
  assert int(source['seconds'])==struct.unpack('<q',struct.pack('<Q',int(accepted['first'])))[0] and int(source['nanoseconds'])==struct.unpack('<q',struct.pack('<Q',int(accepted['second'])))[0]
 ownership=rows(a.run/'compiled','ownership.csv');migrations=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');assert len(ownership)==len(migrations)==111 and len(effects)==444
 for r in migrations:
  assert bytes.fromhex(r['old_storage'])==struct.pack('<qq',int(r['old_seconds']),int(r['old_nanoseconds'])) and bytes.fromhex(r['new_storage'])==struct.pack('<Qqq',int(r['new_reserved']),int(r['new_seconds']),int(r['new_nanoseconds']))
 for trial in range(8):
  e={r['event']:r for r in migrations if r['trial']==str(trial)};o={r['event']:r for r in ownership if r['trial']==str(trial)}
  assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
  active='new_storage' if trial%2 else 'old_storage';assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
  assert e['cancel_begin']['old_storage' if trial%2 else 'new_storage']==('5a'*16 if trial%2 else 'a5'*24)
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):assert e[event]['old_seconds']==e[event]['new_seconds'] and e[event]['old_nanoseconds']==e[event]['new_nanoseconds'] and e[event]['new_reserved']=='0'
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):assert int(o[event]['seconds'])==int(o['cancel_aborted']['seconds'])+1 and o[event]['nanoseconds']==o['cancel_aborted']['nanoseconds']
  assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['published']['phase']=='3' and e['published']['error']=='0' and o['published']['binding']==str(trial+2) and o['published']['closed']=='0'
  assert next(r for r in arrivals if r['trial']==str(trial) and r['event']=='same_busybox_input_selects_new_layout')['registration']==e['published']['token']
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)];assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(trial+2) and r['cell_incarnation']==e['published']['token'] for r in selected)
  if trial%2:assert e['reverse_refused']['new_reserved']=='7' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage']
 assert ownership[-1]['binding']==ownership[-1]['handle0']==ownership[-1]['handle1']=='0' and ownership[-1]['seconds']=='-99' and ownership[-1]['nanoseconds']=='999999999'
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==320 and sum(r['event']=='executing' and r['slot']=='0' for r in entries)==64 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==96
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');final=retained_work_members(a.run,objects+('workload',));prior=retained_work_members(baseline,objects+('workload',));regression=retained_work_members(a.regression,objects+('workload',));failed=retained_work_members(a.counterexample,objects+('workload',))
 for name in streams[:7]:assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name) and raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'fresh complete preceding layout native/eBPF and retained stream')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';r=rows(guest,'verdict.csv')[0];assert r['source_calls']=='160' and r['failures']=='0';results.append(dict(run=a.regression.name,mode=mode,stream='verdict.csv',**r))
 for name in objects:assert executable(regression[name])==executable(prior[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding layout executable')
 for name in objects[1:]:assert executable(final[name])==executable(prior[name]);check(a.run,name,len(executable(final[name])),'unchanged source provider/component executable')
 for name in ('generated.c','relayout.json','migration.json','contract1.json','contract2.json'):assert raw(a.run,name)==raw(baseline,name);check(a.run,name,1,'unchanged generated migration/source relayout/BTF contract')
 assert final['workload']==prior['workload']==regression['workload']==failed['workload'];check(a.run,'workload',128,'byte-identical BusyBox workload producer')
 key=lambda r:(r['trial'],r['iteration']);actual={key(r):r for r in cases};previous={key(r):r for r in rows(baseline/'compiled','cases.csv')};assert actual.keys()==previous.keys()
 for k,r in actual.items():
  old=previous[k];changed=1<=int(r['iteration'])<=128 and int(r['iteration'])%16==0
  assert r==old if not changed else all(v==old[f] for f,v in r.items() if f not in ('variant','before','after'))
 check(a.run,'cases.csv',160,'complete keyed source cases; exactly eight parked rows use the new version')
 guest=a.counterexample/'native';assert raw(guest,'control.rc').strip()=='12' and not (a.counterexample/'compiled').exists()
 assert rows(guest,'verdict.csv')[0]['failures']==rows(guest,'arrival-verdict.csv')[0]['failures']=='8' and raw(guest,'control.log').count('time close old routes again: -114 expected 0')==8
 assert raw(guest,'cases.csv')==raw(a.run/'native','cases.csv');check(a.counterexample,'cases.csv',160,'complete source sequence unchanged after removing redundant close')
 for name in objects:assert executable(failed[name])==executable(final[name]);check(a.counterexample,name,len(executable(final[name])),'runtime/source executables unchanged after controller correction')
 # Conservation is independent of the changed inventory generations/tickets.
 fields=('trial','event','result','binding','closed','operation','input_state','first','second','slot_version','slot_holder','target','source_calls','seconds','nanoseconds')
 projection=lambda run:[{k:('positive token' if k=='result' and int(r[k])>0 else r[k]) for k in fields} for r in rows(run/'native','arrivals.csv')]
 assert projection(a.counterexample)==projection(a.run);check(a.counterexample,'arrivals.csv',215,'projected semantic input history unchanged; generation, tickets and positive result tokens normalized')
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=cases,ownership=ownership,migrations=migrations,effects=effects,entries=entries,arrivals=arrivals,attempts=[dict(run=a.counterexample.name,scope='native guest only; no compiled guest',source_calls=160,accepted=8,completed=8,failures=8,reason='Controller redundantly closes already closed entry after pre-execution deferral; runtime correctly returns EALREADY. Remove the extra command; runtime policy unchanged.')])
 for name,data in output.items():write(HERE/('time-arrivals-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),accepted=8,completed=8,calls_per_guest=160,compiled_medians_us={k:statistics.median(int(r[k]) for r in rows(a.run/'compiled','timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},compiled_copy_us=statistics.median(int(r['publish_copy_ns']) for r in rows(a.run/'compiled','layout-timings.csv'))/1000),indent=2))
if __name__=='__main__':main()
