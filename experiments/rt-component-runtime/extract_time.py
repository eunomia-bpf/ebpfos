#!/usr/bin/env python3
"""Extract original time-record component execution and whole-call switching in KVM."""
import argparse,gzip,json,re,statistics,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable
from extract_owner_effect_removal import BASE,OWNER,EFFECTS,REMOVAL

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--first',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);a=p.parse_args()
 checks=[];results=[];metadata=[];admission=[];contexts=[];times=[];attempts=[];traces=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv')
 for run in (a.first,a.run):
  contexts.append(dict(run=run.name,**json.loads(raw(run,'context.json'))))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream);checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   result=rows(guest,'verdict.csv')[0];assert {k:int(v) for k,v in result.items()}==dict(loads=9,closes=9,publications=9,source_calls=144,held_calls=8,refusals=41,failures=0);results.append(dict(run=run.name,mode=mode,**result))
   cases=rows(guest,'cases.csv');assert len(cases)==144 and all(r['before']==r['after']==r['variant'] for r in cases)
   assert sum(int(r['iteration']) in range(1,129) for r in cases)==128 and sum(r['iteration']=='0' for r in cases)==8 and sum(int(r['iteration'])>=1000 for r in cases)==8
   assert all(0<=int(r['result_nanoseconds'])<1000000000 and r['result_seconds']==r['owned_seconds'] and r['result_nanoseconds']==r['owned_nanoseconds'] for r in cases)
   programs=rows(guest,'programs.csv');assert len(programs)==9 and len({r['program_id'] for r in programs})==9 and len({r['map_id'] for r in programs})==1;metadata.extend(dict(run=run.name,mode=mode,**r) for r in programs)
   for stream in ('timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for log in guest.glob('*verifier.log.gz'):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert count and count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();count=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines());traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=count,scope='separate native kernel trace, not component replacement'))
  ownership=rows(run/'compiled','ownership.csv');assert len(ownership)==26
  for trial in range(8):
   e={r['event']:r for r in ownership if r['trial']==str(trial)};held=e['held_refuses'];published=e['published'];retired=e['retired'];assert held['closed']=='1' and held['holder0']=='1' and held['binding']==str(trial+1)
   assert published['binding']==retired['binding']==str(trial+2) and published['closed']==retired['closed']=='0' and published['holder0']==retired['holder0']=='0'
   held_call=next(r for r in cases if r['trial']==str(trial) and r['iteration']=='0');post=next(r for r in cases if r['trial']==str(trial) and int(r['iteration'])>=1000)
   assert published['seconds']==held_call['owned_seconds'] and published['nanoseconds']==held_call['owned_nanoseconds'];assert retired['seconds']==post['owned_seconds'] and retired['nanoseconds']==post['owned_nanoseconds']
  assert ownership[-1]['event']=='removed' and ownership[-1]['binding']=='0' and ownership[-1]['seconds']=='-4' and ownership[-1]['nanoseconds']=='999999999'
 for stream in streams:
  assert raw(a.first/'compiled',stream)==raw(a.run/'compiled',stream);checks.append(dict(run=a.run.name,stream=stream,rows=len(rows(a.run/'compiled',stream)),comparison='complete first/final time workflow unchanged',verdict='pass'))
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');first=retained_work_members(a.first,objects);final=retained_work_members(a.run,objects)
 for name in objects:assert executable(first[name])==executable(final[name]);checks.append(dict(run=a.run.name,stream=name,rows=len(executable(final[name])),comparison='unchanged executable sections with timing and CPU placement',verdict='pass'))
 baseline=ROOT/'results/rt-owner-effect-removal-20261013-01'
 for stream in BASE+OWNER+EFFECTS+REMOVAL:
  assert raw(a.regression/'native',stream)==raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream) and raw(baseline/'compiled',stream);checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='fresh full preceding accounting native/eBPF and retained stream',verdict='pass'))
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';result=rows(guest,'registered-input-verdict.csv')[0];assert result['failures']=='0' and result['accepted']==result['completed']=='153' and result['source_calls']=='354';results.append(dict(run=a.regression.name,mode=mode,**result))
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native/control.rc.gz').exists();attempts.append(dict(run=run.name,scope='host preparation; no KVM guest',diagnostic=next(x for x in raw(run,'failure.log').splitlines() if x.startswith('RuntimeError:'))))
 with tarfile.open(ROOT/'results/wk-history/wk-20261013T140427Z.tar.gz','r:gz') as t:
  verdicts=[json.loads(x) for x in gzip.decompress(t.extractfile('per-function.jsonl.gz').read()).decode().splitlines()];selected=next(r for r in verdicts if r['function']=='set_normalized_timespec64');assert selected['compiled'] and selected['admitted'] and selected['closure_complete']
 output=dict(selection=[dict(run='wk-20261013T140427Z',**selected)],context=contexts,results=results,differential=checks,programs=metadata,verifier=admission,timings=times,trace=traces,attempts=attempts,cases=rows(a.run/'compiled','cases.csv'),ownership=rows(a.run/'compiled','ownership.csv'),held=rows(a.run/'compiled','held.csv'),contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)])
 for name,data in output.items():write(HERE/('time-component-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=144,source_functions=1,source_call_medians_us={mode:statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000 for mode in ('native','compiled')},medians_us={mode:{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
