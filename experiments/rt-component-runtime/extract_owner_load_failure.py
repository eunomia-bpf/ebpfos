#!/usr/bin/env python3
"""Check verifier load refusal while old owner calls and child input remain live."""
import argparse,gzip,hashlib,json,re,statistics
from pathlib import Path
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable
from run_minmax import ROOT,HERE,retained_work_members

from extract_owner_handover import BASE,OWNER
from extract_owner_abort import ABORT
LOAD=('owner-load-failure.csv','owner-load-failure-verdict.csv','owner-load-failure-child.csv')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-owner-abort-20261013-02'
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[];attempts=[]
 for run in (a.run,a.regression):
  streams=BASE+OWNER+ABORT+LOAD if run==a.run else BASE+OWNER+ABORT;context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','parking-owner-programs.csv','owner-handover-programs.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','owner-abort-timings.csv','owner-load-failure-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for log in sorted(guest.glob('*.log.gz')):
    if 'verifier' not in log.name and not re.match(r'runtime-\d+-\d+.log.gz$',log.name):continue
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    if count:assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();counts={}
   for line in raw(guest,'workload.trace').splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count) for task,count in sorted(counts.items()))
   inputs=rows(guest,'registered-input-verdict.csv')[0];assert inputs['accepted']==inputs['completed']=='153' and inputs['source_calls']=='354'
   cases=rows(guest,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==354
   reply=rows(guest,'owner-reply-verdict.csv')[0];assert {k:int(v) for k,v in reply.items()}==dict(trials=16,correct_tickets=16,lost_tickets=0,occupied_refusals=16,pending_drains=16,cleaned_preludes=16,source_calls=354,failures=0)
  assert context['compiler']==json.loads(raw(baseline,'context.json'))['compiler'] and context['image_sha256']==json.loads(raw(baseline,'context.json'))['image_sha256']
  selected=retained_work_members(run,('v1.o','v2.o'));old=retained_work_members(baseline,('v1.o','v2.o'))
  for v in (1,2):
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original Linux provider'))
   for entry in ('runtime','parking'):contracts.append(dict(run=run.name,entry=entry,version=v,**json.loads(raw(run,f'{entry}-contract{v}.json'))))
 for stream in BASE+OWNER+ABORT:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding owner replacement protocol changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding owner replacement stream',verdict='pass'))
 for stream in BASE:
  assert raw(a.run/'compiled',stream)==raw(a.regression/'compiled',stream),(stream,'child source state changed through owner abort')
  checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='unchanged complete child/source stream through owner abort',verdict='pass'))
 for stream in ABORT+('owner-handover-verdict.csv','owner-handover-frames.csv','owner-handover-child.csv'):
  assert raw(a.run/'compiled',stream)==raw(a.regression/'compiled',stream),(stream,'loading failure changed a completed ownership history')
  checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='unchanged complete ownership stream through verifier refusal',verdict='pass'))
 names=('manager1.o','manager2.o','parking1.o','parking2.o','owner1.o','owner2.o','runtime-owner.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]);checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections',verdict='pass'))
 primary=retained_work_members(a.run,names)
 for name in names:
  assert executable(primary[name])==executable(new[name]);checks.append(dict(run=a.run.name,stream=name,rows=len(executable(primary[name])),comparison='unchanged child executable sections through owner replacement',verdict='pass'))
 owner_contracts=[json.loads(raw(a.run,f'owner-contract{v}.json')) for v in (1,2)]
 for v,contract in enumerate(owner_contracts,1):contracts.append(dict(run=a.run.name,entry='owner',version=v,**contract))
 assert all(owner_contracts[0][k]==owner_contracts[1][k] for k in ('symbol','prototype_hash','layouts_hash','type_versions'))
 controls=rows(a.run/'compiled','owner-handover.csv');frames=rows(a.run/'compiled','owner-handover-frames.csv');children=rows(a.run/'compiled','owner-handover-child.csv')
 assert len(children)==32 and all(r['before']==r['after']==r['variant'] for r in frames)
 for trial in range(8):
  e={r['event']:r for r in controls if r['trial']==str(trial)};old_variant=str(1+trial%2);new_variant=str(1+(trial+1)%2)
  held=e['held_owner_code_refuses'];pending=e['new_owner_code_pending'];closed=e['old_owner_code_closed']
  assert held['current']==old_variant and held['binding']==str(2*trial+1) and held['closed']=='1' and held['holder0']=='1' and held['holder1']=='0'
  assert pending['current']==closed['current']==new_variant and pending['binding']==closed['binding']==str(2*trial+3) and pending['holder1']=='4' and closed['holder0']==closed['holder1']=='0'
  c={r['event']:r for r in children if r['trial']==str(trial)};assert len(c)==4
  for before,after in (('old_owner_before_abort','old_owner_reopened'),('old_owner_returned','new_owner_bound')):
   first=c[before];second=c[after];assert first['owner_version']==old_variant and second['owner_version']==(old_variant if before=='old_owner_before_abort' else new_variant)
   assert first['holder']==second['holder']=='4' and int(first['ticket'])>0
   assert all(first[k]==second[k] for k in ('child_version','holder','ticket','complete_control_state'))
 held_frames=[r for r in frames if r['event']=='held_reply'];second_frames=[r for r in frames if r['event']=='second_reply'];assert len(held_frames)==len(second_frames)==8
 for trial,(first,second) in enumerate(zip(held_frames,second_frames)):
  assert first['variant']==second['variant']==str(1+trial%2) and int(first['result'])>0 and second['result']=='-16'
  ticket=next(r['ticket'] for r in children if r['trial']==str(trial));assert first['result']==ticket
 assert controls[-1]['event']=='all_owner_code_closed' and controls[-1]['binding']=='0' and controls[-1]['holder0']==controls[-1]['holder1']=='0'
 for mode in ('native','compiled'):
  guest=a.run/mode;verdict=rows(guest,'owner-handover-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(loads=17,closes=17,publications=9,held_calls=8,refusals=128,frames=len(frames),failures=0)
  programs=rows(guest,'owner-handover-programs.csv');assert len(programs)==17 and len({r['program_id'] for r in programs})==17 and len({r['state_map_id'] for r in programs})==1
  logs=list(guest.glob('owner-code-*-verifier.log.gz'));assert len(logs)==17
  for program in programs:
   log=guest/('owner-code-'+program['trial']+'-'+str(int(program['variant'])-1)+'-'+program['handle']+'-verifier.log.gz');assert log.exists() and re.search(r'processed \d+ insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode())
 aborts=rows(a.run/'compiled','owner-abort.csv');parked=rows(a.run/'compiled','owner-abort-child.csv');assert len(aborts)==72 and len(parked)==48
 for trial in range(8):
  e={r['event']:r for r in aborts if r['trial']==str(trial)};assert len(e)==9
  for event,error in (('candidate_type_refused',-71),('candidate_publication_refused',-71),('wrong_abort_version_refused',-116),('discarded_handle_refused',-116),('duplicate_abort_refused',-114),('late_abort_after_publication_refused',-116)):
   assert e[event]['result']==str(error)
  for event in ('candidate_type_refused','candidate_publication_refused','wrong_abort_version_refused','unpublished_candidate_closed','discarded_handle_refused','old_owner_reopened_with_active_call','duplicate_abort_refused','resumed_old_owner_reclosed'):
   r=e[event];assert r['holder0']=='1' and r['holder1']=='0' and r['binding']==str(2*trial+1)
  for event in ('old_owner_reopened_with_active_call','duplicate_abort_refused'):assert e[event]['closed']=='0'
  for event in ('candidate_type_refused','candidate_publication_refused','wrong_abort_version_refused','unpublished_candidate_closed','discarded_handle_refused','resumed_old_owner_reclosed'):assert e[event]['closed']=='1'
  assert e['candidate_type_refused']['candidate_state']=='1' and e['candidate_type_refused']['candidate_handle']==str(2*trial+2)
  for event in ('unpublished_candidate_closed','discarded_handle_refused','old_owner_reopened_with_active_call','duplicate_abort_refused','resumed_old_owner_reclosed'):assert e[event]['candidate_state']==e[event]['candidate_handle']=='0'
  late=e['late_abort_after_publication_refused'];assert late['binding']==str(2*trial+3) and late['closed']==late['holder0']==late['holder1']=='0'
  c=[r for r in parked if r['trial']==str(trial)];assert len(c)==6 and len({r['ticket'] for r in c})==1 and int(c[0]['ticket'])>0
  assert all(r['holder']=='4' and r['code_version']==r['binding'] for r in c[:-1]);assert c[-1]['event']=='saved_ticket_completed_after_abort' and c[-1]['holder']==c[-1]['code_version']=='0'
  assert all(c[0][k]==r[k] for r in c for k in ('ticket','binding','incarnation','input0','input1','complete_mm_storage'))
 reentries=[r for r in frames if r['event']=='abort_reentry'];assert len(reentries)==8
 assert all(r['variant']==str(1+trial%2) and r['operation']=='4' and r['result']=='-16' for trial,r in enumerate(reentries))
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'owner-abort-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(aborted_candidates=8,old_owner_reentries=8,failures=0)
 failures=rows(a.run/'compiled','owner-load-failure.csv');failure_children=rows(a.run/'compiled','owner-load-failure-child.csv');assert len(failures)==len(failure_children)==24
 for trial in range(8):
  e={r['event']:r for r in failures if r['trial']==str(trial)};assert len(e)==3
  before=e['before_rejected_load'];rejected=e['rejected_load_preserves_old_owner'];retry=e['valid_retry_prepared']
  assert before['result']==retry['result']=='0' and rejected['result']==('-13' if trial%2 else '-22')
  assert before['complete_control_state']==rejected['complete_control_state']
  assert all(r['holder']=='1' and r['closed']=='1' and r['binding']==str(2*trial+1) and r['current']==str(1+trial%2) for r in e.values())
  assert before['next_handle']==rejected['next_handle']==str(2*trial+2) and before['candidate_handle']==rejected['candidate_handle']=='0' and before['candidate_state']==rejected['candidate_state']=='0'
  assert retry['next_handle']==retry['candidate_handle']==str(2*trial+3) and retry['candidate_state']=='1'
  c=[r for r in failure_children if r['trial']==str(trial)];assert len(c)==3 and all(r['holder']=='4' and int(r['ticket'])>0 for r in c)
  assert all(c[0][k]==r[k] for r in c for k in ('ticket','generation','binding','holder','code_version','incarnation','input0','input1','complete_mm_storage'))
 for mode in ('native','compiled'):
  guest=a.run/mode;verdict=rows(guest,'owner-load-failure-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(rejected_loads=8,successful_loads=17,closes=17,publications=9,failures=0)
  rejected_logs=list(guest.glob('owner-rejected-*-verifier.log.gz'));assert len(rejected_logs)==8
  for log in rejected_logs:
   message=gzip.decompress(log.read_bytes()).decode();trial=int(log.name.split('-')[2]);assert message and ('R9 !read_ok' in message if trial%2 else 'unknown opcode ff' in message)
   attempts.append(dict(run=a.run.name,mode=mode,trial=log.name.split('-')[2],load_result=-13 if trial%2 else -22,published=False,executed=False,stage='instruction analysis' if trial%2 else 'opcode validation',processed=int(re.search(r'processed (\d+) insns',message)[1]),limit=1000000,diagnostic='R9 !read_ok' if trial%2 else 'unknown opcode ff'))
 for attempt in a.attempts:
  for mode in ('native','compiled'):
   guest=attempt/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   logs=list(guest.glob('owner-rejected-*-verifier.log.gz'));assert len(logs)==8 and all('unknown opcode ff' in gzip.decompress(log.read_bytes()).decode() for log in logs)
   attempts.append(dict(run=attempt.name,mode=mode,control_rc=0,workload_rc=0,early_refusals=8,body_refusals=0,outcome='first pair passes; all refusal cases stop before instruction analysis'))
  for stream in BASE+OWNER+ABORT:
   assert raw(attempt/'compiled',stream)==raw(a.run/'compiled',stream),(stream,'later verifier refusal changed completed history')
   checks.append(dict(run=attempt.name,stream=stream,rows=len(rows(attempt/'compiled',stream)),comparison='unchanged complete first/final ownership and source history',verdict='pass'))
 collections=dict(loads=failures,load_children=failure_children,aborts=aborts,parked=parked,context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,controls=controls,frames=frames,children=children,attempts=attempts)
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('parking-owner','parking-owner.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('owner-load-failure-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),controls=len(controls),frames=len(frames),child_states=len(children),abort_states=len(aborts),parked_states=len(parked),load_states=len(failures),load_child_states=len(failure_children),accepted=153,source_calls=354,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('runtime-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','owner-abort-timings.csv','owner-load-failure-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('owner','trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
