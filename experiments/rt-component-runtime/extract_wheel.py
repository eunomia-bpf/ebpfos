#!/usr/bin/env python3
"""Extract original timer-wheel calls and compiled component switching in KVM."""
import argparse,csv,gzip,io,json,re,statistics,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attempts',nargs='+',type=Path,required=True);a=p.parse_args()
 baseline=ROOT/'results/rt-time-prepared-abort-20261013-01';checks=[];results=[];verifier=[];programs=[];timings=[];contexts=[];traces=[];attempts=[]
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv')
 for name in streams:
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name) and raw(a.run/'compiled',name);check(a.run,name,len(rows(a.run/'compiled',name)),'complete native/eBPF stream')
 prior_streams=streams+('migrations.csv','arrivals.csv','arrival-verdict.csv','load-failures.csv','load-failure-verdict.csv','prepared-aborts.csv','prepared-abort-verdict.csv')
 for name in prior_streams:
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'fresh complete preceding time native/eBPF and retained stream')
 for run in (a.run,a.regression):
  context=json.loads(raw(run,'context.json'))
  if context.get('wheel'):
   # Retain the first recipe's unused time-option label instead of treating it as wheel input.
   context['unused_default_time_unit']=context.pop('unit');context['retained_selected_input']=str(run/'source-input.bc.gz')
  contexts.append(dict(run=run.name,**context))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   verdict=rows(guest,'verdict.csv')[0];assert verdict['failures']=='0';results.append(dict(run=run.name,mode=mode,**verdict))
   expected=9 if run==a.run else 17
   data=rows(guest,'programs.csv');assert len(data)==len({r['program_id'] for r in data})==expected and len({r['map_id'] for r in data})==(1 if run==a.run else 2);programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   assert len(list(guest.glob('component-*-verifier.log.gz')))==expected
   for name in ('timings.csv','ordinary.csv'):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert count and count[2]=='1000000';verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel BusyBox activity; component entries remain private'))
   if run==a.run:
    assert {k:int(v) for k,v in verdict.items()}==dict(loads=9,closes=9,publications=9,source_calls=144,held_calls=8,refusals=49,rollbacks=8,failures=0)
 context=json.loads(raw(a.run,'context.json'));assert context['wheel'] and context['source_symbol']=='calc_wheel_index' and context['effects'] and not context['layout']
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==144 and sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 assert len({(r['trial'],r['iteration']) for r in cases})==144 and all(r['before']==r['after']==r['variant'] and r['bucket_expiry']==r['owned_bucket_expiry'] and r['index']==r['owned_index'] for r in cases)
 assert all(0<=int(r['index'])<576 for r in cases)
 assert {int(r['index'])//64 for r in cases}==set(range(9))
 assert any((int(r['expires'])-int(r['clock']))%(1<<64)==(1<<63) for r in cases) and any(int(r['expires'])<int(r['clock']) for r in cases)
 ownership=rows(a.run/'compiled','ownership.csv');effects=rows(a.run/'compiled','effects.csv');assert len(ownership)==34 and len(effects)==136
 for trial in range(8):
  e={r['event']:r for r in ownership if r['trial']==str(trial)};held=e['held_refuses'];rolled=e['partial_rollback'];published=e['published'];retired=e['retired']
  assert held['closed']==held['holder0']=='1' and held['binding']==str(trial+1)
  assert rolled['binding']==held['binding'] and rolled['closed']=='1' and rolled['holder0']==rolled['holder1']=='0' and rolled['bucket_expiry']==held['bucket_expiry'] and rolled['index']==held['index']
  assert published['binding']==str(trial+2) and published['closed']=='0' and published['bucket_expiry']==held['bucket_expiry'] and published['index']==held['index']
  assert retired['holder0']==retired['holder1']=='0'
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)];assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(trial+2) and r['ledger_state']=='2' and r['applied']=='2' for r in selected)
 assert ownership[-1]['binding']==ownership[-1]['handle0']==ownership[-1]['handle1']=='0'
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==288 and sum(r['event']=='executing' and r['slot']=='0' for r in entries)==72 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==72
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');final=retained_work_members(a.run,objects+('workload',));previous=retained_work_members(baseline,objects+('workload',));regression=retained_work_members(a.regression,objects+('workload',))
 for name in objects:
  assert executable(regression[name])==executable(previous[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding time executable')
 assert final['workload']==previous['workload']==regression['workload'];check(a.run,'workload',128,'unchanged BusyBox workload producer')
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native').exists() and not (run/'compiled').exists()
  diagnostic=next(x for x in raw(run,'failure.log').splitlines() if x.startswith('RuntimeError:'));attempts.append(dict(run=run.name,scope='host preparation; no KVM',diagnostic=diagnostic))
 # The last failed build emitted every object; fixing C++ type tags changes no eBPF.
 failed=retained_work_members(a.attempts[-1],objects)
 for name in objects:
  assert executable(failed[name])==executable(final[name]);check(a.attempts[-1],name,len(executable(final[name])),'unchanged emitted executable after controller type-tag correction')
 with tarfile.open(ROOT/'results/wk-history/wk-20261013T184705Z.tar.gz') as t:
  records=[json.loads(x) for x in gzip.decompress(t.extractfile('per-function.jsonl.gz').read()).decode().splitlines()];selected=next(r for r in records if r['function']=='calc_wheel_index');assert selected['compiled'] and selected['admitted'] and selected['closure_complete']
  table=list(csv.DictReader(io.StringIO(gzip.decompress(t.extractfile('functions.tsv.gz').read()).decode()),delimiter='\t'));function=next(r for r in table if r['function']=='calc_wheel_index');assert function['id']=='6291' and function['callees']=='' and function['assembly']=='0' and function['indirect']=='0'
 trace=next(r for r in csv.DictReader(open(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv'),delimiter='\t') if r['function']=='calc_wheel_index');assert trace['events']=='5'
 output=dict(selection=[dict({'run':'wk-20261013T184705Z',**selected,**function,**trace})],context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,attempts=attempts,cases=cases,ownership=ownership,effects=effects,entries=entries,held=rows(a.run/'compiled','held.csv'),contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)])
 for name,data in output.items():write(HERE/('wheel-component-'+name+'.csv'),data)
 medians={mode:{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')} for mode in ('native','compiled')}
 ordinary={mode:statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000 for mode in ('native','compiled')}
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=144,medians_us=medians,ordinary_us=ordinary,levels=sorted({int(r['index'])//64 for r in cases})),indent=2))
if __name__=='__main__':main()
