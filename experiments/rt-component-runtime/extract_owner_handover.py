#!/usr/bin/env python3
"""Check replacement of a compiled owner while its child retains live state."""
import argparse,gzip,hashlib,json,re,statistics
from pathlib import Path
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable
from run_minmax import ROOT,HERE,retained_work_members

BASE=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv','runtime-parking.csv','runtime-parking-verdict.csv','parking-owner.csv','parking-owner-verdict.csv','parking-owner-frames.csv','owner-replies.csv','owner-reply-verdict.csv')
OWNER=('owner-handover.csv','owner-handover-verdict.csv','owner-handover-frames.csv','owner-handover-child.csv')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-owner-replies-20261013-01'
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[];attempts=[]
 for run in (a.run,a.regression):
  streams=BASE+OWNER if run==a.run else BASE;context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','parking-owner-programs.csv','owner-handover-programs.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
 for stream in BASE:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding private reply protocol changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding private reply stream',verdict='pass'))
  assert raw(a.run/'compiled',stream)==raw(a.regression/'compiled',stream),(stream,'child source state changed through owner replacement')
  checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='unchanged complete child/source stream through owner replacement',verdict='pass'))
 names=('manager1.o','manager2.o','parking1.o','parking2.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]);checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections',verdict='pass'))
 primary=retained_work_members(a.run,names)
 for name in names:
  assert executable(primary[name])==executable(new[name]);checks.append(dict(run=a.run.name,stream=name,rows=len(executable(primary[name])),comparison='unchanged child executable sections through owner replacement',verdict='pass'))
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
  guest=a.run/mode;verdict=rows(guest,'owner-handover-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(loads=9,closes=9,publications=9,held_calls=8,refusals=72,frames=len(frames),failures=0)
  programs=rows(guest,'owner-handover-programs.csv');assert len(programs)==9 and len({r['program_id'] for r in programs})==9 and len({r['state_map_id'] for r in programs})==1
 for attempt in a.attempts:
  attempts.append(dict(run=attempt.name,native_rc=raw(attempt/'native','control.rc').strip(),compiled_rc=raw(attempt/'compiled','control.rc').strip(),error=raw(attempt,'failure.log')))
 collections=dict(context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,controls=controls,frames=frames,children=children,attempts=attempts or [dict(run=a.run.name,outcome='first build and KVM pair pass')])
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('parking-owner','parking-owner.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('owner-handover-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),controls=len(controls),frames=len(frames),child_states=len(children),accepted=153,source_calls=354,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('runtime-timings.csv','parking-owner-timings.csv','owner-handover-timings.csv','owner-reply-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('owner','trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
