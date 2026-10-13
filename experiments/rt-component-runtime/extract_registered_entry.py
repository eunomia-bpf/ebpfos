#!/usr/bin/env python3
"""Extract registered-export selection and reservation across a layout switch."""
import argparse,csv,gzip,io,json,re,statistics,hashlib
from pathlib import Path
from run_minmax import ROOT,HERE,retained_blob,retained_work_members

def raw(root,name):
 p=root/(name+'.gz');return gzip.decompress(p.read_bytes()).decode() if p.exists() else ''
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(path,data):
 fields=list(dict.fromkeys(k for row in data for k in row))
 with path.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
 if path.stat().st_size>1000000:raise RuntimeError('extract exceeds 1 MB: '+str(path))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--counterexample',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--prior',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 verdicts=[];checks=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];attempts=[];contexts=[];providers=[];states=[]
 base=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','registered.csv','registered-verdict.csv')
 for run,kind,streams,rc in ((a.run,'fixed',base,'0'),(a.counterexample,'old-sampling',('registered.csv','registered-verdict.csv'),'12'),(a.regression,'journal-retention',base+('retention.csv','retention-verdict.csv'),'0')):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**{key:context[key] for key in ('image','image_sha256','compiler','registered_entry','unsafe_registered_entry','program_retention','scope')}))
  for stream in streams:
   if not raw(run/'native',stream) or raw(run/'native',stream)!=raw(run/'compiled',stream):raise RuntimeError('differential mismatch: '+str(run/stream))
   checks.append(dict(run=run.name,stream=stream,native_rows=len(rows(run/'native',stream)),compiled_rows=len(rows(run/'compiled',stream)),comparison='complete unprojected stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode
   if raw(guest,'control.rc').strip()!=rc or raw(guest,'workload.rc').strip()!=('143' if rc=='12' else '0'):raise RuntimeError('KVM failed: '+str(guest))
   for stream in (('registered-verdict.csv',) if rc=='12' else ('verdict.csv','effect-verdict.csv','migration-verdict.csv','registered-verdict.csv')+(('retention-verdict.csv',) if kind=='journal-retention' else ())):
    data=rows(guest,stream);assert len(data)==1 and data[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,control_rc=rc,workload_rc=raw(guest,'workload.rc').strip(),**data[0]))
   # Tags occur before the first source call and after the second. A failed
   # diagnostic hold must not count its absent second source phase.
   cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)
   assert actual==(4 if rc=='12' else 288)
   metadata.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
   for stream in ('timings.csv','registered-timings.csv','retention-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   ordinary.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'ordinary.csv'))
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    if count:admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],stack=depth[1] if depth else '',kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');buffer=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffer[1] if buffer else '',written=buffer[2] if buffer else '') for task,count in sorted(counts.items()))
  selected=retained_work_members(run,('v1.o','v2.o'))
  for version in (1,2):
   name=f'v{version}.o';baseline=gzip.decompress(retained_blob(ROOT/'results/rt-busybox-pcpu-20261012-03',name+'.gz'));assert selected[name]==baseline
   providers.append(dict(run=run.name,version=version,source_object_sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='byte-identical to selected version from earlier allocator run'))
 for run in (a.run,a.regression):
  data=rows(run/'compiled','registered.csv');assert len(data)==103
  for trial in range(8):
   cohort=[r for r in data if r['trial']==str(trial)];events={r['event']:r for r in cohort}
   before=events['entry_waits_before_switch'];published=events['replacement_published_before_reservation'];pending=events['registered_pending'];returned=events['current_target_returned'];done=events['registered_returned']
   assert before['target']==before['registration']=='0' and before['holder']=='0'
   assert published['target']==published['registration']=='0' and published['holder']=='0' and published['binding']!=before['binding']
   assert pending['target']==pending['source_version']==pending['binding'] and pending['holder']=='4' and int(pending['result'])==int(pending['ticket'])>0
   assert events['duplicate_refused']['result']=='-16' and events['closed_entry_refused']['result']=='-11' and events['pending_blocks_current_drain']['result']=='-16'
   for event in ('duplicate_refused','pending_blocks_current_drain')+(('old_ticket_refused',) if trial else ()):
    assert events[event]['execution_storage']==pending['execution_storage'] and events[event]['entry_storage']==pending['entry_storage']
   if trial:assert events['old_ticket_refused']['result']=='-116'
   assert events['pending_refuses_current_removal']['result']=='-16' and events['pending_closes_current_admission']['closed']=='1' and events['same_registration_reopened']['closed']=='0'
   inactive='old_storage' if trial%2==0 else 'new_storage';assert returned[inactive]==pending[inactive]
   assert returned['closed']==done['closed']=='1'
   assert returned['holder']=='1' and int(returned['source_calls'])==int(pending['source_calls'])+2 and done['holder']=='0' and done['source_version']=='0'
   for key in ('old_storage','new_storage'):assert pending[key]==published[key]
   assert pending['registry_storage']==returned['registry_storage']==done['registry_storage']
  states.extend(dict(run=run.name,**r) for r in data)
 negative=rows(a.counterexample/'compiled','registered.csv');assert len(negative)==5
 before,published,pending,ran=negative[0],negative[2],negative[3],negative[4]
 assert before['target']==pending['target'] and pending['target']!=pending['binding'] and pending['source_version']==pending['binding'] and pending['holder']=='4'
 assert published['binding']!=before['binding'] and pending['registration']==before['registration']
 assert int(ran['source_calls'])==int(pending['source_calls'])+2 and ran['holder']=='1'
 # The first switch is 32 -> 40 bytes: stale code changes the inactive old
 # object while the published new object is byte-identical.
 assert ran['old_storage']!=pending['old_storage'] and ran['new_storage']==pending['new_storage']
 for run in a.attempts:
  error=raw(run,'failure.log');assert error
  guests=[mode for mode in ('native','compiled') if (run/mode/'control.rc.gz').exists()]
  if not guests:
   attempts.append(dict(run=run.name,mode='host',diagnostic=next(line for line in error.splitlines() if line.startswith('RuntimeError:')),execution='no guest'))
  else:
   assert guests==['native']
   for mode in guests:
    guest=run/mode;cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases);verdict=rows(guest,'verdict.csv')[0]
    attempts.append(dict(run=run.name,mode=mode,control_rc=raw(guest,'control.rc').strip(),workload_rc=raw(guest,'workload.rc').strip(),nominal_driver_source_calls=verdict['source_calls'],actual_source_phases=actual,failures=verdict['failures'],execution='completed failed native guest; compiled not launched',diagnostic=raw(guest,'control.log').strip()))
 for run in a.prior:
  context=json.loads(raw(run,'context.json'));streams=base+(("retention.csv","retention-verdict.csv") if context['program_retention'] else ())
  for stream in streams:
   assert raw(run/'native',stream)==raw(run/'compiled',stream) and raw(run/'native',stream)
   checks.append(dict(run=run.name,stream=stream,native_rows=len(rows(run/'native',stream)),compiled_rows=len(rows(run/'compiled',stream)),comparison='complete retained prior stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in ('verdict.csv','registered-verdict.csv'):
    record=rows(guest,stream)[0];assert record['failures']=='0'
    verdicts.append(dict(run=run.name,mode=mode,stream=stream,control_rc=0,workload_rc=0,**record))
 outputs={'results':verdicts,'differential':checks,'verifier':admission,'programs':metadata,'timings':times,'ordinary':ordinary,'trace':traces,'attempts':attempts,'context':contexts,'providers':providers,'entries':states,'counterexample':negative}
 for source,suffix in (('cases.csv','cases'),('migrations.csv','migrations'),('effects.csv','effects'),('policy.csv','policy'),('inflight.csv','inflight')):outputs[suffix]=rows(a.run/'compiled',source)
 outputs['retention']=rows(a.regression/'compiled','retention.csv')
 for name,data in outputs.items():write(a.to/('registered-entry-'+name+'.csv'),data)
 summary={'entry_records':len(states),'negative_records':len(negative),'differential_streams':len(checks),'source_calls_per_guest':288}
 for run in (a.run,a.regression):
  summary[run.name]={}
  for mode in ('native','compiled'):
   timing=rows(run/mode,'timings.csv');r={key:statistics.median(int(row[key]) for row in timing) for key in ('load_ns','publication_ns','close_to_publication_ns','retirement_ns')}
   r['ordinary_ns']=statistics.median(int(row['entry_and_call_ns']) for row in rows(run/mode,'ordinary.csv'))
   for key in ('wait_to_admission_ns','registered_source_ns'):r[key]=statistics.median(int(row[key]) for row in rows(run/mode,'registered-timings.csv'))
   summary[run.name][mode]=r
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
