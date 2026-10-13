#!/usr/bin/env python3
"""Check private command replies and the former shared-reply counterexample."""
import argparse,gzip,hashlib,json,re,statistics
from pathlib import Path
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--legacy',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-parking-handover-20261013-01'
 base=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv','runtime-parking.csv','runtime-parking-verdict.csv','parking-owner.csv','parking-owner-verdict.csv','parking-owner-frames.csv')
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[]
 for run in (a.run,a.legacy,a.regression):
  streams=base+('owner-replies.csv','owner-reply-verdict.csv') if run!=a.regression else base;context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','parking-owner-programs.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','owner-reply-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
  assert context['compiler']==json.loads(raw(baseline,'context.json'))['compiler'] and context['image_sha256']==json.loads(raw(baseline,'context.json'))['image_sha256']
  selected=retained_work_members(run,('v1.o','v2.o'));old=retained_work_members(baseline,('v1.o','v2.o'))
  for v in (1,2):
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original Linux provider'))
   for entry in ('runtime','parking'):contracts.append(dict(run=run.name,entry=entry,version=v,**json.loads(raw(run,f'{entry}-contract{v}.json'))))
 for stream in base:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding parking replacement changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding parking stream',verdict='pass'))
  assert raw(a.run/'compiled',stream)==raw(a.legacy/'compiled',stream),(stream,'source state differs after legacy diagnostic cleanup')
  checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='unchanged fixed/legacy state after observed-ticket diagnostic cleanup',verdict='pass'))
 names=('manager1.o','manager2.o','parking1.o','parking2.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]);checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections',verdict='pass'))
 positive=rows(a.run/'compiled','owner-replies.csv');negative=rows(a.legacy/'compiled','owner-replies.csv');assert len(positive)==len(negative)==80
 for run,data,lost in ((a.run,positive,False),(a.legacy,negative,True)):
  for owner in ('management','parking'):
   for trial in range(8):
    e={r['event']:r for r in data if r['owner']==owner and r['trial']==str(trial)};assert len(e)==5
    held=e['reserved_response_held'];busy=e['second_caller_receives_occupied_error'];returned=e['first_caller_receives_reply'];blocked=e['pending_frame_blocks_drain'];done=e['unexecuted_reservation_released'];ticket=int(held['ticket']);assert ticket>0
    assert all(r['ticket']==str(ticket) and r['incarnation']==str(ticket) for r in e.values())
    assert held['holder']==busy['holder']==returned['holder']==blocked['holder']=='4' and done['holder']=='0' and done['code_version']=='0'
    assert busy['result']==blocked['result']=='-16' and int(returned['result'])==(-16 if lost else ticket) and done['result']=='0'
    assert all(held[k]==r[k] for r in e.values() for k in ('input0','input1','complete_mm_storage','binding'))
  for mode in ('native','compiled'):
   verdict=rows(run/mode,'owner-reply-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(trials=16,correct_tickets=0 if lost else 16,lost_tickets=16 if lost else 0,occupied_refusals=16,pending_drains=16,cleaned_preludes=16,source_calls=354,failures=0)
 for fixed,legacy in zip(positive,negative):
  assert {k:v for k,v in fixed.items() if k!='result'}=={k:v for k,v in legacy.items() if k!='result'}
  assert fixed['result']==legacy['result'] or fixed['event']=='first_caller_receives_reply'
 collections=dict(context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,replies=positive,counterexample=negative,attempts=[dict(run=a.legacy.name,outcome='16 overwritten caller tickets; expected diagnostic; observed-ticket cleanup only'),dict(run=a.run.name,outcome='16 private caller tickets; cleanup uses returned tickets'),dict(run=a.regression.name,outcome='reply pause absent; preceding parking protocol unchanged')])
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('parking-owner','parking-owner.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('owner-replies-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),reply_states=len(positive),correct_tickets=16,legacy_lost_tickets=16,accepted=153,source_calls=354,timings={})
 for run in (a.run,a.legacy,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('runtime-timings.csv','parking-owner-timings.csv','owner-reply-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('owner','trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
