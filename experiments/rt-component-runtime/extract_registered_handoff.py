#!/usr/bin/env python3
"""Extract registered input deferral across actual BTF layout publication."""
import argparse,csv,gzip,hashlib,io,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_blob,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--prior',type=Path,nargs='*',default=[]);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 base=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv')
 handoff=('registered-handoff.csv','registered-handoff-verdict.csv');retention=('retention.csv','retention-verdict.csv')
 cohorts=[(a.run,'layout handoff',base+handoff),(a.regression,'layout handoff with retained journal',base+handoff+retention)]
 prior=[(ROOT/'results/rt-registered-input-20261013-02','earlier input lifecycle',base),(ROOT/'results/rt-registered-input-retention-20261013-02','earlier retained journal',base+retention)]
 for run in a.prior:
  c=json.loads(raw(run,'context.json'));prior.append((run,'earlier post-workload handoff',base+handoff+(retention if c['program_retention'] else ())))
 checks=[];verdicts=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];providers=[];stages=[]
 for run,kind,streams in cohorts+prior:
  context=json.loads(raw(run,'context.json'));workload_requests=130 if (run/'handoff-workload.gz').exists() else 128
  if workload_requests==130:assert b'"$i" -le 130' in gzip.decompress((run/'handoff-workload.gz').read_bytes())
  contexts.append(dict(run=run.name,kind=kind,workload_requests=workload_requests,**{key:context[key] for key in ('image','image_sha256','compiler','libbpf','libbpf_sha256','registered_arrivals','program_retention','scope')}))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete unprojected native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in ('verdict.csv',)+tuple(s for s in streams if s.endswith('-verdict.csv')):
    verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,control_rc=0,workload_rc=0,**verdict[0]))
   cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases);assert actual==(292 if 'registered-handoff.csv' in streams else 288)
   metadata.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
   for stream in ('timings.csv','registered-timings.csv','registered-handoff-timings.csv','retention-timings.csv'):
    times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
  selected=retained_work_members(run,('v1.o','v2.o'))
  for version in (1,2):
   name=f'v{version}.o';baseline=gzip.decompress(retained_blob(ROOT/'results/rt-busybox-pcpu-20261012-03',name+'.gz'));assert selected[name]==baseline
   providers.append(dict(run=run.name,version=version,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='byte-identical original selected provider'))
 for (run,kind,streams),(old,_,_) in zip(cohorts,prior):
  # The new post-loop handoff does not replace the existing eight race trials.
  for stream in ('registered-inputs.csv','registered.csv','inflight.csv'):
   assert raw(run/'compiled',stream)==raw(old/'compiled',stream),(run,'prior lifecycle changed',stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='byte-identical to earlier eight-trial control',verdict='pass'))
  data=rows(run/'compiled','registered-handoff.csv')
  for trial in (8,9):
   trial_rows=[r for r in data if r['trial']==str(trial)];e={r['event']:r for r in trial_rows};assert len(e)==len(trial_rows)
   def input_at(event):return struct.unpack('<QQQQQI4x',bytes.fromhex(e[event]['input_storage']))
   def slot_at(event):return struct.unpack('<QIIQ',bytes.fromhex(e[event]['execution_storage']))
   def selection_at(event):return struct.unpack('<QQIIQ',bytes.fromhex(e[event]['selection_storage']))
   accepted=input_at('accepted_in_old_layout');old_ticket=int(e['old_target_reserved_before_close']['result']);old_handle=int(e['accepted_in_old_layout']['old_handle']);new_handle=int(e['accepted_in_old_layout']['new_handle'])
   iteration=int(e['accepted_in_old_layout']['workload_iteration']);pages=int(e['accepted_in_old_layout']['workload_pages']);assert iteration==121+trial and pages==iteration%7+1
   assert accepted==(pages*8,pages*8+8,12000+trial,accepted[3],0,1) and accepted[3]>0
   old=input_at('old_target_reserved_before_close');assert old[:4]==accepted[:4] and old[4:]==(old_ticket,2)
   assert slot_at('old_target_reserved_before_close')==(old_handle,4,2,old_ticket) and selection_at('old_target_reserved_before_close')[0]==old_handle
   for event in ('old_pending_blocks_drain','old_pending_blocks_migration'):
    assert e[event]['input_storage']==e['old_target_reserved_before_close']['input_storage'] and e[event]['execution_storage']==e['old_target_reserved_before_close']['execution_storage'] and e[event]['result']=='-16'
   waiting=e['input_waiting_without_old_target'];assert input_at('input_waiting_without_old_target')==accepted and slot_at('input_waiting_without_old_target')==(0,0,2,old_ticket) and selection_at('input_waiting_without_old_target')==(0,0,0,0,0)
   waiting_events=('closed_dispatch_preserves_waiting_input','waiting_during_generated_copy','waiting_survives_copy_cancellation','waiting_survives_registration_rollback','waiting_survives_new_layout_publication')+(('waiting_survives_inverse_refusal',) if trial==9 else ())
   for event in waiting_events:
    assert all(e[event][field]==waiting[field] for field in ('input_storage','execution_storage','selection_storage')) and int(e[event]['source_calls'])==288+(trial-8)*2
   for event in ('waiting_survives_copy_cancellation','waiting_survives_registration_rollback')+(('waiting_survives_inverse_refusal',) if trial==9 else ()):
    assert e[event]['binding']==str(old_handle) and e[event]['closed']=='1' and e[event]['registry_storage']==e['accepted_in_old_layout']['registry_storage']
   publication=e['waiting_survives_new_layout_publication'];assert publication['binding']==str(new_handle) and publication['closed']=='0' and not (int(publication['generation'])&1)
   old_variant=int(publication['old_variant']);new_variant=int(publication['new_variant']);assert (old_variant,new_variant)==((1,2) if trial==8 else (2,1))
   def owned(row,variant):
    data=bytes.fromhex(row['old_storage' if variant==1 else 'new_storage']);return struct.unpack('<8i',data) if variant==1 else struct.unpack('<Q8i',data)[1:]
   assert owned(publication,new_variant)==owned(e['accepted_in_old_layout'],old_variant)
   pending=e['same_input_selects_new_layout_target'];ticket=int(pending['result']);assert ticket>old_ticket and input_at('same_input_selects_new_layout_target')==accepted[:4]+(ticket,2) and slot_at('same_input_selects_new_layout_target')==(new_handle,4,2,ticket)
   selected=selection_at('same_input_selects_new_layout_target');assert selected==(new_handle,int(pending['binding_incarnation']),trial%2,2,accepted[3])
   for event in ('old_completion_preserves_new_owner','old_program_removed_before_new_source'):
    assert e[event]['input_storage']==pending['input_storage'] and e[event]['execution_storage']==pending['execution_storage'] and e[event]['selection_storage']==pending['selection_storage']
   registry=bytes.fromhex(e['old_program_removed_before_new_source']['registry_storage']);assert struct.unpack('<QQQ',registry[:24])==struct.unpack('<QQQ',registry[24:48])==(new_handle,new_handle,int(pending['binding_incarnation']))
   source=e['source_returns_once_in_new_layout'];assert int(source['source_calls'])==int(pending['source_calls'])+2 and slot_at('source_returns_once_in_new_layout')==(new_handle,1,2,ticket)
   done=e['migrated_input_completed_once'];assert input_at('migrated_input_completed_once')==accepted[:4]+(ticket,3) and slot_at('migrated_input_completed_once')==(0,0,2,ticket)
   duplicate=e['duplicate_migrated_completion_refused'];assert duplicate['result']=='-114' and duplicate['input_storage']==done['input_storage'] and duplicate['execution_storage']==done['execution_storage'] and duplicate['source_calls']==done['source_calls']
   stages.extend(dict(run=run.name,**r) for r in trial_rows)
  verdict=rows(run/'compiled','registered-handoff-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(completed=2,refusals=10,cancellations=2,registration_rollbacks=2,inverse_refusals=1,source_calls=292,failures=0)
  main_verdict=rows(run/'compiled','verdict.csv')[0];assert all(int(main_verdict[k])==v for k,v in dict(loads=11,publications=10,closed_references=11,failed_loads=11).items())
 collections=dict(context=contexts,differential=checks,results=verdicts,stages=stages,verifier=admission,programs=metadata,timings=times,ordinary=ordinary,trace=traces,providers=providers)
 for label,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('migrations','migrations.csv'),('inflight','inflight.csv'),('retention','retention.csv')):
  collections[label]=[dict(run=run.name,**r) for run,_,_ in cohorts for r in rows(run/'compiled',stream)]
 collections['attempts']=[]
 for run in a.attempts:
  failure=raw(run,'failure.log');assert failure and not (run/'native'/'control.rc.gz').exists() and not (run/'compiled'/'control.rc.gz').exists();collections['attempts'].append(dict(run=run.name,scope='host preparation; no KVM execution',error=failure.strip().splitlines()[-1]))
 for name,data in collections.items():write(a.to/('registered-handoff-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),handoff_stages=len(stages),runs=[run.name for run,_,_ in cohorts],timings={})
 for run,_,_ in cohorts:
  for mode in ('native','compiled'):
   data=rows(run/mode,'registered-handoff-timings.csv');summary['timings'][run.name+'/'+mode]={k:statistics.median(int(r[k]) for r in data) for k in data[0] if k!='trial'}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
