#!/usr/bin/env python3
"""Keep paired batch ratios distinct from ratios of batch quantiles."""
import argparse,collections,csv,gzip,io,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def quantile(values,fraction):return sorted(values)[math.ceil(fraction*len(values))-1]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
 with gzip.open(raw/'source.csv.gz','rt')as stream:source=list(csv.DictReader(stream))
 cells={};groups=collections.defaultdict(list)
 for row in source:
  key=(row['fixture'],int(row['copy']),row['arm'],int(row['workers']),int(row['block']))
  if key in cells:raise ValueError('duplicate source timing cell')
  if int(row['count'])!=1024 or int(row['requests'])!=128*int(row['workers'])or int(row['batch_ns'])<=0:raise ValueError('source batch protocol differs')
  cells[key]=row;groups[key[:4]].append(row)
 if len(source)!=22*2*4*3*48 or len(groups)!=22*2*4*3:raise ValueError('incomplete source population')
 rows=[]
 for(fixture,copy,arm,workers),group in sorted(groups.items()):
  if {int(r['block'])for r in group}!=set(range(48)):raise ValueError('incomplete balanced blocks')
  if arm=='native':continue
  group=sorted(group,key=lambda r:int(r['block']));native=[cells[fixture,copy,'native',workers,int(r['block'])]for r in group];single=[cells[fixture,copy,arm,1,int(r['block'])]for r in group];native_single=[cells[fixture,copy,'native',1,int(r['block'])]for r in group]
  elapsed=[int(r['batch_ns'])for r in group];native_elapsed=[int(r['batch_ns'])for r in native];ratios=[b/n for b,n in zip(elapsed,native_elapsed)];speedups=[workers*int(s['batch_ns'])/b for s,b in zip(single,elapsed)];native_speedups=[workers*int(s['batch_ns'])/b for s,b in zip(native_single,native_elapsed)]
  rows.append(dict(fixture=fixture,function=plan['functions'][fixture],copy=copy,arm=arm,workers=workers,calls_per_request=1024,requests_per_batch=workers*128,blocks=48,batch_median_ns=statistics.median(elapsed),native_batch_median_ns=statistics.median(native_elapsed),batch_p95_ns=quantile(elapsed,.95),native_batch_p95_ns=quantile(native_elapsed,.95),p95_batch_ratio_native=quantile(elapsed,.95)/quantile(native_elapsed,.95),paired_batch_ratio_native=statistics.median(ratios),paired_batch_ratio_p95_native=quantile(ratios,.95),paired_throughput_vs_one=statistics.median(speedups),paired_throughput_p05_vs_one=quantile(speedups,.05),native_paired_throughput_vs_one=statistics.median(native_speedups),native_paired_throughput_p05_vs_one=quantile(native_speedups,.05),new_KVM_boots=0))
 four=[r for r in rows if r['workers']==4]
 def span(key):
  values=[r[key]for r in four];return f'{min(values):.3f}–{max(values):.3f}'
 def stable(key,threshold):return sum(all(r[key]<=threshold for r in four if r['function']==function)for function in plan['functions'].values())
 text=f'At 1,024 calls/request and four private callers, the existing 22-function KVM cohort has paired batch-ratio p95 {span("paired_batch_ratio_p95_native")}x matched native; {stable("paired_batch_ratio_p95_native",1.1)}/22 functions have at most 10% overhead across all six loaded instances on this statistic. The ratio of separate empirical p95 batch times is {span("p95_batch_ratio_native")}x, a different statistic. The fifth-percentile paired throughput gain versus one caller is {span("paired_throughput_p05_vs_one")}x, versus native {span("native_paired_throughput_p05_vs_one")}x. CSV retains all 1/2/4-caller cells, medians and native controls. Quantiles use nearest ranks over 48 balanced blocks; batches contain 128 requests/worker. These are batch measurements, not individual-request latency or population bounds. Parent HPET time includes coordination, recipes, loop/hash, test API and clock brackets; checks followed timing. Shared host, generic verifier extensions/cap 2,048 versus upstream 256. Coverage remains controlled 22/279, separate from U traced 229/279; zero new KVM runs or agent credit. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`, source `{Path(plan["source_run"]).relative_to(ROOT)}/`.\n'
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
