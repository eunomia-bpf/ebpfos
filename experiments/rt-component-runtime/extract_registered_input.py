#!/usr/bin/env python3
"""Extract accepted-input and registered-entry ownership in separate KVM runs."""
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
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--counterexample',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--entry-regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--prior',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 verdicts=[];checks=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];attempts=[];contexts=[];providers=[];inputs=[];entries=[]
 base=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','registered.csv','registered-verdict.csv')
 final_streams=base+('registered-inputs.csv','registered-input-verdict.csv')
 cohorts=[(a.run,'fixed',final_streams,'0'),(a.counterexample,'separate-tickets',('registered.csv','registered-inputs.csv','registered-input-verdict.csv'),'12'),(a.regression,'journal-retention',final_streams+('retention.csv','retention-verdict.csv'),'0'),(a.entry_regression,'registered-entry-regression',base,'0')]
 for run in a.prior:
  context=json.loads(raw(run,'context.json'));cohorts.append((run,'earlier passing input control',final_streams+(('retention.csv','retention-verdict.csv') if context['program_retention'] else ()),'0'))
 for run,kind,streams,rc in cohorts:
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**{key:context[key] for key in ('image','image_sha256','compiler','registered_arrivals','unsafe_registered_arrivals','registered_entry','program_retention','scope')}))
  for stream in streams:
   if not raw(run/'native',stream) or raw(run/'native',stream)!=raw(run/'compiled',stream):raise RuntimeError('differential mismatch: '+str(run/stream))
   checks.append(dict(run=run.name,stream=stream,native_rows=len(rows(run/'native',stream)),compiled_rows=len(rows(run/'compiled',stream)),comparison='complete unprojected stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==rc and raw(guest,'workload.rc').strip()==('143' if rc=='12' else '0')
   streams_verdict=('registered-input-verdict.csv',) if rc=='12' else ('verdict.csv','effect-verdict.csv','migration-verdict.csv','registered-verdict.csv')+(('registered-input-verdict.csv',) if context['registered_arrivals'] else ())+(('retention-verdict.csv',) if context['program_retention'] else ())
   for stream in streams_verdict:
    data=rows(guest,stream);assert len(data)==1 and data[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,control_rc=rc,workload_rc=raw(guest,'workload.rc').strip(),**data[0]))
   cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases);assert actual==(4 if rc=='12' else 288)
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
  data=rows(run/'compiled','registered-inputs.csv');assert len(data)==143
  for trial in range(8):
   cohort=[r for r in data if r['trial']==str(trial)];e={r['event']:r for r in cohort};accepted=e['accepted_before_switch'];pending=e['registered_input_pending'];fresh=e['same_input_reclaimed_with_fresh_selection'];returned=e['actual_source_returned_before_finish'];done=e['registered_input_completed']
   assert accepted['state']=='1' and accepted['claimant']=='0'
   for event in ('held_before_registered_reservation','closed_input_preserved','input_survives_copied_cancellation_preparation','input_survives_cancellation','input_survives_registration_rollback','input_survives_layout_publication'):
    assert e[event]['input_storage']==accepted['input_storage'] and e[event]['state']=='1' and e[event]['claimant']=='0'
   assert pending['state']=='2' and pending['holder']=='4' and pending['claimant']==pending['ticket']==pending['result']
   deferred=e['registered_input_returned_to_waiting'];assert deferred['state']=='1' and deferred['claimant']=='0' and deferred['holder']=='0' and deferred['target']=='0'
   assert e['deferred_input_still_waits']['input_storage']==deferred['input_storage'] and e['deferred_input_still_waits']['result']=='-11'
   assert fresh['state']=='2' and fresh['holder']=='4' and fresh['claimant']==fresh['ticket']==fresh['result'] and int(fresh['ticket'])>int(pending['ticket'])
   assert fresh['acceptance']==pending['acceptance']==accepted['acceptance']
   assert e['relinquished_finish_refused']['result']=='-116' and e['relinquished_finish_refused']['input_storage']==fresh['input_storage']
   assert e['executing_input_cannot_defer']['result']=='-16' and e['executing_input_cannot_defer']['state']=='2' and e['executing_input_cannot_defer']['holder']=='1'
   assert returned['claimant']==returned['ticket']==fresh['ticket'] and returned['holder']=='1' and int(returned['source_calls'])==int(fresh['source_calls'])+2
   assert done['state']=='3' and done['holder']=='0' and done['claimant']==done['ticket']==fresh['ticket']
   assert e['duplicate_input_finish_refused']['input_storage']==done['input_storage'] and e['duplicate_input_finish_refused']['execution_storage']==done['execution_storage'] and e['duplicate_input_finish_refused']['result']=='-114'
   for event in cohort:assert event['acceptance']==accepted['acceptance']
   if trial:assert e['old_acceptance_refused']['result']=='-116' and e['old_acceptance_refused']['input_storage']==accepted['input_storage']
  inputs.extend(dict(run=run.name,**r) for r in data);entries.extend(dict(run=run.name,**r) for r in rows(run/'compiled','registered.csv'))
 negative=rows(a.counterexample/'compiled','registered-inputs.csv');last=negative[-1]
 assert last['event']=='actual_source_returned_pair_cannot_finish' and last['state']=='2' and last['holder']=='1' and last['claimant']!=last['ticket'] and last['result']=='-116' and last['source_calls']=='4'
 counter=rows(a.counterexample/'compiled','registered-input-verdict.csv')[0];assert counter['input_claimant']=='25' and counter['execution_ticket']=='23' and counter['acceptance']=='7'
 for run in a.attempts:
  error=raw(run,'failure.log');assert error
  assert not any((run/mode/'control.rc.gz').exists() for mode in ('native','compiled'))
  attempts.append(dict(run=run.name,stage='host build; no guest',diagnostic=next(line for line in error.splitlines() if line.startswith('RuntimeError:'))))
 outputs={'results':verdicts,'differential':checks,'verifier':admission,'programs':metadata,'timings':times,'ordinary':ordinary,'trace':traces,'attempts':attempts,'context':contexts,'providers':providers,'inputs':inputs,'entries':entries,'counterexample':negative}
 for source,suffix in (('cases.csv','cases'),('migrations.csv','migrations'),('effects.csv','effects'),('policy.csv','policy'),('inflight.csv','inflight')):outputs[suffix]=rows(a.run/'compiled',source)
 outputs['retention']=rows(a.regression/'compiled','retention.csv')
 for name,data in outputs.items():write(a.to/('registered-input-'+name+'.csv'),data)
 summary={'final_input_records':len(inputs),'final_entry_records':len(entries),'negative_records':len(negative),'differential_streams':len(checks),'source_calls_per_guest':288}
 for run in (a.run,a.regression,a.entry_regression):
  summary[run.name]={}
  for mode in ('native','compiled'):
   timing=rows(run/mode,'timings.csv');r={key:statistics.median(int(row[key]) for row in timing) for key in ('load_ns','publication_ns','close_to_publication_ns','retirement_ns')}
   r['ordinary_ns']=statistics.median(int(row['entry_and_call_ns']) for row in rows(run/mode,'ordinary.csv'))
   for key in ('wait_to_admission_ns','registered_source_ns'):r[key]=statistics.median(int(row[key]) for row in rows(run/mode,'registered-timings.csv'))
   summary[run.name][mode]=r
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
