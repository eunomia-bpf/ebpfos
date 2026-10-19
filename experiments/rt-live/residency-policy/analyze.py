#!/usr/bin/env python3
"""Read real common-pipeline outputs, retaining every declared policy window."""
import argparse,csv,gzip,json,math,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
from runtime.measurement import table
from runtime.task_cohort import collect
from runtime.policy_comparison import uniform_comparisons
def rows(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--runs',nargs='+',default=['observed','cost','cost-repeat']);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 processes=[];jobs=[];windows=[];distributions=[];commands=[];clocks=[];comparisons=[];total_checks=0
 for run in a.runs:
  root=a.raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
  assert ('observer.o'in plan['files'])==(run=='observed')
  for session in range(2):
   req=[json.loads(x)for x in gzip.decompress((root/f'session-{session}-requests.jsonl.gz').read_bytes()).splitlines()]
   reply=[json.loads(x)for x in gzip.decompress((root/f'compiled/session-{session}/commands.jsonl.gz').read_bytes()).splitlines()]
   assert reply[-1]['active']==[]and reply[-1]['history_depth']==0
   commands.extend(dict(run=run,session=session,command=i,request=json.dumps(c),reply=json.dumps(r))for i,(c,r)in enumerate(zip(req,reply)))
  phases=[x['compiled'][3:-4]for x in plan['compare']if x['compiled'].startswith('g0-')]
  for arm in ['native','compiled']:
   identities=set()
   for phase in phases:
    span=[];pfns=set()
    for g in range(2):
     d=root/arm;r=rows(d/f'memory-{g}-{phase}-process.csv.gz')[0];local=rows(d/f'memory-{g}-{phase}-jobs.csv.gz');n=int(r['jobs'])
     assert int(r['pid'])==int(r['pgrp'])>0 and r['errors']=='0'and len(local)==n
     assert [int(x['job'])for x in local]==list(range(n))and all(x['errors']=='0'and int(x['elapsed_ns'])>0 for x in local)
     policy=phase.split('-',1)[1];eager=int(policy=='eager'or(policy=='mixed'and g==0)or(policy=='reverse'and g==1))
     assert int(r['eager'])==eager
     assert int(r['present_before'])==(4096 if r['eager']=='1'else 0)
     assert int(r['present_after'])>0 and(int(r['present_after'])==4096 if not g or r['eager']=='1'else int(r['present_after'])<4096)
     pfns.add(int(r['pfn']));identities.add((r['device'],r['inode']));assert int(r['inode'])>0
     begin,end=int(r['begin_ns']),int(r['end_ns']);assert end>begin;span.append((begin,end));total_checks+=int(r['checks'])
     processes.append(dict(run=run,arm=arm,phase=phase,**r));jobs.extend(dict(run=run,arm=arm,phase=phase,group=g,**x)for x in local)
     times=sorted(int(x['elapsed_ns'])for x in local)
     distributions.append(dict(run=run,arm=arm,phase=phase,group=g,jobs=n,median_ns=statistics.median(times),p95_ns=times[math.ceil(.95*n)-1],p99_ns=times[math.ceil(.99*n)-1],max_ns=max(times),minor_faults=sum(int(x['minor_faults'])for x in local)))
    assert len(pfns)==1 and next(iter(pfns))>0
    assert min(x[1]for x in span)>max(x[0]for x in span)
    windows.append(dict(run=run,arm=arm,phase=phase,makespan_ns=max(x[1]for x in span)-min(x[0]for x in span),overlap_ns=min(x[1]for x in span)-max(x[0]for x in span)))
   assert len(identities)==1
   read=lambda n:gzip.decompress((root/arm/(n+'.gz')).read_bytes()).decode().strip()
   clocks.append(dict(run=run,arm=arm,before=read('clock-before'),after=read('clock-after'),version=read('version'),launch_rc=read('launch.rc')))
  comparisons.extend(dict(run=run,**r)for r in json.loads(gzip.decompress((root/'differential.json.gz').read_bytes())))
 cost=[r for r in windows if r['run']!='observed']
 if cost:
  mixed=[r for r in cost if r['arm']=='compiled'and r['phase']in ['02-mixed','05-mixed']]
  controls=[r for r in cost if r['phase']in ['00-demand','01-eager','04-demand','06-eager','07-native']]
  benefit=dict(mixed_windows=len(mixed),uniform_windows=len(controls),worst_mixed_ns=max(r['makespan_ns']for r in mixed),best_uniform_ns=min(r['makespan_ns']for r in controls))
  benefit['all_mixed_beat_all_declared_uniforms']=benefit['worst_mixed_ns']<benefit['best_uniform_ns'];benefit['worst_mixed_over_best_uniform']=benefit['worst_mixed_ns']/benefit['best_uniform_ns']
  table(a.out,'benefit',[benefit])
  comparisons_by_policy=[]
  for run in sorted({r['run']for r in cost}):comparisons_by_policy.extend(uniform_comparisons(processes,windows,run,['demand','eager','native'],mixed_policies=['mixed','reverse']))
  table(a.out,'uniform-comparisons',comparisons_by_policy)
 summary=dict(boots=2*len(a.runs),transactions=len(jobs),checks=total_checks,external_comparisons=len(comparisons),functions=1,new_linked_names=0,scope='Linux helper-mediated eager/deferred residency policy; not independent compiled allocator algorithms or unchanged eager-hint semantics')
 for name,data in [('processes',processes),('jobs',jobs),('windows',windows),('distributions',distributions),('commands',commands),('clocks',clocks),('differentials',comparisons),('summary',[dict(metric=k,value=v)for k,v in summary.items()])]:table(a.out,name,data)
 if 'observed'in a.runs:collect(a.raw/'observed',a.out/'live')
 print(json.dumps(summary));print(json.dumps(benefit)if cost else'no cost credit')
if __name__=='__main__':main()
