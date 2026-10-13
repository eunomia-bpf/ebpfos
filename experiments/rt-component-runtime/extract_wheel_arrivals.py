#!/usr/bin/env python3
"""Extract BusyBox FIFO input conservation across compiled timer-wheel layout changes."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();baseline=ROOT/'results/rt-wheel-layout-20261013-03'
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv','migrations.csv','arrivals.csv','arrival-verdict.csv')
 checks=[];results=[];programs=[];verifier=[];timings=[];contexts=[];traces=[]
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for name in streams:
  assert raw(a.run/'native',name) and raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(a.run,name,len(rows(a.run/'compiled',name)),'complete native/eBPF stream')
 context=json.loads(raw(a.run,'context.json'));assert context['wheel'] and context['source_symbol']=='calc_wheel_index' and context['arrivals'] and context['layout'] and context['effects'];contexts.append(dict(run=a.run.name,**context))
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  for name in ('verdict.csv','arrival-verdict.csv'):
   result=rows(guest,name)[0];results.append(dict(run=a.run.name,mode=mode,stream=name,**result));assert result['failures']=='0'
  assert {k:int(v) for k,v in rows(guest,'verdict.csv')[0].items()}==dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=237,rollbacks=8,inverse_refusals=9,failures=0)
  assert {k:int(v) for k,v in rows(guest,'arrival-verdict.csv')[0].items()}==dict(accepted=8,deferred=8,completed=8,source_calls=8,acknowledged=8,failures=0)
  data=rows(guest,'programs.csv');assert len(data)==9 and len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==2 and all(r['functions']=='4' and int(r['slots']) in (206,208) for r in data);programs.extend(dict(run=a.run.name,mode=mode,**r) for r in data)
  for name in ('timings.csv','ordinary.csv','layout-timings.csv'):timings.extend(dict(run=a.run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
  for log in sorted(guest.glob('*verifier.log.gz')):
   count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=a.run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
  target=raw(guest,'trace-target').strip();traces.append(dict(run=a.run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='separate native kernel BusyBox activity; no component routing'))
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==160
 assert len({(r['trial'],r['iteration']) for r in cases})==160 and all(r['before']==r['after']==r['variant'] and r['bucket_expiry']==r['owned_bucket_expiry'] and r['index']==r['owned_index'] and 0<=int(r['index'])<576 for r in cases)
 assert {int(r['index'])//64 for r in cases}==set(range(9))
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
  source=next(r for r in cases if int(r['iteration'])==(trial+1)*16);assert source['variant']==str(((trial%2)^1)+1) and source['owned_bucket_expiry']==done['bucket_expiry'] and source['owned_index']==done['index']
  assert source['expires']==accepted['first'] and source['clock']==accepted['second']
 ownership=rows(a.run/'compiled','ownership.csv');migrations=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');assert len(ownership)==len(migrations)==111 and len(effects)==444
 for r in migrations:
  assert bytes.fromhex(r['old_storage'])==struct.pack('<Qq',int(r['old_bucket_expiry']),int(r['old_index'])) and bytes.fromhex(r['new_storage'])==struct.pack('<QQq',int(r['new_reserved']),int(r['new_bucket_expiry']),int(r['new_index']))
 for trial in range(8):
  e={r['event']:r for r in migrations if r['trial']==str(trial)};o={r['event']:r for r in ownership if r['trial']==str(trial)}
  assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
  active='new_storage' if trial%2 else 'old_storage';assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
  assert e['cancel_begin']['old_storage' if trial%2 else 'new_storage']==('5a'*16 if trial%2 else 'a5'*24)
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):assert e[event]['old_bucket_expiry']==e[event]['new_bucket_expiry'] and e[event]['old_index']==e[event]['new_index'] and e[event]['new_reserved']=='0'
  resumed=next(r for r in cases if r['trial']==str(trial) and int(r['iteration'])==3000+trial)
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):assert o[event]['bucket_expiry']==resumed['bucket_expiry'] and o[event]['index']==resumed['index']
  assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['published']['phase']=='3' and e['published']['error']=='0' and o['published']['binding']==str(trial+2) and o['published']['closed']=='0'
  assert next(r for r in arrivals if r['trial']==str(trial) and r['event']=='same_busybox_input_selects_new_layout')['registration']==e['published']['token']
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)];assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(trial+2) and r['cell_incarnation']==e['published']['token'] for r in selected)
  if trial%2:assert e['reverse_refused']['new_reserved']=='7' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage']
 assert ownership[-1]['binding']==ownership[-1]['handle0']==ownership[-1]['handle1']=='0'
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==320 and sum(r['event']=='executing' and r['slot']=='0' for r in entries)==64 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==96
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');final=retained_work_members(a.run,objects+('workload',));prior=retained_work_members(baseline,objects+('workload',));regression=retained_work_members(a.regression,objects+('workload',))
 for name in streams[:7]:assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name) and raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'fresh complete preceding layout native/eBPF and retained stream')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';r=rows(guest,'verdict.csv')[0];assert r['source_calls']=='160' and r['failures']=='0';results.append(dict(run=a.regression.name,mode=mode,stream='verdict.csv',**r))
 for name in objects:assert executable(regression[name])==executable(prior[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding layout executable')
 for name in objects[1:]:assert executable(final[name])==executable(prior[name]);check(a.run,name,len(executable(final[name])),'unchanged source provider/component executable')
 for name in ('generated.c','migration.json','contract1.json','contract2.json'):assert raw(a.run,name)==raw(baseline,name);check(a.run,name,1,'unchanged generated migration/BTF contract')
 assert final['workload']==prior['workload']==regression['workload'];check(a.run,'workload',128,'byte-identical BusyBox workload producer')
 key=lambda r:(r['trial'],r['iteration']);actual={key(r):r for r in cases};previous={key(r):r for r in rows(baseline/'compiled','cases.csv')};assert actual.keys()==previous.keys()
 for k,r in actual.items():
  old=previous[k];changed=1<=int(r['iteration'])<=128 and int(r['iteration'])%16==0
  assert r==old if not changed else all(v==old[f] for f,v in r.items() if f not in ('variant','before','after'))
 check(a.run,'cases.csv',160,'complete keyed source cases; exactly eight parked rows use the new version')
 # Active old state is retained through failure; both registered entries publish one epoch.
 for trial in range(8):
  old=str(trial+1);new=str(trial+2);candidate=(trial%2)^1
  o={r['event']:r for r in ownership if r['trial']==str(trial)};m={r['event']:r for r in migrations if r['trial']==str(trial)}
  assert o['held_refuses']['holder0']=='1' and o['held_refuses']['closed']=='1' and o['held_refuses']['binding']==old
  for event in ('cancel_begin','cancel_copied','cancel_aborted','partial_rollback','publication_copied'):
   assert o[event]['binding']==old and o[event]['closed']=='1' and o[event]['holder0']==o[event]['holder1']=='0'
  assert m['published']['token']==m['publication_copied']['token'] and int(m['published']['token'])%2==1
  rolled=[r for r in effects if r['trial']==str(trial) and r['event']=='partial_rollback' and r['reference']==str(candidate)]
  assert [r['record_state'] for r in rolled]==['3','0'] and all(r['cell_owner']==r['cell_target']==old and r['ledger_state']=='3' and r['applied']=='0' and r['reference_state']=='1' for r in rolled)
 assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' for r in effects if r['event']=='removed')
 for ticket in {r['ticket'] for r in entries}:
  e=[r for r in entries if r['ticket']==ticket];assert [r['event'] for r in e]==['executing','returned'] and e[0]['holders']=='1' and e[1]['holders']==e[1]['code_version']=='0' and e[0]['code_version']==e[0]['binding']
  assert all(r['slot']==e[0]['slot'] and r['binding']==r['cell_owner']==r['cell_target']==e[0]['binding'] and r['cell_incarnation']==e[0]['cell_incarnation'] for r in e)
 final=ownership[-1];assert final['state0']==final['state1']=='0' and final['closed']=='1'
 for field in ('bucket_expiry','index'):assert final[field]==next(r for r in cases if r['iteration']=='128')[field]
 context=json.loads(raw(a.regression,'context.json'));assert context['wheel'] and context['layout'] and not context['arrivals'];contexts.append(dict(run=a.regression.name,**context))
 for mode in ('native','compiled'):
  guest=a.regression/mode
  for name in ('timings.csv','ordinary.csv','layout-timings.csv'):timings.extend(dict(run=a.regression.name,mode=mode,stream=name,**r) for r in rows(guest,name))
  programs.extend(dict(run=a.regression.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
  target=raw(guest,'trace-target').strip();traces.append(dict(run=a.regression.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='separate native kernel BusyBox activity; no component routing'))
  for log in sorted(guest.glob('*verifier.log.gz')):
   count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=a.regression.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
 # The only post-run source cleanup removes an empty line at EOF. Rebuilt
 # complete controller binaries are identical to those executed in KVM.
 for run in (a.run,a.regression):
  if not (run/'control-whitespace-rebuild.gz').exists():continue
  executed=retained_work_members(run,('control',))['control']
  assert gzip.decompress((run/'control-whitespace-rebuild.gz').read_bytes())==executed
  assert raw(run,'wheel_layout_control.h').rstrip()+'\n'==raw(run,'wheel_layout_control-current.h')
  check(run,'control',len(executed),'entire rebuilt controller binary unchanged after EOF blank-line cleanup')
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=cases,ownership=ownership,migrations=migrations,effects=effects,entries=entries,arrivals=arrivals)
 for name,data in output.items():write(HERE/('wheel-arrivals-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),accepted=8,completed=8,calls_per_guest=160,medians_us={mode:{**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'layout-timings.csv'))/1000 for k in ('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns')},'ordinary_call_us':statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
