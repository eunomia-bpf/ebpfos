#!/usr/bin/env python3
"""Keep ratios of means, paired tails and separate time quantiles distinct."""
import argparse,collections,csv,gzip,io,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
METRICS=['ratio_means','paired_batch_ratio_median','paired_batch_ratio_p95','separate_batch_p95_ratio','paired_block_ratio_median','paired_block_ratio_p95','separate_block_p95_ratio']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def p95(v):return sorted(v)[math.ceil(.95*len(v))-1]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];exact={};sources={};guests=jobs_checked=timed_jobs=CRC_checks=source_requests=0
 for group,source in plan['groups'].items():
  state=record(raw/group/'state.json.gz');protocol=record(raw/group/'plan.json.gz');source_rows=table(raw/group/'report.csv.gz');counts={r['metric']:r['value']for r in source_rows if r['kind']=='count'}
  if not state['complete']or not protocol['balanced_subsets']:raise ValueError('source is incomplete or uses old fixed-prefix placement')
  guests+=state['KVM_boots'];CRC_checks+=int(counts['CRC_boundaries']);sources[group]=source_rows;rows.append(dict(kind='source_cohort',source=group,source_run=source,KVM_guests=state['KVM_boots']))
 for entry in plan['catalog']:
  workload=entry['workload'];group=entry['group'];case=entry['source_case']
  for copy in [1,2]:
   guest=raw/workload/('copy-'+str(copy));jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz')
   if gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()!=b'0'or len(jobs)!=2704 or len(batches)!=1156 or table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('source guest lacks completed balanced workload')
   if any(r['index_match']!='1'for r in jobs):raise ValueError('source exact-output check failed')
   jobs_checked+=len(jobs);timed_jobs+=sum(r['stage']=='timed'for r in jobs);source_requests+=sum(int(r['commands'])*int(r['compiled'])for r in jobs);indexed={(r['arm'],int(r['workers']),int(r['block']),int(r['replay'])):int(r['batch_ns'])for r in batches if r['stage']=='timed'}
   if len(indexed)!=1152:raise ValueError('source batch grid differs')
   for workers in plan['workers']:
    for arm in plan['arms']:
     for native in plan['natives']:
      a=[F(indexed[arm,workers,b,r])for b in range(24)for r in range(4)];n=[F(indexed[native,workers,b,r])for b in range(24)for r in range(4)];ab=[sum(a[b*4:b*4+4])/4 for b in range(24)];nb=[sum(n[b*4:b*4+4])/4 for b in range(24)];bp=[x/y for x,y in zip(a,n)];blp=[x/y for x,y in zip(ab,nb)];values=dict(ratio_means=sum(a)/sum(n),paired_batch_ratio_median=statistics.median(bp),paired_batch_ratio_p95=p95(bp),separate_batch_p95_ratio=p95(a)/p95(n),paired_block_ratio_median=statistics.median(blp),paired_block_ratio_p95=p95(blp),separate_block_p95_ratio=p95(ab)/p95(nb));exact[workload,copy,workers,arm,native]=values
      original=next(r for r in sources[group]if r['kind']=='native_comparison'and r['case']==case and r['copy']==str(copy)and r['workers']==str(workers)and r['arm']==arm and r['native']==native)
      if not math.isclose(float(values['ratio_means']),float(original['ratio']),rel_tol=1e-12):raise ValueError('raw makespan differs from prior mean comparison')
      rows.append(dict(kind='comparison',workload=workload,copy=copy,workers=workers,arm=arm,native=native,batches=96,blocks=24,replays=4,clock='hpet',source=group,**{k:float(v)for k,v in values.items()}))
    original=sum(indexed['original',workers,b,r]for b in range(24)for r in range(4));selected=sum(indexed['selected',workers,b,r]for b in range(24)for r in range(4));rows.append(dict(kind='observed_forced_gain',workload=workload,copy=copy,workers=workers,percent=float(100*(1-F(selected,original))),new_agent_credit_ns=0))
 summaries=[]
 for workload in [e['workload']for e in plan['catalog']]:
  for workers in plan['workers']:
   for arm in plan['arms']:
    for native in plan['natives']:
     values=[exact[workload,c,workers,arm,native]for c in [1,2]];row=dict(kind='workload_worker',workload=workload,workers=workers,arm=arm,native=native,guest_copies=2,clock='hpet')
     for metric in METRICS:
      row[metric+'_min']=float(min(v[metric]for v in values));row[metric+'_max']=float(max(v[metric]for v in values))
      for p in plan['threshold_percent']:row[metric+'_both_copies_at_most_'+str(p)+'pct_overhead']=all(v[metric]<=F(100+p,100)for v in values)
     summaries.append(row);rows.append(row)
 totals={}
 for workers in plan['workers']:
  for arm in plan['arms']:
   for native in plan['natives']:
    population=[r for r in summaries if r['workers']==workers and r['arm']==arm and r['native']==native]
    for metric in METRICS:
     for p in plan['threshold_percent']:
      value=sum(r[metric+'_both_copies_at_most_'+str(p)+'pct_overhead']for r in population);totals[workers,arm,native,metric,p]=value;rows.append(dict(kind='threshold_count',workers=workers,arm=arm,native=native,statistic=metric,threshold_percent=p,value=value,workloads=len(population)))
 counts=dict(workloads=len(plan['catalog']),source_KVM_guests=guests,source_exact_Git_jobs=jobs_checked,source_timed_Git_jobs=timed_jobs,source_CRC_boundaries=CRC_checks,source_compiled_requests=source_requests,comparison_cells=len(exact),workload_worker_cells=len(summaries),new_KVM_boots=0,new_agent_credit_ns=0);rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 def total(metric,native='native-source'):return '/'.join(str(totals[4,'selected',native,metric,p])for p in plan['threshold_percent'])
 text=f'Across five existing Git workload shapes at four private workers, selected CRC meets at most 10%/25%/50% native Linux-source overhead in both guest copies for {total("ratio_means")} workloads on ratios of mean batch times. Counts are {total("paired_batch_ratio_p95")} on paired batch-ratio p95, {total("paired_block_ratio_p95")} on paired block-ratio p95 and {total("separate_batch_p95_ratio")} on ratios of separate batch p95 times. Against default zlib, mean-ratio counts are {total("ratio_means","native-zlib")}. CSV keeps uniform/source/delta-calibration/delta-future/mixed populations, both native baselines and 1/2/4 workers separate. Batch quantiles use 96 observations; block quantiles use 24 means of four replays. Observed quantiles are not individual-job latency bounds. Source: {guests} existing KVM guests, {jobs_checked:,} exact Git outputs/{CRC_checks} CRC boundaries; earlier fixed-prefix runs are excluded. Timers include fork/exec/release/wait; checks follow timing. No pooled timings, new KVM run, original admission or agent credit. Shared host,four vCPUs,HPET,generic verifier extensions/cap2,048 versus upstream256;whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
