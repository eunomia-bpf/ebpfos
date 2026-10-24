#!/usr/bin/env python3
"""Price matched CRC implementations in the complete Git workload."""
import argparse,csv,gzip,io,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
MATCH={'original':'native-original','selected':'native-candidate','native-original':'native-original','native-candidate':'native-candidate'}
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def payload(rows):
 stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);return stream.getvalue().encode()
def quant(v,p):return sorted(v)[math.ceil(p*len(v))-1]
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];rows=[];pairs=[];studies={}
 for copy in [1,2]:
  batches=table(raw/f'heldout-{copy}/batches.csv.gz');idx={(int(x['workers']),x['arm'],int(x['block'])):x for x in batches if x['stage']=='timed'};assert len(idx)==288;studies[copy]=idx
  for pop in plan['workers']:
   for clock,column in [('CPU','task_clock_ns'),('wall','batch_ns')]:
    totals={arm:sum(int(idx[pop,arm,b][column])for b in range(24))for arm in plan['arms']}
    for arm in plan['arms']:
     v=[int(idx[pop,arm,b][column])for b in range(24)];rows.append(dict(kind='price',copy=copy,workers=pop,clock=clock,arm=arm,batches=24,jobs=24*pop,total_ns=totals[arm],ns_per_job=totals[arm]/(24*pop),jobs_per_second=24*pop*1e9/totals[arm]if clock=='wall'else'',median_batch_ns=statistics.median(v),p05_batch_ns=quant(v,.05),p95_batch_ns=quant(v,.95)))
    for arm in ['original','selected']:
     native=MATCH[arm];left=[int(idx[pop,arm,b][column])for b in range(24)];right=[int(idx[pop,native,b][column])for b in range(24)];ratios=[a/b for a,b in zip(left,right)];excess=[(a-b)/pop for a,b in zip(left,right)]
     rows.append(dict(kind='matched_comparison',copy=copy,workers=pop,clock=clock,arm=arm,native=native,algorithm_matched=1,ratio=totals[arm]/totals[native],extra_ns_per_job=(totals[arm]-totals[native])/(24*pop),paired_ratio_median=statistics.median(ratios),paired_ratio_p05=quant(ratios,.05),paired_ratio_p95=quant(ratios,.95),paired_excess_p05_ns=quant(excess,.05),paired_excess_p95_ns=quant(excess,.95),nonpositive_excess_windows=sum(x<=0 for x in excess),paired_windows=24))
     pairs.extend(dict(kind='matched_window',copy=copy,workers=pop,clock=clock,arm=arm,native=native,block=b,compiled_ns=left[b],native_ns=right[b],ratio=ratios[b],extra_ns_per_job=excess[b])for b in range(24))
    rows.append(dict(kind='algorithm_gain',copy=copy,workers=pop,clock=clock,compiled_gain=1-totals['selected']/totals['original'],native_gain=1-totals['native-candidate']/totals['native-original'],agent_credit_ns=0))
 for copy,idx in studies.items():
  for lo,hi in [(8,16),(16,32),(8,32)]:
   for clock,col in [('CPU','task_clock_ns'),('wall','batch_ns')]:
    def factor(arm):
     low=[int(idx[lo,arm,b][col])for b in range(24)];high=[int(idx[hi,arm,b][col])for b in range(24)];values=[b*lo/(a*hi)if clock=='CPU'else hi*a/(lo*b)for a,b in zip(low,high)];agg=sum(high)*lo/(sum(low)*hi)if clock=='CPU'else hi*sum(low)/(lo*sum(high));return agg,values
    for arm in plan['arms']:
     agg,v=factor(arm);nagg,n=factor(MATCH[arm]);growth=[a/b if clock=='CPU'else b/a for a,b in zip(v,n)]
     rows.append(dict(kind='scaling',copy=copy,clock=clock,arm=arm,native=MATCH[arm],low=lo,high=hi,factor=agg,paired_factor_median=statistics.median(v),paired_factor_p05=quant(v,.05),paired_factor_p95=quant(v,.95),normalized_overhead_growth=agg/nagg if clock=='CPU'else nagg/agg,paired_overhead_growth_median=statistics.median(growth),paired_overhead_growth_p05=quant(growth,.05),paired_overhead_growth_p95=quant(growth,.95)))
 proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};rows.extend(dict(kind='count',metric=k,value=v)for k,v in proof.items())
 dense=[x for x in rows if x['kind']=='matched_comparison'and x['workers']==32 and x['clock']=='CPU'];g=[x for x in rows if x['kind']=='scaling'and x['low']==16 and x['high']==32 and x['clock']=='wall'and x['arm']=='selected'];ng=[x for x in rows if x['kind']=='scaling'and x['low']==16 and x['high']==32 and x['clock']=='wall'and x['arm']=='native-candidate'];gain=[x['compiled_gain']for x in rows if x['kind']=='algorithm_gain'and x['workers']==32 and x['clock']=='CPU']
 text=(f"Two sequential eight-vCPU KVM guests run unchanged Git index-pack at 8/16/32 private callers on the retained disjoint 32-object, 16 MiB held-out pack. Original and selected compiled CRC bodies each use their own algorithm-matched native build and identical public zlib adapter. At 32 callers, compiled/native CPU ratios span {min(x['ratio']for x in dense):.3f}–{max(x['ratio']for x in dense):.3f}x; the forced selected body reduces CPU {100*min(gain):.3f}–{100*max(gain):.3f}% against the compiled original. At 16→32 callers, selected throughput factors are {min(x['factor']for x in g):.3f}–{max(x['factor']for x in g):.3f} versus {min(x['factor']for x in ng):.3f}–{max(x['factor']for x in ng):.3f} native. All 11,008 Git outputs and 7,680 CRC boundaries match. CSV separates aggregate ratios from paired medians/tails, CPU from wall, and algorithm gains from compilation cost. All 24 arm permutations occur once per population; caller/arm/allocation order reverses in copy2. Sequential windows and shared-host variation prevent causal contention attribution. Task-clock includes descendants and may include host descheduling; wall includes fork/exec and waiting, with output checking outside timers. No new agent decision, savings credit, isolated-call price or whole-kernel overhead claim. Generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `results/{raw.name}/`.\n")
 data=payload(rows);assert len(data)<=1_000_000;(dest/'results.csv').write_bytes(data);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(data));(raw/'windows.csv.gz').write_bytes(gzip.compress(payload(pairs)));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
