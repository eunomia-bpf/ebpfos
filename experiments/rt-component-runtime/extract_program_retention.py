#!/usr/bin/env python3
"""Extract single-program migration retention and its separate KVM differential."""
import argparse,csv,gzip,io,json,re,statistics
from pathlib import Path
from run_minmax import ROOT,HERE,retained_blob,retained_work_members

def raw(root,name):
 p=root/(name+'.gz')
 return gzip.decompress(p.read_bytes()).decode() if p.exists() else ''
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(path,data):
 fields=list(dict.fromkeys(k for row in data for k in row))
 with path.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
 if path.stat().st_size>1000000:raise RuntimeError('extract exceeds 1 MB: '+str(path))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--counterexample',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 verdicts=[];checks=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];attempts=[];contexts=[]
 primary=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','retention.csv','retention-verdict.csv')
 regression=primary[:7]+('arrivals.csv','arrival-verdict.csv')
 for run,kind,streams,rc in ((a.run,'fixed',primary,'0'),(a.counterexample,'old-wrapper',('retention.csv','retention-verdict.csv'),'12'),(a.regression,'arrivals-regression',regression,'0')):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**{key:context[key] for key in ('image','image_sha256','compiler','program_retention','unsafe_retention','scope')}))
  for stream in streams:
   if not raw(run/'native',stream) or raw(run/'native',stream)!=raw(run/'compiled',stream):raise RuntimeError('differential mismatch: '+str(run/stream))
   checks.append(dict(run=run.name,stream=stream,native_rows=len(rows(run/'native',stream)),compiled_rows=len(rows(run/'compiled',stream)),comparison='complete unprojected stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode
   if raw(guest,'control.rc').strip()!=rc or raw(guest,'workload.rc').strip()!=('143' if rc=='12' else '0'):raise RuntimeError('KVM failed: '+str(guest))
   for stream in (('retention-verdict.csv',) if rc=='12' else ('verdict.csv','effect-verdict.csv','migration-verdict.csv')+(('retention-verdict.csv',) if kind=='fixed' else ('arrival-verdict.csv',))):
    data=rows(guest,stream);assert len(data)==1 and data[0]['failures']=='0'
    verdicts.append(dict(run=run.name,mode=mode,stream=stream,control_rc=rc,workload_rc=raw(guest,'workload.rc').strip(),**data[0]))
   metadata.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
   for stream in ('timings.csv','retention-timings.csv'):
    times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
 fixed=rows(a.run/'compiled','retention.csv');assert len(fixed)==96
 for trial in range(8):
  for publishing in (False,True):
   held=next(r for r in fixed if r['trial']==str(trial) and r['event']==('publication_held' if publishing else 'abort_held'));position=fixed.index(held);group=fixed[position:position+6]
   assert int(held['phase'])==(5 if publishing else 4) and held['reference_state']=='3' and held['generation']==held['token'] and held['closed']=='1' and held['completed']=='1'
   assert held['error']==('0' if publishing else '-5')
   for refusal in group[1:5]:
    assert refusal['result']==('-22' if refusal['event']=='restart_refused' else '-16')
    assert {k:v for k,v in refusal.items() if k not in ('event','result')}=={k:v for k,v in held.items() if k not in ('event','result')}
   terminal=group[-1];assert terminal['event']==('publication_retained' if publishing else 'abort_retained')
   assert int(terminal['generation'])==int(held['token'])+1 and terminal['reference_state']==('2' if publishing else '1') and terminal['phase']==('3' if publishing else '2') and terminal['result']==('0' if publishing else '-5')
   assert terminal['binding']==(terminal['handle'] if publishing else held['binding']) and terminal['closed']==('0' if publishing else '1')
   for key in ('old_storage','new_storage'):assert terminal[key]==held[key]
 negative=rows(a.counterexample/'compiled','retention.csv');assert len(negative)==5
 new=negative[2];old=negative[3];refused=negative[4]
 assert new['event']=='new_transaction' and old['event']=='old_retention_overwrites_new' and new['reference_state']=='3' and old['reference_state']=='1'
 assert int(new['token'])==int(negative[0]['token'])+2 and new['phase']==old['phase']=='1' and new['generation']==old['generation']==new['token'] and refused['result']=='-116'
 assert {k:v for k,v in new.items() if k not in ('event','result','reference_state')}=={k:v for k,v in old.items() if k not in ('event','result','reference_state')}
 for run in a.attempts:
  error=raw(run,'failure.log');assert error
  for mode in ('native','compiled'):assert not (run/mode/'control.rc.gz').exists()
  attempts.append(dict(run=run.name,stage='host build; no guest',diagnostic=next(line for line in error.splitlines() if line.startswith('RuntimeError:'))))
 # The source providers are restored unchanged; compare the actual bytes.
 import hashlib
 providers=[]
 for run in (a.run,a.counterexample,a.regression):
  current=retained_work_members(run,('v1.o','v2.o'))
  for version in (1,2):
   name=f'v{version}.o';baseline=gzip.decompress(retained_blob(ROOT/'results/rt-busybox-pcpu-20261012-03',name+'.gz'));assert current[name]==baseline
   providers.append(dict(run=run.name,version=version,source_object_sha256=hashlib.sha256(current[name]).hexdigest(),comparison='byte-identical to selected version from earlier allocator run'))
 outputs={'results':verdicts,'differential':checks,'verifier':admission,'programs':metadata,'timings':times,'ordinary':ordinary,'trace':traces,'attempts':attempts,'context':contexts,'providers':providers,'commands':fixed,'counterexample':negative}
 for source,suffix in (('cases.csv','cases'),('migrations.csv','migrations'),('effects.csv','effects'),('policy.csv','policy'),('inflight.csv','inflight')):outputs[suffix]=rows(a.run/'compiled',source)
 outputs['regression-arrivals']=rows(a.regression/'compiled','arrivals.csv')
 for name,data in outputs.items():write(a.to/('program-retention-'+name+'.csv'),data)
 summary={'fixed_rows':len(fixed),'negative_rows':len(negative),'differential_streams':len(checks),'source_calls_per_fixed_guest':272,'old_token':negative[0]['token'],'new_token':new['token']}
 for mode in ('native','compiled'):
  timing=rows(a.run/mode,'timings.csv');summary[mode]={key:statistics.median(int(r[key]) for r in timing) for key in ('load_ns','publication_ns','close_to_publication_ns','retirement_ns')}
  summary[mode]['ordinary_ns']=statistics.median(int(r['entry_and_call_ns']) for r in rows(a.run/mode,'ordinary.csv'))
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
