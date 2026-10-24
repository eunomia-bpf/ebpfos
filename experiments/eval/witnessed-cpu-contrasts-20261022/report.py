#!/usr/bin/env python3
"""Signed extra-call costs include the original recipe,loop and test API."""
import argparse,csv,gzip,io,json,math,statistics
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(v):
 v=sorted(v);return dict(median=statistics.median(v),p05=v[math.ceil(len(v)/20)-1],p95=v[math.ceil(19*len(v)/20)-1],nonpositive=sum(x<=0 for x in v))
def report(raw,dest=None):
 raw=Path(raw).absolute();dest=Path(dest or HERE);plan=record(raw/'plan.json.gz');source=raw/'source';original=record(source/'plan.json.gz');state=record(source/'state.json.gz')
 if not state['complete']or len(original['functions'])!=27 or original['counts']!=[0,1,1024,16384]or original['workers']!=[8,16]:raise ValueError('requires complete27-function four-count CPU cohort')
 if original['blocks']!=48 or original['replays']!=16:raise ValueError('source batch population changed')
 if plan['new_KVM_boots']or plan['new_agent_decisions']or plan['new_agent_credit_ns']:raise ValueError('retrospective classification changed')
 rows=[];signed=[]
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 for metric,value in dict(intervals=plan['intervals'],statistics='median averages the middle pair;p05/p95 nearest rank',pairing='same copy/function/arm/workers/block;different sequential count windows',CPU='summed guest task-clock divided by aggregate extra calls;recipe,loop,test API and accounting-read work included;possible host descheduling;not host CPU service time',wall='HPET makespan divided by aggregate extra calls,not individual latency',eligibility='ratios only when all48 native differences are positive;threshold requires compiled differences positive too in all48 blocks of all6 instances;all27 functions remain denominator',interpretation='signed sequential subtraction does not establish additive overhead or isolate a function body',source_run=plan['source_run']).items():add('method',metric=metric,value=value)
 source_counts={r['metric']:r['value']for r in table(source/'report.csv.gz')if r['kind']=='count'}
 for metric in ['KVM_boots','admissions','timed_requests','boundaries','output_checks','source_call_sites']:add('source_count',metric=metric,value=source_counts[metric])
 zero_workers=record(source/'independent-controls.json.gz')['zero_worker_CPU_readings'];add('source_count',metric='zero_worker_CPU_readings',value=zero_workers)
 for copy in [1,2]:
  for fixture,function in original['functions'].items():
   cases=table(source/f'copy-{copy}'/(fixture+'-cases.csv.gz'));index={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
   if len(cases)!=1536 or len(index)!=1536:raise ValueError('incomplete or duplicate timing population')
   for workers in original['workers']:
    requests=workers*original['replays']
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     def values(arm,count):
      group=[index[arm,b,count,workers]for b in range(48)]
      if any(int(r['requests'])!=requests for r in group):raise ValueError('changed request population')
      return [int(r[column])for r in group]
     for low,high in plan['intervals']:
      native=[h-l for h,l in zip(values('native',high),values('native',low))];divisor=requests*(high-low);ns=stats([F(x,divisor)for x in native])
      for arm in original['arms'][1:]:
       compiled=[h-l for h,l in zip(values(arm,high),values(arm,low))];cs=stats([F(x,divisor)for x in compiled]);available=all(x>0 for x in native);positive=available and all(x>0 for x in compiled)
       row=dict(kind='contrast',function=function,copy=copy,arm=arm,workers=workers,clock=clock,low=low,high=high,blocks=48,extra_calls_per_batch=divisor,compiled_median_ns=float(cs['median']),compiled_p05_ns=float(cs['p05']),compiled_p95_ns=float(cs['p95']),compiled_nonpositive=cs['nonpositive'],native_median_ns=float(ns['median']),native_p05_ns=float(ns['p05']),native_p95_ns=float(ns['p95']),native_nonpositive=ns['nonpositive'],ratio_available=int(available),all_positive=int(positive))
       if available:
        ratios=stats([F(c,n)for c,n in zip(compiled,native)]);row.update(ratio_median=float(ratios['median']),ratio_p05=float(ratios['p05']),ratio_p95=float(ratios['p95']))
       rows.append(row)
       for block,(c,n)in enumerate(zip(compiled,native)):signed.append(dict(function=function,copy=copy,arm=arm,workers=workers,clock=clock,low=low,high=high,block=block,compiled_difference_ns=c,native_difference_ns=n,extra_calls=divisor))
 measurements=[r for r in rows if r['kind']=='contrast']
 for workers in original['workers']:
  for clock in ['task-clock','wall']:
   for low,high in plan['intervals']:
    groups={function:[r for r in measurements if r['function']==function and r['workers']==workers and r['clock']==clock and r['low']==low and r['high']==high]for function in original['functions'].values()}
    if any(len(v)!=6 for v in groups.values()):raise ValueError('missing loaded instance')
    for metric in ['ratio_available','all_positive']:add('eligibility',workers=workers,clock=clock,low=low,high=high,metric=metric,value=sum(all(r[metric]for r in v)for v in groups.values()))
    for metric in ['ratio_median','ratio_p95']:
     for percent in [10,25,50]:add('threshold',workers=workers,clock=clock,low=low,high=high,metric=metric,percent=percent,value=sum(all(r['all_positive']and r[metric]<=1+percent/100 for r in v)for v in groups.values()))
 for metric,value in dict(functions=27,contrast_cells=len(measurements),signed_block_pairs=len(signed),new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0).items():add('count',metric=metric,value=value)
 def eligibility(workers,clock):return next(r['value']for r in rows if r['kind']=='eligibility'and r['metric']=='all_positive'and r['workers']==workers and r['clock']==clock and r['low']==1024)
 def thresholds(workers,clock):return '/'.join(str(next(r['value']for r in rows if r['kind']=='threshold'and r['metric']=='ratio_median'and r['workers']==workers and r['clock']==clock and r['low']==1024 and r['percent']==p))for p in [10,25,50])
 def span(clock,label):
  v=[r[label+'_median_ns']for r in measurements if r['clock']==clock and r['low']==1024];return f'{min(v):.3f}–{max(v):.3f}'
 paragraph=f'Median signed guest task-clock differences between 1,024 and 16,384 calls span {span("task-clock","compiled")} ns per additional compiled recipe/loop call versus {span("task-clock","native")} ns native. At eight/sixteen callers, {eligibility(8,"task-clock")}/27 and {eligibility(16,"task-clock")}/27 functions retain positive native and compiled differences in every block of all six instances. Eligible median-ratio counts within 10%/25%/50% native are {thresholds(8,"task-clock")} and {thresholds(16,"task-clock")}; corresponding wall-time counts are {thresholds(8,"wall")} and {thresholds(16,"wall")}. Parallel wall differences divide makespan by aggregate extra calls, not latency. CSV retains all 1,944 clock/interval/instance cells, including zero/one controls, negative differences and unavailable ratios; raw retains 93,312 signed block pairs. Sequential subtraction includes recipe/loop/test-API and accounting variance; it cannot isolate body cost or establish additive overhead. Source two KVM guests retain 2,592 admissions, 15,925,248 timed requests, 221,184 boundaries and 175 zero worker CPU readings. Guest task-clock can include host descheduling; sixteen callers share eight guest CPUs. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. Coverage remains 27/279; zero new KVM runs, agent decisions or credit. [CSV](results.csv); raw `results/{raw.name}/`.\n'

 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode()
 if len(payload)>1_000_000:raise ValueError('CSV exceeds1MB')
 dest.mkdir(parents=True,exist_ok=True);(dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(paragraph)
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(signed[0]),lineterminator='\n');writer.writeheader();writer.writerows(signed)
 for name,data in [('report.csv.gz',payload),('analysis.md.gz',paragraph.encode()),('signed-blocks.csv.gz',stream.getvalue().encode()),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(paragraph,end='');return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw,a.report_dir)
