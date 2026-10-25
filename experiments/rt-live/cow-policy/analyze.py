#!/usr/bin/env python3
"""Read fixed COW/hash cohorts; retain all jobs, tails and uniform alternatives."""
import argparse,csv,gzip,json,math,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write
from runtime.process.policy_comparison import uniform_comparisons

def read_table(root,arm,name):return list(csv.DictReader(gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--observed',default='observed-counted');p.add_argument('--priced',nargs='+',default=['observed-fixed','cost','default-final']);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 processes=[];jobs=[];windows=[];tails=[];clocks=[];comparisons=[]
 for run in [a.observed,*a.priced]:
  root=a.raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
  assert ('observer.o'in plan['files'])==(run==a.observed)
  for arm in ['native','compiled']:
   local=[];pfns=set()
   for group in range(2):
    rows=read_table(root,arm,f'process-{group}.csv');assert len(rows)==8 and len({r['pid']for r in rows})==1
    assert all(r['pid']==r['pgrp']and int(r['pid'])>0 for r in rows)
    data=read_table(root,arm,f'jobs-{group}.csv');expected_jobs=16 if not group else 256
    assert len(data)==8*expected_jobs
    for r in data:assert r['errors']=='0'and int(r['elapsed_ns'])>0
    jobs.extend(dict(run=run,arm=arm,group=group,**r)for r in data)
    for index,r in enumerate(rows):
     phase=r['phase'];assert int(phase[:2])==index and int(r['group'])==group and int(r['jobs'])==expected_jobs and r['errors']=='0'
     eager=int(index in [1,6]or(index in [2,5]and group==0)or(index==3 and group==1));assert int(r['eager'])==eager
     assert int(r['exclusive_before'])==0 and int(r['exclusive_after'])==(4096 if eager else 0)
     assert (r['probe_pfn']!=r['shared_pfn'])if eager else(r['probe_pfn']==r['shared_pfn'])
     assert int(r['shared_pfn'])>0;pfns.add(r['shared_pfn'])
     part=[x for x in data if x['phase']==phase];assert len(part)==expected_jobs and [int(x['job'])for x in part]==list(range(expected_jobs))
     assert int(r['digest'])==sum(int(x['digest'])+int(x['job'])for x in part)%(1<<64)
     times=sorted(int(x['elapsed_ns'])for x in part)
     tails.append(dict(run=run,arm=arm,group=group,phase=phase,jobs=expected_jobs,median_ns=statistics.median(times),p95_ns=times[math.ceil(.95*expected_jobs)-1],p99_ns=times[math.ceil(.99*expected_jobs)-1],max_ns=times[-1],minor_faults=sum(int(x['minor_faults'])for x in part)))
     row=dict(run=run,arm=arm,**r);processes.append(row);local.append(row)
   assert len(pfns)==1
   for phase in sorted({r['phase']for r in local}):
    part=[r for r in local if r['phase']==phase];assert len(part)==2
    starts=[int(r['begin_ns'])for r in part];ends=[int(r['end_ns'])for r in part]
    assert all(e>s for e,s in zip(ends,starts))
    overlap=min(ends)-max(starts);assert overlap>0
    windows.append(dict(run=run,arm=arm,phase=phase,makespan_ns=max(ends)-min(starts),overlap_ns=overlap))
   scalar=lambda name:gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().strip()
   clocks.append(dict(run=run,arm=arm,launch_rc=scalar('launch.rc'),clock_before=scalar('clock-before'),clock_after=scalar('clock-after'),version=scalar('version')))
  comparisons.extend(dict(run=run,**r)for r in json.loads(gzip.decompress((root/'differential.json.gz').read_bytes())))
 _,metrics=collect(a.raw/a.observed,a.out/'live')
 counts=read_table(a.raw/a.observed,'compiled','session-0/call-counts-pid.csv')
 counted_jobs=[r for r in jobs if r['run']==a.observed and r['arm']=='compiled'];joined=[];seen=set()
 for r in counted_jobs:
  index=int(r['phase'][:2]);expected=0 if index==7 else 2 if(index in [1,6]or(index in [2,5]and r['group']==0)or(index==3 and r['group']==1))else 1
  found=[x for x in counts if x['pid']==r['pid']and int(x['calls'])>0]
  assert len(found)==(1 if expected else 0)
  if found:assert int(found[0]['version'])==expected and found[0]['calls']=='1';seen.add(r['pid'])
  joined.append(dict(phase=r['phase'],group=r['group'],job=r['job'],pid=r['pid'],expected_version=expected,observed_version=found[0]['version']if found else 0,calls=found[0]['calls']if found else 0))
 assert metrics['positive_compiled_calls']==1918 and len(seen)==1904
 diagnostics=[r for r in counts if int(r['calls'])and r['pid']not in seen];assert len(diagnostics)==14 and all(r['calls']=='1'for r in diagnostics)
 contrasts=[]
 for run in a.priced:contrasts.extend(uniform_comparisons(processes,windows,run,['demand','eager','native'],mixed_policies=['mixed','reverse']))
 priced=[r for r in windows if r['run']in a.priced];mixed=[r for r in priced if r['arm']=='compiled'and r['phase'].endswith('-mixed')];uniform=[r for r in priced if any(r['phase'].endswith('-'+s)for s in ['demand','eager','native'])]
 benefit=dict(mixed_windows=len(mixed),uniform_windows=len(uniform),worst_mixed_ns=max(r['makespan_ns']for r in mixed),best_uniform_ns=min(r['makespan_ns']for r in uniform));benefit['worst_mixed_over_best_uniform']=benefit['worst_mixed_ns']/benefit['best_uniform_ns'];benefit['all_mixed_beat_all_declared_uniforms']=benefit['worst_mixed_ns']<benefit['best_uniform_ns']
 for name,data in [('processes',processes),('windows',windows),('distributions',tails),('uniform-comparisons',contrasts),('benefit',[benefit]),('clocks',clocks),('differentials',comparisons),('job-engagement',joined),('diagnostic-counts',diagnostics),('summary',[dict(eligible_boots=2*(1+len(a.priced)),application_jobs=len(jobs),jobs_per_guest=2176,observed_compiled_calls=1918,observed_compiled_timed_jobs=1904,observed_diagnostic_calls=14,functions=1,new_linked_names=0,scope='helper-mediated eager/deferred residency policies;not independent compiled allocator algorithms')])]:write(a.out/(name+'.csv'),data)
 for run in [a.observed,*a.priced]:write(a.out/('jobs-'+run+'.csv'),[r for r in jobs if r['run']==run])
 old_jobs=a.out/'jobs.csv'
 if old_jobs.exists():old_jobs.unlink()
 print(json.dumps(metrics));print(json.dumps(benefit))
if __name__=='__main__':main()
