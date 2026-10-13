#!/usr/bin/env python3
"""Extract actual accounting-runtime replacement with retained input and data."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempt',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 primary=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv')
 layout=('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','arrivals.csv','arrival-verdict.csv','operations.csv','runtime.csv','runtime-verdict.csv','cpu-calls.csv','percpu-verdict.csv','concurrent.csv','concurrent-verdict.csv','handover.csv','completion-verdict.csv','defer-verdict.csv','defer-closed.csv','pending-handoff.csv','pending-handoff-verdict.csv','abort-commands.csv','abort-verdict.csv','copy-commands.csv','copy-verdict.csv','retention-commands.csv','retention-verdict.csv')
 baseline=ROOT/'results/rt-retention-runtime-20261013-02'
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];providers=[];contracts=[];traces=[]
 for run,streams in ((a.run,primary),(a.regression,layout)):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context));assert context['image_sha256']=='533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784'
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete separate native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1
     if 'failures' in verdict[0]:assert verdict[0]['failures']=='0'
     else:assert stream=='effect-verdict.csv' and verdict[0]['residual_targets']=='0'
     results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','storage-meta.csv','storage-rotation-meta.csv','reference-handover-meta.csv','handover-maps.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','storage-timings.csv','storage-rotation-timings.csv','registered-timings.csv','retention-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   ordinary.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'ordinary.csv'))
   for log in sorted(guest.glob('*.log.gz')):
    if 'verifier' not in log.name and not re.match(r'runtime-\d+-\d+.log.gz$',log.name):continue
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    if count:
     assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],stack=depth[1] if depth else '',kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');buffer=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffer[1] if buffer else '',written=buffer[2] if buffer else '') for task,count in sorted(counts.items()))
  assert gzip.decompress((run/'runtime-contract1.bin.gz').read_bytes())==gzip.decompress((run/'runtime-contract2.bin.gz').read_bytes())
  for v in (1,2):contracts.append(dict(run=run.name,version=v,**json.loads(raw(run,f'runtime-contract{v}.json'))))
  original=ROOT/('results/rt-vm-registered-direct-20261013-02' if run==a.run else 'results/rt-pcpu-registered-direct-20261013-01')
  assert context['compiler']==json.loads(raw(original,'context.json'))['compiler']
  selected=retained_work_members(run,('v1.o','v2.o'));old=retained_work_members(original,('v1.o','v2.o'))
  for v in (1,2):
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original provider'))
 for stream in layout:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding allocator/runtime lifecycle')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding allocator/runtime stream',verdict='pass'))
 stages=rows(a.run/'compiled','reference-handover.csv');assert len(stages)==32
 events=('waiting_input_before_runtime_preparation','new_runtime_prepared_over_same_state','held_runtime_drained_without_source_replay','old_runtime_closed_waiting_object_retained')
 runtime=rows(a.run/'compiled','runtime.csv');assert len(runtime)==34
 for trial in range(8):
  r=[x for x in stages if x['trial']==str(trial)];assert tuple(x['event'] for x in r)==events
  first=r[0];state=struct.unpack('<QQQQQI4x',bytes.fromhex(first['input_storage']));assert state[:3]==(2,trial+3,30000+trial) and state[4:]==(0,1)
  assert len(bytes.fromhex(first['complete_mm_storage']))==1216 and struct.unpack('<QIIQ',bytes.fromhex(first['execution_storage']))[:2]==(0,0)
  for i,x in enumerate(r):
   assert x['source_binding']=='0' and x['source_closed']=='1' and int(x['runtime_variant'])==1+((trial+(i==3))%2)
   assert all(x[k]==first[k] for k in ('storage_handle','source_calls','input_storage','execution_storage','complete_mm_storage'))
  e={x['event']:x for x in runtime if x['trial']==str(trial)}
  held=e['held_runtime_refuses'];finished=e['held_runtime_finished'];pending=e['replacement_runtime_pending'];closed=e['old_runtime_closed_new_live']
  assert held['closed']=='1' and int(held['binding'])==trial+1 and held['holder0']=='1' and held['slot0']==held['binding']
  assert finished['closed']=='1' and finished['holder0']=='0'
  assert pending['closed']=='0' and int(pending['binding'])==trial+2 and pending['holder1']=='4' and pending['slot1']==pending['binding']
  retiring=trial%2;current=retiring^1;assert closed[f'handle{retiring}']==closed[f'state{retiring}']=='0' and int(closed[f'handle{current}'])==trial+2 and closed[f'state{current}']=='2' and closed['holder0']==closed['holder1']=='0'
 for mode in ('native','compiled'):
  assert {k:int(v) for k,v in rows(a.run/mode,'runtime-verdict.csv')[0].items()}==dict(loads=9,closes=9,publications=9,held_calls=8,saved_calls=0,refusals=64,failures=0)
  assert {k:int(v) for k,v in rows(a.run/mode,'reference-handover-verdict.csv')[0].items()}==dict(runtime_switches=8,source_calls=338,failures=0)
  meta=rows(a.run/mode,'reference-handover-meta.csv');assert len({r['storage_map_id'] for r in meta})==1
  assert len({r['state_map_id'] for r in meta})==1 and (mode=='native' or int(meta[0]['state_map_id'])>0)
  assert {k:int(v) for k,v in rows(a.run/mode,'registered-input-verdict.csv')[0].items()}==dict(accepted=145,completed=145,deferred=8,input_refusals=47,registered_calls=8,source_calls=338,failures=0)
  cases=rows(a.run/mode,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==338
 failure=raw(a.attempt,'failure.log');assert 'undeclared identifier' in failure and not (a.attempt/'native/control.rc.gz').exists()
 collections=dict(context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,ordinary=ordinary,providers=providers,contracts=contracts,trace=traces,stages=stages,runtime=runtime,attempts=[dict(run=a.attempt.name,scope='host controller compilation; no guest',diagnostic="missing initialization: undeclared runtime/failure counter")])
 for name,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('inflight','inflight.csv'),('owned','storage.csv'),('inputs','registered-inputs.csv'),('entries','registered.csv'),('lifetime','registered-storage.csv'),('rotations','storage-rotation.csv'),('workload','ordinary-registered.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,stream in (('allocator-migrations','migrations.csv'),('allocator-handoff','handover.csv'),('allocator-retention','retention-commands.csv'),('allocator-runtime','runtime.csv'),('allocator-cpu','cpu-calls.csv')):collections[name]=rows(a.regression/'compiled',stream)
 for name,data in collections.items():write(a.to/('reference-handover-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),stages=len(stages),accepted=145,source_calls=338,runtime_switches=8,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('timings.csv','runtime-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
