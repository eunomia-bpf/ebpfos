#!/usr/bin/env python3
"""Separate median paired ratios, paired-ratio tails and separate-time quantiles."""
import argparse,collections,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
METRICS=dict(paired_median_ratio='paired_ratio_median',paired_ratio_p95='paired_ratio_p95',separate_p95_time_ratio='separate_p95_ratio',paired_throughput_p05_vs_one='paired_p05_scaling')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));source=list(csv.DictReader(gzip.open(raw/'source.csv.gz','rt')));groups=collections.defaultdict(list)
 for r in source:
  if r['kind']=='controlled_concurrent':groups[r['function'],int(r['workers'])].append(r)
 if len(groups)!=plan['functions']*len(plan['workers']):raise ValueError('incomplete function/worker population')
 rows=[]
 for(function,workers),group in sorted(groups.items()):
  if len(group)!=6 or {(r['copy'],r['arm'])for r in group}!={(str(copy),arm)for copy in [1,2]for arm in ['compiled-a','compiled-b','compiled-c']}:raise ValueError('missing or duplicated loaded instance')
  if {r['clock']for r in group}!={'hpet'}or len({r['source']for r in group})!=1:raise ValueError('mixed source or clock classes')
  row=dict(kind='function_worker',function=function,workers=workers,loaded_instances=6,calls_per_request=1024,requests_per_worker=128,clock='hpet',source=group[0]['source'])
  for key,field in METRICS.items():
   values=[float(r[field])for r in group];row[key+'_min']=min(values);row[key+'_max']=max(values)
   if key=='paired_throughput_p05_vs_one':continue
   for percent in plan['threshold_percent']:row[key+'_all_instances_at_most_'+str(percent)+'pct_overhead']=all(v<=1+percent/100 for v in values)
  rows.append(row)
 for workers in plan['workers']:
  population=[r for r in rows if r['workers']==workers]
  if len(population)!=plan['functions']:raise ValueError('missing worker population')
  for metric in ['paired_median_ratio','paired_ratio_p95','separate_p95_time_ratio']:
   ordered=sorted(population,key=lambda r:(-r[metric+'_max'],r['function']))
   for rank,row in enumerate(ordered,1):row[metric+'_rank_worst_first']=rank
 counts={}
 for workers in plan['workers']:
  for metric in ['paired_median_ratio','paired_ratio_p95','separate_p95_time_ratio']:
   for percent in plan['threshold_percent']:
    key=metric+'_all_instances_at_most_'+str(percent)+'pct_overhead';total=sum(r[key]for r in rows if r['kind']=='function_worker'and r['workers']==workers);counts[workers,metric,percent]=total;rows.append(dict(kind='threshold_count',workers=workers,statistic=metric,threshold_percent=percent,value=total,functions=plan['functions']))
 if(raw/'reader-repair.json.gz').exists():rows.append(dict(kind='reader_repair',metric='summary mixed function/count rows',value='fixed',source='initial-reader-failure-replay.log.gz'))
 for key,value in dict(functions=plan['functions'],function_worker_cells=plan['functions']*len(plan['workers']),source_instance_cells=plan['functions']*len(plan['workers'])*6,new_KVM_boots=0,new_agent_credit_ns=0).items():rows.append(dict(kind='count',metric=key,value=value))
 def totals(metric):return '/'.join(str(counts[4,metric,p])for p in plan['threshold_percent'])
 names=', '.join(r['function']for r in rows if r['kind']=='function_worker'and r['workers']==4 and r['paired_median_ratio_all_instances_at_most_10pct_overhead'])
 text=f'At 1,024 calls/request and four private callers, {totals("paired_median_ratio")} of {plan["functions"]} functions meet at most 10%/25%/50% native overhead on median paired batch ratios across all six loaded instances; the 10% cases are {names}. Counts on paired batch-ratio p95 are {totals("paired_ratio_p95")}; ratios of separate p95 batch times give {totals("separate_p95_time_ratio")}, a different statistic. CSV ranks each function at 1/2/4 callers by its worst reported instance and retains ratio ranges and fifth-percentile throughput scaling. These are observed statistics over 48 balanced blocks, not individual-request latency bounds. The existing 22-function cohort and separate inode/MM, VMA, parser and scalar-classifier HPET cohorts stay separate; private-object preparation, coordination, loop/hash and test API remain included. No shared-state contention, new KVM run, original admission or agent credit. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead remains unmeasured. [CSV](results.csv); derivation raw `{raw.relative_to(ROOT)}/`, source `{Path(plan["source_run"]).relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
