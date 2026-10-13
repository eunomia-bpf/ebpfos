#!/usr/bin/env python3
"""Extract compiled object-reference rotation and its separate native oracle."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 base=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv')
 vm=base+('held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv')
 layout=base+('migrations.csv','migration-verdict.csv','registered-handoff.csv','registered-handoff-verdict.csv','retention.csv','retention-verdict.csv')
 old_vm=ROOT/'results/rt-vm-registered-direct-20261013-02';old_layout=ROOT/'results/rt-pcpu-registered-direct-20261013-01'
 checks=[];verdicts=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];providers=[];traces=[]
 for run,streams,source_calls in ((a.run,vm,338),(a.regression,layout,292)):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete unprojected separate native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   cases=rows(guest,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==source_calls
   for stream in ('programs.csv','storage-meta.csv','registered-storage-meta.csv','storage-rotation-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','registered-timings.csv','storage-timings.csv','storage-rotation-timings.csv','registered-handoff-timings.csv','retention-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   ordinary.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'ordinary.csv'))
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    if count:
     assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],stack=depth[1] if depth else '',kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');buffer=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffer[1] if buffer else '',written=buffer[2] if buffer else '') for task,count in sorted(counts.items()))
  baseline=old_vm if context['vm'] else old_layout
  assert context['compiler']==json.loads(raw(baseline,'context.json'))['compiler']
  selected=retained_work_members(run,('v1.o','v2.o'));original=retained_work_members(baseline,('v1.o','v2.o'))
  for version in (1,2):
   name=f'v{version}.o';assert selected[name]==original[name];providers.append(dict(run=run.name,version=version,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='original provider byte-identical to preceding retained component'))
 for stream in layout:
  assert raw(a.regression/'compiled',stream)==raw(old_layout/'compiled',stream),(stream,'allocator lifecycle regression')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding allocator control',verdict='pass'))
 stages=rows(a.run/'compiled','storage-rotation.csv');assert len(stages)==104
 events=('waiting_object_without_code','stale_rotation_refuses','acquisition_failure_keeps_old_reference','capacity_failure_keeps_old_reference','close_failure_retains_visible_spare','occupied_spare_refuses_retry','failed_rotation_spare_released','duplicate_spare_release_refuses','replacement_published_after_old_close','stale_release_preserves_replacement','old_removal_handle_refuses','old_scan_refuses_fresh_handle','fresh_scan_preserves_waiting_object')
 errors=(0,-116,-2,-75,-9,-16,0,-116,0,-116,-116,-116,-16)
 for trial in range(8):
  records=[r for r in stages if r['trial']==str(trial)];assert tuple(r['event'] for r in records)==events
  initial=records[0];old=int(initial['handle']);owner=int(initial['owner']);assert owner==old and initial['spare_handle']=='0'
  input_before=struct.unpack('<QQQQQI4x',bytes.fromhex(initial['input_storage']));assert input_before[:3]==(2,trial+3,30000+trial) and input_before[4:]==(0,1)
  assert struct.unpack('<QIIQ',bytes.fromhex(initial['execution_storage']))[:2]==(0,0) and len(bytes.fromhex(initial['complete_mm_storage']))==1216
  for index,r in enumerate(records):
   assert int(r['result'])==errors[index] and r['binding']=='0' and r['closed']==r['current_live']=='1'
   assert all(r[k]==initial[k] for k in ('input_storage','execution_storage','complete_mm_storage','source_calls'))
   assert int(r['handle'])==(old if index<8 else owner+2)
   assert int(r['owner'])==owner+(0 if index<4 else 1 if index<8 else 2)
   assert int(r['spare_handle'])==(owner+1 if index in (4,5) else 0)
   assert r['spare_live']==('1' if index in (4,5) else '0') and r['old_live']==('1' if index<8 else '0')
  assert all(int(r['generation'])%2==0 for r in records)
  assert all(int(records[i]['generation'])>=int(records[i-1]['generation']) for i in range(1,len(records)))
  assert int(records[8]['generation'])>int(records[7]['generation'])
 for mode in ('native','compiled'):
  meta=rows(a.run/mode,'storage-rotation-meta.csv');ids={r['map_id'] for r in meta};assert len(ids)==1
  assert all(r['current_map_id']==r['map_id'] and (r['spare_map_id']=='0' or r['spare_map_id']==r['map_id']) for r in meta)
  for r in meta:
   if r['event']=='replacement_published_after_old_close':assert r['current_fd']!=r['old_fd']
  assert {k:int(v) for k,v in rows(a.run/mode,'storage-rotation-verdict.csv')[0].items()}==dict(absent_rotations=8,acquisition_refusals=16,close_failures=8,stale_refusals=40,source_calls=338,failures=0)
  assert {k:int(v) for k,v in rows(a.run/mode,'registered-input-verdict.csv')[0].items()}==dict(accepted=145,completed=145,deferred=8,input_refusals=47,registered_calls=8,source_calls=338,failures=0)
  assert {k:int(v) for k,v in rows(a.run/mode,'storage-verdict.csv')[0].items()}==dict(reactivations=8,storage_acquisitions=25,storage_releases=25,stale_storage_refusals=9,storage_fd_reuse=8,unowned_map_losses=0,failures=0)
 fields=[]
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(v)//8 for v in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields.append(dict(field=name,offset=offsets.pop(),extent=1216,bits=64))
 lifetime=rows(a.run/'compiled','registered-storage.csv');assert len(lifetime)==87
 final=next(r for r in lifetime if r['event']=='final_client_completed_once');mm=bytes.fromhex(final['complete_mm_storage'])
 assert tuple(int.from_bytes(mm[r['offset']:r['offset']+8],'little') for r in fields)==(190,13,17,108)
 workload=rows(a.run/'compiled','ordinary-registered.csv');assert len(workload)==128
 collections=dict(context=contexts,differential=checks,results=verdicts,verifier=admission,programs=metadata,timings=times,ordinary=ordinary,trace=traces,providers=providers,stages=stages,lifetime=lifetime,workload=workload,layout=fields)
 for name,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('inflight','inflight.csv'),('owned','storage.csv'),('inputs','registered-inputs.csv'),('entries','registered.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,stream in (('allocator-migrations','migrations.csv'),('allocator-handoff','registered-handoff.csv'),('allocator-retention','retention.csv')):collections[name]=rows(a.regression/'compiled',stream)
 for name,data in collections.items():write(a.to/('storage-rotation-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),rotation_stages=len(stages),lifetime_stages=len(lifetime),accepted=145,source_calls=338,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   timing=rows(run/mode,'timings.csv');summary['timings'][run.name+'/'+mode]={k:statistics.median(int(r[k]) for r in timing) for k in timing[0] if k!='trial'}
   summary['timings'][run.name+'/'+mode]['ordinary_ns']=statistics.median(int(r['entry_and_call_ns']) for r in rows(run/mode,'ordinary.csv'))
   if run==a.run:
    summary['timings'][run.name+'/'+mode]['activation_ns']=statistics.median(int(r['activation_ns']) for r in rows(run/mode,'storage-timings.csv'))
    summary['timings'][run.name+'/'+mode]['rotate_ns']=statistics.median(int(r['rotate_ns']) for r in rows(run/mode,'storage-rotation-timings.csv'))
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
