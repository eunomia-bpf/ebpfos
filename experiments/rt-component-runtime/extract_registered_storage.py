#!/usr/bin/env python3
"""Extract registered input and owned-object lifetime across absent code."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempt',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 base=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv')
 vm=base+('held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv')
 layout=base+('migrations.csv','migration-verdict.csv','registered-handoff.csv','registered-handoff-verdict.csv','retention.csv','retention-verdict.csv')
 old_vm=ROOT/'results/rt-vm-registered-direct-20261013-02';old_layout=ROOT/'results/rt-pcpu-registered-direct-20261013-01'
 cohorts=[(a.run,'registered owned data',vm),(a.regression,'layout regression',layout),(old_vm,'earlier registered accounting',base+('held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv')),(old_layout,'earlier layout handoff',layout)]
 checks=[];verdicts=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];providers=[];storage_meta=[]
 for run,kind,streams in cohorts:
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,kind=kind,**{key:context.get(key) for key in ('image','image_sha256','compiler','compiler_run','component_run','libbpf','libbpf_sha256','kernel_headers_build','vm','registered_storage','registered_direct','storage','scope')}))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete unprojected native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in ('verdict.csv',)+tuple(s for s in streams if s.endswith('-verdict.csv')):
    verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases);assert actual==(338 if run==a.run else 288 if context['vm'] else 292)
   metadata.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
   storage_meta.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'storage-meta.csv')+rows(guest,'registered-storage-meta.csv'))
   for stream in ('timings.csv','registered-timings.csv','storage-timings.csv','registered-handoff-timings.csv','retention-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
  baseline=old_vm if context['vm'] else old_layout;selected=retained_work_members(run,('v1.o','v2.o'));original=retained_work_members(baseline,('v1.o','v2.o'))
  for version in (1,2):
   name=f'v{version}.o';assert selected[name]==original[name];providers.append(dict(run=run.name,version=version,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='byte-identical original provider retained in recent published run'))
 for stream in layout:
  assert raw(a.regression/'compiled',stream)==raw(old_layout/'compiled',stream),(stream,'prior layout lifecycle changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding allocator control',verdict='pass'))
 assert json.loads(raw(a.run,'context.json'))['compiler']==json.loads(raw(old_vm,'context.json'))['compiler']
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(v)//8 for v in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields[name]=offsets.pop()
 stages=rows(a.run/'compiled','registered-storage.csv');assert len(stages)==87
 def input_at(row):return struct.unpack('<QQQQQI4x',bytes.fromhex(row['input_storage']))
 def slot_at(row):return struct.unpack('<QIIQ',bytes.fromhex(row['execution_storage']))
 def dispatch_at(row):return struct.unpack('<QQIIQ',bytes.fromhex(row['dispatch_storage']))
 def accounting(row):
  mm=bytes.fromhex(row['complete_mm_storage']);assert len(mm)==1216
  return tuple(int.from_bytes(mm[fields[n]:fields[n]+8],'little') for n in fields)
 for trial in range(8):
  e={r['event']:r for r in stages if r['trial']==str(trial)};accepted=e['accepted_with_no_component_code'];input_before=input_at(accepted);assert input_before==(2,trial+3,30000+trial,input_before[3],0,1)
  assert accepted['binding']==accepted['reference0']==accepted['reference1']=='0' and accepted['closed']=='1' and slot_at(accepted)[0:2]==(0,0)
  before_total=102+trial*trial+4*trial;before_data=20+trial*trial+4*trial;assert accounting(accepted)==(before_total,13,17,before_data)
  waiting_events=('absent_dispatch_preserves_waiting_input','old_zero_scan_refuses_destruction','waiting_input_blocks_data_destruction','waiting_input_survives_fresh_code_loading','waiting_input_survives_activation_rollback','waiting_input_survives_compatible_activation')
  for event in waiting_events:
   r=e[event];assert r['input_storage']==accepted['input_storage'] and r['execution_storage']==accepted['execution_storage'] and r['complete_mm_storage']==accepted['complete_mm_storage'] and r['source_calls']==accepted['source_calls'] and r['storage_handle']==accepted['storage_handle']
  # Fixture preparation supplies acceptance/slot/kind before the product call;
  # selected target/incarnation are the outputs a closed boundary preserves.
  assert dispatch_at(accepted)==(0,0,0,0,0)
  for event in waiting_events:assert dispatch_at(e[event])==(0,0,trial%2,2,input_before[3])
  assert e['absent_dispatch_preserves_waiting_input']['result']=='-11' and e['old_zero_scan_refuses_destruction']['result']=='-116' and e['waiting_input_blocks_data_destruction']['result']=='-16'
  pending=e['registered_input_selects_reactivated_code'];ticket=int(pending['result']);target=int(pending['binding']);assert target>0 and input_at(pending)==input_before[:4]+(ticket,2) and slot_at(pending)==(target,4,2,ticket) and dispatch_at(pending)[0]==target
  returned=e['accepted_source_returned_over_same_object'];done=e['absent_input_completed_once'];assert slot_at(returned)==(target,1,2,ticket) and input_at(returned)==input_at(pending) and int(returned['source_calls'])==int(pending['source_calls'])+2
  assert input_at(done)==input_before[:4]+(ticket,3) and slot_at(done)==(0,0,2,ticket) and done['complete_mm_storage']==returned['complete_mm_storage']
  assert accounting(done)==(before_total+trial+3,13,17,before_data+trial+3)
 e={r['event']:r for r in stages if r['trial']=='8'};claimed=e['claimed_client_input_without_source_frame'];complete=e['final_client_completed_once'];input_claimed=input_at(claimed);assert input_claimed[:3]==(2,1,40000) and input_claimed[4]>0 and input_claimed[5]==2 and slot_at(claimed)[0:2]==(0,0) and accounting(claimed)==(190,13,17,108)
 blocked=e['client_input_blocks_destruction_without_frames'];assert blocked['binding']==blocked['reference0']==blocked['reference1']=='0' and blocked['result']=='-16' and blocked['input_storage']==claimed['input_storage'] and blocked['complete_mm_storage']==claimed['complete_mm_storage']
 assert input_at(complete)==input_claimed[:5]+(3,) and complete['source_calls']==claimed['source_calls']=='338' and complete['complete_mm_storage']==claimed['complete_mm_storage']
 ended=e['object_lifetime_ended_after_all_inputs'];future=e['ended_object_refuses_future_input'];assert ended['storage_handle']=='0' and ended['complete_mm_storage']=='' and future['result']=='-19' and future['input_storage']==complete['input_storage'] and future['source_calls']=='338'
 for mode in ('native','compiled'):
  meta=rows(a.run/mode,'registered-storage-meta.csv');ids={r['map_id'] for r in meta if int(r['storage_handle'])};assert len(ids)==1
  assert all(r['map_id']==r['live_map_id'] for r in meta if int(r['storage_handle']))
 workload=rows(a.run/'compiled','ordinary-registered.csv');assert len(workload)==128
 for r in workload:
  i=int(r['iteration']);trial=(i-1)//16;flags=(4,256,2,0)[i%4];pages=i%7+1;acceptance=int(r['acceptance']);ticket=int(r['ticket']);assert int(r['flags'])==flags and int(r['pages'])==pages
  assert struct.unpack('<QQQQQI4x',bytes.fromhex(r['input_accepted']))==(flags,pages,20000+i,acceptance,0,1)
  assert struct.unpack('<QQQQQI4x',bytes.fromhex(r['input_completed']))==(flags,pages,20000+i,acceptance,ticket,3) and struct.unpack('<QIIQ',bytes.fromhex(r['execution_completed']))[0:2]==(0,0)
  assert accounting(r)==(101+(trial+1)*(trial+4),13,17,19+(trial+1)*(trial+4))
 results=rows(a.run/'compiled','registered-input-verdict.csv')[0];assert {k:int(v) for k,v in results.items()}==dict(accepted=145,completed=145,deferred=8,input_refusals=47,registered_calls=8,source_calls=338,failures=0)
 data_verdict=rows(a.run/'compiled','registered-storage-verdict.csv')[0];assert {k:int(v) for k,v in data_verdict.items()}==dict(pending_destruction_refusals=9,stale_scan_refusals=9,absent_dispatch_refusals=8,resumed_inputs=8,ended_acceptance_refusals=1,source_calls=338,failures=0)
 collections=dict(context=contexts,differential=checks,results=verdicts,verifier=admission,programs=metadata,timings=times,ordinary=ordinary,trace=traces,providers=providers,metadata=storage_meta,stages=stages,workload=workload,layout=[dict(field=n,offset=o,extent=1216,bits=64) for n,o in fields.items()])
 for name,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('inflight','inflight.csv'),('owned','storage.csv')):collections[name]=[dict(run=a.run.name,**r) for r in rows(a.run/'compiled',stream)]
 for name,stream in (('allocator-migrations','migrations.csv'),('allocator-handoff','registered-handoff.csv'),('allocator-retention','retention.csv')):collections[name]=[dict(run=a.regression.name,**r) for r in rows(a.regression/'compiled',stream)]
 collections['inputs']=rows(a.run/'compiled','registered-inputs.csv');collections['entries']=rows(a.run/'compiled','registered.csv')
 failure=raw(a.attempt,'failure.log');assert failure and not (a.attempt/'native/control.rc.gz').exists();collections['attempts']=[dict(run=a.attempt.name,scope='host preparation; no guest',diagnostic=failure.strip().splitlines()[-1])]
 for name,data in collections.items():write(a.to/('registered-storage-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),lifetime_stages=len(stages),accepted=145,source_calls=338,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   timing=rows(run/mode,'timings.csv');summary['timings'][run.name+'/'+mode]={k:statistics.median(int(r[k]) for r in timing) for k in timing[0] if k!='trial'}
   summary['timings'][run.name+'/'+mode]['ordinary_ns']=statistics.median(int(r['entry_and_call_ns']) for r in rows(run/mode,'ordinary.csv'))
   if run==a.run:summary['timings'][run.name+'/'+mode]['activation_ns']=statistics.median(int(r['activation_ns']) for r in rows(run/mode,'storage-timings.csv'))
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
