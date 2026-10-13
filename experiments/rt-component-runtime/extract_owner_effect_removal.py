#!/usr/bin/env python3
"""Check refused owner inverses, old-version re-entry and removal retry in KVM."""
import argparse,gzip,hashlib,json,re,statistics
from pathlib import Path
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable
from run_minmax import ROOT,HERE,retained_work_members

from extract_owner_handover import BASE,OWNER
EFFECTS=('owner-effects.csv','owner-effect-verdict.csv')
REMOVAL=('owner-effect-removal.csv','owner-effect-removal-verdict.csv','owner-effect-removal-child.csv')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-owner-effects-20261013-01'
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[];attempts=[]
 for run in (a.run,a.regression):
  streams=BASE+OWNER+EFFECTS+(REMOVAL if run==a.run else ());context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','parking-owner-programs.csv','owner-handover-programs.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','owner-effect-removal-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
 for stream in BASE+OWNER+EFFECTS:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding owner replacement protocol changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding owner replacement stream',verdict='pass'))
 for stream in BASE+('owner-handover-child.csv',):
  assert raw(a.run/'compiled',stream)==raw(a.regression/'compiled',stream),(stream,'source state changed through refused owner removal')
  checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='unchanged complete source and input stream through refused owner removal',verdict='pass'))
 names=('manager1.o','manager2.o','parking1.o','parking2.o','owner1.o','owner2.o','runtime-owner.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]);checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections',verdict='pass'))
 primary=retained_work_members(a.run,names)
 for name in names:
  assert executable(primary[name])==executable(new[name]);checks.append(dict(run=a.run.name,stream=name,rows=len(executable(primary[name])),comparison='unchanged complete executable sections through inverse refusal',verdict='pass'))
 owner_contracts=[json.loads(raw(a.run,f'owner-contract{v}.json')) for v in (1,2)]
 for v,contract in enumerate(owner_contracts,1):contracts.append(dict(run=a.run.name,entry='owner',version=v,**contract))
 assert all(owner_contracts[0][k]==owner_contracts[1][k] for k in ('symbol','prototype_hash','layouts_hash','type_versions'))
 controls=rows(a.run/'compiled','owner-handover.csv');frames=rows(a.run/'compiled','owner-handover-frames.csv');children=rows(a.run/'compiled','owner-handover-child.csv')
 assert len(children)==16 and all(r['before']==r['after']==r['variant'] for r in frames)
 for trial in range(8):
  e={r['event']:r for r in controls if r['trial']==str(trial)};old_variant=str(1+trial%2);new_variant=str(1+(trial+1)%2)
  held=e['held_owner_code_refuses'];pending=e['new_owner_code_pending'];closed=e['old_owner_code_closed']
  assert held['current']==old_variant and held['binding']==str(trial+1) and held['closed']=='1' and held['holder0']=='1' and held['holder1']=='0'
  assert pending['current']==closed['current']==new_variant and pending['binding']==closed['binding']==str(trial+2) and pending['holder1']=='4' and closed['holder0']==closed['holder1']=='0'
  c=[r for r in children if r['trial']==str(trial)];assert len(c)==2 and c[0]['event']=='old_owner_returned' and c[1]['event']=='new_owner_bound'
  assert c[0]['owner_version']==old_variant and c[1]['owner_version']==new_variant and c[0]['holder']==c[1]['holder']=='4' and int(c[0]['ticket'])>0
  assert all(c[0][k]==c[1][k] for k in ('child_version','holder','ticket','complete_control_state'))
 held_frames=[r for r in frames if r['event']=='held_reply'];second_frames=[r for r in frames if r['event']=='second_reply'];assert len(held_frames)==len(second_frames)==8
 for trial,(first,second) in enumerate(zip(held_frames,second_frames)):
  assert first['variant']==second['variant']==str(1+trial%2) and int(first['result'])>0 and second['result']=='-16'
  ticket=next(r['ticket'] for r in children if r['trial']==str(trial));assert first['result']==ticket
 assert controls[-1]['event']=='all_owner_code_closed' and controls[-1]['binding']=='0' and controls[-1]['holder0']==controls[-1]['holder1']=='0'
 for mode in ('native','compiled'):
  guest=a.run/mode;verdict=rows(guest,'owner-handover-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(loads=9,closes=9,publications=9,held_calls=8,refusals=121,frames=len(frames),failures=0)
  programs=rows(guest,'owner-handover-programs.csv');assert len(programs)==9 and len({r['program_id'] for r in programs})==9 and len({r['state_map_id'] for r in programs})==1
 effect_rows=rows(a.run/'compiled','owner-effects.csv')
 for trial in range(8):
  e={r['event']:r for r in effect_rows if r['trial']==str(trial)}
  before=e['before_partial_effect_publication'];failed=e['first_registration_reversed_old_routes_preserved'];ready=e['both_registrations_reprepared'];pending=e['new_owner_code_pending'];retired=e['old_owner_code_closed']
  next_index=(trial+1)%2;old_index=trial%2
  assert before['closed']==failed['closed']==ready['closed']=='1' and failed['result']=='-116'
  for key in ('binding','cell0_owner','cell0_target','cell0_inc','cell1_owner','cell1_target','cell1_inc'):
   assert before[key]==failed[key]==ready[key]
  assert before[f'ledger_state{next_index}']=='1' and failed[f'ledger_state{next_index}']=='3' and failed[f'applied{next_index}']=='0' and ready[f'ledger_state{next_index}']=='1'
  assert failed[f'reference_state{next_index}']==ready[f'reference_state{next_index}']=='1'
  for entry in (pending,retired):
   assert entry['closed']=='0' and entry['binding']==str(trial+2) and entry[f'ledger_state{next_index}']=='2' and entry[f'applied{next_index}']=='2'
   for slot in (0,1):assert entry[f'cell{slot}_owner']==entry[f'cell{slot}_target']==entry['binding'] and int(entry[f'cell{slot}_inc'])>0
  for key in ('cell0_owner','cell0_target','cell0_inc','cell1_owner','cell1_target','cell1_inc'):
   assert pending[key]==retired[key]
  assert retired[f'handle{old_index}']=='0' and retired[f'reference_state{old_index}']=='0' and retired[f'ledger_state{old_index}']=='4'
 final=effect_rows[-1];assert final['event']=='all_owner_code_closed' and final['binding']=='0' and all(final[f'cell{s}_{k}']=='0' for s in (0,1) for k in ('owner','target','inc'))
 for mode in ('native','compiled'):
  effect_verdict=rows(a.run/mode,'owner-effect-verdict.csv')[0];assert {k:int(v) for k,v in effect_verdict.items()}==dict(partial_rollbacks=8,publications=9,closes=9,failures=0)
 inverse_rows=rows(a.run/'compiled','owner-effect-removal.csv');inverse_children=rows(a.run/'compiled','owner-effect-removal-child.csv')
 assert len(inverse_rows)==68 and len(inverse_children)==64
 for trial in range(9):
  e={r['event']:r for r in inverse_rows if r['trial']==str(trial)};before=e['before_inverse_refusal'];refused=e['inverse_refused_routes_and_descriptor_retained'];repaired=e['inverse_repaired_closed'];index=trial%2
  assert before['binding']==refused['binding']==repaired['binding']==str(trial+1) and before['current']==refused['current']==repaired['current']==str(index+1)
  assert before['closed']==refused['closed']==repaired['closed']=='1' and refused['result']=='-116'
  assert int(refused['generation'])==int(before['generation'])+2
  for r in (before,refused,repaired):
   assert r[f'handle{index}']==str(trial+1) and r[f'state{index}']==r[f'ledger_state{index}']==r[f'applied{index}']=='2' and r['holder0']==r['holder1']=='0'
  if trial<8:
   reopened=e['old_owner_reopened'];duplicate=e['duplicate_reopen_refused'];first=e['old_route_0_executed'];second=e['old_route_1_executed'];closed=e['old_owner_reclosed']
   assert all(r['closed']=='0' for r in (reopened,duplicate,first,second)) and closed['closed']=='1'
   assert duplicate['result']=='-114' and first['result']==second['result']=='-16'
   c=[r for r in inverse_children if r['trial']==str(trial)];assert len(c)==8
   for r in c:
    assert r['holder']=='4' and int(r['ticket'])>0 and r['ticket']==r['incarnation']
    assert all(r[k]==c[0][k] for k in ('ticket','generation','binding','holder','code_version','incarnation','input0','input1','complete_mm_storage'))
  else:
   done=e['repaired_current_removal_completed'];assert done['binding']=='0' and done['closed']=='1' and done['state0']=='0' and done['ledger_state0']=='4' and done['applied0']=='0'
 reentries=[r for r in frames if r['event'].startswith('inverse_reentry_')];assert len(reentries)==16 and all(r['result']=='-16' and r['variant']==r['before']==r['after'] for r in reentries)
 for mode in ('native','compiled'):
  inverse_verdict=rows(a.run/mode,'owner-effect-removal-verdict.csv')[0];assert {k:int(v) for k,v in inverse_verdict.items()}==dict(inverse_refusals=9,reopened_versions=8,reentries=16,closes=9,publications=9,failures=0)
 for attempt in a.attempts:
  attempts.append(dict(run=attempt.name,native_rc=raw(attempt/'native','control.rc').strip(),compiled_rc=raw(attempt/'compiled','control.rc').strip(),error=raw(attempt,'failure.log')))
 collections=dict(inverses=inverse_rows,recovery=inverse_children,registrations=rows(a.run/'compiled','owner-effects.csv'),context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,controls=controls,frames=frames,children=children,attempts=attempts or [dict(run=a.run.name,outcome='first build and KVM pair pass')])
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('parking-owner','parking-owner.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('owner-effect-removal-'+name+'.csv'),data)
 summary=dict(inverse_states=len(inverse_rows),inverse_child_states=len(inverse_children),inverse_refusals=9,reentries=16,effect_states=len(effect_rows),partial_rollbacks=8,stream_checks=len(checks),controls=len(controls),frames=len(frames),child_states=len(children),accepted=153,source_calls=354,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('runtime-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','owner-effect-removal-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values if stream!='owner-effect-removal-timings.csv' or k!='reopen_ns' or int(r[k])) for k in values[0] if k not in ('owner','trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
