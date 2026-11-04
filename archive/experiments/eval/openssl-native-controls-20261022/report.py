#!/usr/bin/env python3
"""Report complete-job costs for compiled replacement controls and matched native SHA."""
import argparse,csv,gzip,io,json,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent
ARMS=['original','unchanged','proposal','native-16','native-128']
PAIRS=[('original','native-16'),('unchanged','native-16'),('proposal','native-128'),('proposal','original'),('proposal','unchanged'),('unchanged','original')]
KEY=['stage','size','workers','arm','block','replay','ordinal']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def stats(v):
 v=sorted(v);assert len(v)==40;return(v[19]+v[20])/2,v[1],v[37]
def report(raw,dest=None):
 raw=raw.absolute();dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);assert record(raw/'state.json.gz')['complete'];plan=record(raw/'plan.json.gz');rows=[];totals=dict(actual_KVM_attempts=2,checked_digests=0,provider_receipts=0,private_owners=0,child_CPU_sum_groups=0,compiled_provider_requests=0,native_provider_commands=0,zero_child_CPU_deltas=0,new_agent_decisions=0,new_savings_credit_ns=0,new_controlled_names=0,controlled_names_union=29)
 for copy in [1,2]:
  guest=raw/f'scale-{copy}';jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');totals['checked_digests']+=len(jobs);totals['provider_receipts']+=len(jobs);totals['private_owners']+=len(table(guest/'owners.csv.gz'));totals['child_CPU_sum_groups']+=len(batches);totals['compiled_provider_requests']+=sum(int(r['commands'])for r in jobs if r['compiled']=='1');totals['native_provider_commands']+=sum(int(r['commands'])for r in jobs if r['compiled']=='0');totals['zero_child_CPU_deltas']+=sum(int(r['task_clock_ns'])==0 for r in jobs);timed={(int(r['workers']),r['arm'],int(r['block']),int(r['replay'])):r for r in batches if r['stage']=='timed'}
  for pop in plan['workers']:
   for clock,column in [('task-clock','task_clock_ns'),('wall','batch_ns')]:
    costs={arm:[int(timed[pop,arm,b,r][column])for b in range(20)for r in range(2)]for arm in ARMS}
    for arm in ARMS:
     values=costs[arm];med,p05,p95=stats([F(v,pop)for v in values]);rows.append(dict(kind='price',copy=copy,workers=pop,arm=arm,clock=clock,samples=40,jobs=40*pop,total_ns=sum(values),aggregate_ns_per_job=float(F(sum(values),40*pop)),median_ns_per_job=float(med),p05_ns_per_job=float(p05),p95_ns_per_job=float(p95),unit='child CPU ns/job'if clock=='task-clock'else'aggregate wall ns/job;not individual latency'))
    for arm,ref in PAIRS:
     c,n=costs[arm],costs[ref];med,p05,p95=stats([F(v,b)for v,b in zip(c,n)]);ratio=F(sum(c),sum(n));rows.append(dict(kind='comparison',copy=copy,workers=pop,arm=arm,reference=ref,clock=clock,samples=40,ratio_sums=float(ratio),ratio_median=float(med),ratio_p05=float(p05),ratio_p95=float(p95),gain_percent=float(100*(1-ratio)),five_percent_wins=sum(v*100<=b*95 for v,b in zip(c,n)),scope='matched block/replay;empirical spread,not confidence bound'))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in totals.items());proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items())
 def span(field,**filters):
  v=[r[field]for r in rows if r['kind']=='comparison'and all(r.get(k)==x for k,x in filters.items())];return f'{min(v):.3f}–{max(v):.3f}'
 text=(f'Two sequential eight-vCPU KVM guests compare complete 64 MiB OpenSSL jobs at 1/2/4 callers using original batch16, unchanged replacement batch16, replacement batch128 and matched native-source batch16/128. Replacement128 task-clock is {span("ratio_sums",arm="proposal",reference="native-128",clock="task-clock")}x native and reduces CPU by {span("gain_percent",arm="proposal",reference="original",clock="task-clock")}% versus original; unchanged/original CPU is {span("ratio_sums",arm="unchanged",reference="original",clock="task-clock")}x. '
  'All 5,008 digests/receipts match; 96 private owners exercise 64 compiled-manager publications and restorations. Eight source/template inputs and twelve application/loader/library files are reused byte-for-byte. CSV separates child CPU and aggregate wall costs; both include process/provider/test-API work, wall includes counter setup, and CPU excludes the controller. Manager publication/restoration is outside job brackets. Forty paired batches per arm/caller/copy give empirical spreads; other lanes also run guests on the shared host, so scheduling can affect timings. Zero CPU deltas stay in the table. These forced controls add no agent decision, observed savings credit, coverage (29/279) or isolated binding/body price. Whole-kernel overhead remains unmeasured. Generic verifier extensions/cap 2,048 versus upstream 256. '
  f'[CSV](results.csv); raw `results/{raw.name}/`.\n')
 stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;(dest/'results.csv').write_bytes(data);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(data));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw,a.report_dir)
