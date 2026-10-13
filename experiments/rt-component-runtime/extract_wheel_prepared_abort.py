#!/usr/bin/env python3
"""Extract compiled prepared wheel-candidate aborts with held calls and BusyBox input."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();baseline=ROOT/'results/rt-wheel-load-failure-20261013-01'
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv','migrations.csv','arrivals.csv','arrival-verdict.csv','load-failures.csv','load-failure-verdict.csv')
 checks=[];results=[];programs=[];verifier=[];timings=[];contexts=[];traces=[];reuse=[]
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for name in streams+('prepared-aborts.csv','prepared-abort-verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name) and raw(a.run/'compiled',name),name
  check(a.run,name,len(rows(a.run/'compiled',name)),'complete fresh native/eBPF stream')
 for name in streams:
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name
  check(a.regression,name,len(rows(a.regression/'compiled',name)),'complete fresh preceding failed-load native/eBPF and retained stream')
 assert raw(a.run/'compiled','cases.csv')==raw(baseline/'compiled','cases.csv');check(a.run,'cases.csv',160,'complete source inputs/results/versions unchanged through prepared abort')
 arrivals=rows(a.run/'compiled','arrivals.csv');aborts=rows(a.run/'compiled','prepared-aborts.csv');failures=rows(a.run/'compiled','load-failures.csv')
 assert len(aborts)==88 and len(failures)==32
 for trial in range(8):
  old=str(2*trial+1);discard=str(2*trial+2);fresh=str(2*trial+3)
  group=[r for r in aborts if r['trial']==str(trial)];events={r['event']:r for r in group};assert len(events)==11
  before=events['prepared_candidate_before_abort'];closed=events['candidate_closed_old_call_retained'];reopened=events['old_entry_reopened_with_active_call'];pending=events['accepted_input_reserves_reopened_old_entry'];blocked=events['both_old_holders_block_retirement'];deferred=events['aborted_pending_claim_cleared'];retry=events['discarded_handle_refuses_fresh_candidate'];published=events['delayed_abort_preserves_published_layout']
  accepted=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='accepted_busybox_request_while_closed')
  assert before['candidate_handle']==discard and before['candidate_state']=='1' and before['holder0']=='1' and before['holder1']=='0'
  assert closed['candidate_handle']==closed['candidate_state']=='0' and closed['holder0']=='1' and closed['closed']=='1'
  assert reopened['candidate_handle']=='0' and reopened['closed']=='0' and reopened['holder0']=='1'
  assert pending['holder0']=='1' and pending['holder1']=='4' and pending['closed']=='0'
  assert blocked['holder0']=='1' and blocked['holder1']=='4' and blocked['closed']=='1' and blocked['input_storage']==pending['input_storage']
  assert deferred['holder0']=='1' and deferred['holder1']=='0' and deferred['closed']=='1' and deferred['input_storage']==accepted['input_storage']
  assert retry['candidate_handle']==fresh and retry['candidate_state']=='1' and retry['result']=='-116'
  assert published['binding']==published['candidate_handle']==fresh and published['candidate_state']=='2' and published['closed']==published['holder0']==published['holder1']=='0' and published['result']=='-116'
  assert all(r['old_handle']==old and r['discarded_handle']==discard for r in group)
  for r in group[:-1]:
   assert r['binding']==old and r['execution0_storage']==before['execution0_storage'] and r['old_storage']==before['old_storage'] and r['new_storage']==before['new_storage']
   assert r['input_storage']==(pending['input_storage'] if r['event'] in ('accepted_input_reserves_reopened_old_entry','both_old_holders_block_retirement') else accepted['input_storage'])
  assert events['candidate_layout_refused']['result']=='-71' and events['wrong_reopen_refused']['result']==events['discarded_execution_and_release_refused']['result']=='-116'
  # The rejected-load sequence allocates only the first prepared candidate.
  f=[r for r in failures if r['trial']==str(trial)];assert len(f)==4 and f[1]['result']==str(-13 if trial%2 else -22)
  assert f[0]['complete_control_state']==f[1]['complete_control_state']==f[2]['complete_control_state'] and f[3]['candidate_handle']==f[3]['next_handle']==discard
  assert all(r['input_storage']==accepted['input_storage'] and r['binding']==old and r['closed']==r['holder']=='1' for r in f)
  observed={r['event']:r for r in arrivals if r['trial']==str(trial)}
  for event in ('prepared_abort_reopens_old_entry','prepared_abort_defers_input_without_replay','fresh_candidate_keeps_aborted_input','load_retry_preserves_input','publication_preserves_input','old_retirement_preserves_input'):
   assert observed[event]['input_storage']==accepted['input_storage'] and observed[event]['source_calls']==str(trial)
  for r in observed.values():
   assert r['acceptance']==accepted['acceptance'] and r['operation']==accepted['operation'] and r['first']==accepted['first'] and r['second']==accepted['second']
   assert bytes.fromhex(r['input_storage'])==struct.pack('<QQQQQI4x',int(r['first']),int(r['second']),int(r['operation']),int(r['acceptance']),int(r['claimant']),int(r['input_state']))
  selected=observed['same_busybox_input_selects_new_layout'];done=observed['busybox_input_completed_once'];assert selected['binding']==selected['target']==selected['slot_version']==fresh and selected['slot_holder']=='4' and done['input_state']=='3' and done['source_calls']==str(trial+1)
 for run in (a.run,a.regression):
  context=json.loads(raw(run,'context.json'));assert context['wheel'] and context['source_symbol']=='calc_wheel_index' and context['effects'] and context['layout'] and context['arrivals'] and context['load_failure'];assert context.get('prepared_abort',False)==(run==a.run);contexts.append(dict(run=run.name,**context))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for name in ('verdict.csv','arrival-verdict.csv','load-failure-verdict.csv')+(('prepared-abort-verdict.csv',) if run==a.run else ()):
    result=rows(guest,name)[0];assert result['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=name,**result))
   assert {k:int(v) for k,v in rows(guest,'verdict.csv')[0].items()}==dict(loads=17 if run==a.run else 9,closes=17 if run==a.run else 9,publications=9,source_calls=160,held_calls=8,refusals=333 if run==a.run else 237,rollbacks=8,inverse_refusals=9,failures=0)
   assert {k:int(v) for k,v in rows(guest,'arrival-verdict.csv')[0].items()}==dict(accepted=8,deferred=16 if run==a.run else 8,completed=8,source_calls=8,acknowledged=8,failures=0)
   assert rows(guest,'load-failure-verdict.csv')[0]['rejected_loads']=='8'
   if run==a.run:assert rows(guest,'prepared-abort-verdict.csv')[0]==dict(discarded='8',reopened='8',failures='0')
   data=rows(guest,'programs.csv');expected=17 if run==a.run else 9;assert len(data)==len({r['program_id'] for r in data})==expected and len({r['map_id'] for r in data})==2 and all(int(r['slots']) in (206,208) and r['functions']=='4' for r in data)
   assert len(list(guest.glob('component-*-verifier.log.gz')))==expected
   programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   if run==a.run:
    by_handle={int(r['handle']):r for r in data}
    for trial in range(8):
     removed=by_handle[2*trial+2];fresh=by_handle[2*trial+3];reuse.append(dict(mode=mode,trial=trial,discarded_handle=removed['handle'],fresh_handle=fresh['handle'],discarded_fd=removed['fd'],fresh_fd=fresh['fd'],descriptor_reused=removed['fd']==fresh['fd'],discarded_program=removed['program_id'],fresh_program=fresh['program_id'],stale_handle_result=-116))
   for name in ('timings.csv','ordinary.csv','layout-timings.csv','load-failure-timings.csv')+(('prepared-abort-timings.csv',) if run==a.run else ()):
    timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   assert len(list(guest.glob('rejected-*-verifier.log.gz')))==8
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert count and count[2]=='1000000';rejected=log.name.startswith('rejected-');diagnostic=''
    if rejected:
     trial=int(log.name.split('-')[1]);diagnostic='R9 !read_ok' if trial%2 else 'unknown opcode ff';assert diagnostic in text and count[1]==str(trial%2)
    verifier.append(dict(run=run.name,mode=mode,program=log.name,result='rejected' if rejected else 'admitted',processed=count[1],limit=count[2],diagnostic=diagnostic,kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel BusyBox activity; private component requests are separate'))
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');prior=retained_work_members(baseline,objects+('workload',))
 for run in (a.run,a.regression):
  files=retained_work_members(run,objects+('workload',))
  for name in objects:
   assert executable(files[name])==executable(prior[name]);check(run,name,len(executable(files[name])),'unchanged admitted runtime/source/component executable')
  for name in ('generated.c','migration.json','contract1.json','contract2.json'):
   assert raw(run,name)==raw(baseline,name);check(run,name,1,'unchanged generated migration/BTF contract')
  for name in ('source.bc','linux-time-native.bc'):
   assert gzip.decompress((run/(name+'.gz')).read_bytes())==gzip.decompress((baseline/(name+'.gz')).read_bytes());check(run,name,1,'unchanged selected original and prepared IR')
  assert files['workload']==prior['workload'];check(run,'workload',128,'byte-identical BusyBox producer')
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==160 and len({(r['trial'],r['iteration']) for r in cases})==160 and sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 assert all(r['before']==r['after']==r['variant'] and r['bucket_expiry']==r['owned_bucket_expiry'] and r['index']==r['owned_index'] and 0<=int(r['index'])<576 for r in cases) and {int(r['index'])//64 for r in cases}==set(range(9))
 owners=rows(a.run/'compiled','ownership.csv');migration=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');entries=rows(a.run/'compiled','entries.csv')
 assert len(owners)==len(migration)==111 and len(effects)==444 and len(entries)==320
 assert sum(r['event']=='executing' and r['slot']=='0' for r in entries)==64 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==96
 assert len({r['ticket'] for r in entries if r['event']=='executing'})==160
 for r in migration:
  assert bytes.fromhex(r['old_storage'])==struct.pack('<Qq',int(r['old_bucket_expiry']),int(r['old_index'])) and bytes.fromhex(r['new_storage'])==struct.pack('<QQq',int(r['new_reserved']),int(r['new_bucket_expiry']),int(r['new_index']))
 for trial in range(8):
  old=str(2*trial+1);fresh=str(2*trial+3);candidate=(trial%2)^1
  m={r['event']:r for r in migration if r['trial']==str(trial)};o={r['event']:r for r in owners if r['trial']==str(trial)}
  assert o['held_refuses']['holder0']==o['held_refuses']['closed']=='1' and o['held_refuses']['binding']==old
  active='new_storage' if trial%2 else 'old_storage';assert m['cancel_begin'][active]==m['cancel_copied'][active]==m['cancel_aborted'][active]
  assert m['cancel_begin']['old_storage' if trial%2 else 'new_storage']==('5a'*16 if trial%2 else 'a5'*24)
  assert m['cancel_begin']['phase']=='1' and m['cancel_copied']['completed']=='1' and m['cancel_aborted']['phase']=='2' and m['cancel_aborted']['error']=='-125'
  resumed=next(r for r in cases if r['trial']==str(trial) and r['iteration']==str(3000+trial))
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):
   assert o[event]['bucket_expiry']==resumed['bucket_expiry'] and o[event]['index']==resumed['index']
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):
   assert m[event]['old_bucket_expiry']==m[event]['new_bucket_expiry'] and m[event]['old_index']==m[event]['new_index'] and m[event]['new_reserved']=='0'
  assert m['partial_rollback']['phase']=='2' and m['partial_rollback']['error']=='-116' and m['published']['phase']=='3' and m['published']['selected']==o['published']['binding']==fresh and o['published']['closed']=='0'
  assert m['published']['token']==m['publication_copied']['token'] and int(m['published']['token'])%2==1
  selected=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='same_busybox_input_selects_new_layout');assert selected['registration']==m['published']['token']
  current=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str(candidate)];assert len(current)==2 and all(r['cell_owner']==r['cell_target']==fresh and r['cell_incarnation']==m['published']['token'] for r in current)
  rolled=[r for r in effects if r['trial']==str(trial) and r['event']=='partial_rollback' and r['reference']==str(candidate)];assert [r['record_state'] for r in rolled]==['3','0'] and all(r['cell_owner']==r['cell_target']==old and r['ledger_state']=='3' and r['applied']=='0' for r in rolled)
  if trial%2:assert m['reverse_refused']['new_reserved']=='7' and m['reverse_refused']['completed']=='0' and m['reverse_refused']['old_storage']==m['reverse_aborted']['old_storage'] and m['reverse_refused']['new_storage']==m['reverse_aborted']['new_storage']
 for ticket in {r['ticket'] for r in entries}:
  e=[r for r in entries if r['ticket']==ticket];assert [r['event'] for r in e]==['executing','returned'] and e[0]['holders']=='1' and e[1]['holders']==e[1]['code_version']=='0' and e[0]['code_version']==e[0]['binding']
  assert all(r['binding']==r['cell_owner']==r['cell_target']==e[0]['binding'] and r['cell_incarnation']==e[0]['cell_incarnation'] for r in e)
 assert owners[-1]['binding']==owners[-1]['handle0']==owners[-1]['handle1']==owners[-1]['state0']==owners[-1]['state1']=='0' and owners[-1]['closed']=='1'
 assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' for r in effects if r['event']=='removed')
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=rows(a.run/'compiled','cases.csv'),ownership=rows(a.run/'compiled','ownership.csv'),migrations=rows(a.run/'compiled','migrations.csv'),effects=rows(a.run/'compiled','effects.csv'),entries=rows(a.run/'compiled','entries.csv'),arrivals=arrivals,failures=failures,aborts=aborts,reuse=reuse)
 for name,data in output.items():write(HERE/('wheel-prepared-abort-'+name+'.csv'),data)
 medians={}
 for mode in ('native','compiled'):
  medians[mode]={k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')}
  for stream,key in (('prepared-abort-timings.csv','discard_ns'),('prepared-abort-timings.csv','reopen_ns'),('layout-timings.csv','publish_copy_ns'),('layout-timings.csv','closed_to_publication_ns'),('ordinary.csv','call_ns'),('load-failure-timings.csv','rejected_load_ns')):medians[mode][key]=statistics.median(int(r[key]) for r in rows(a.run/mode,stream))/1000
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=160,aborts_per_guest=8,arrival_observations=len(arrivals),descriptor_reuse=sum(r['descriptor_reused'] for r in reuse),medians_us=medians),indent=2))
if __name__=='__main__':main()
