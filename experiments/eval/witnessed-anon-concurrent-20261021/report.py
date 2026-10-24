#!/usr/bin/env python3
"""Keep private-instance throughput and paired batch quantiles explicit."""
import argparse,collections,csv,gzip,io,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def quantile(values,fraction):return sorted(values)[math.ceil(fraction*len(values))-1]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');child=raw/'concurrent';rows=table(child/'report.csv.gz');prices=[]
 for copy in [1,2]:
  for fixture,function in plan['functions'].items():
   cases=child/f'copy-{copy}'/(fixture+'-cases.csv.gz')
   if not cases.exists():continue
   population=[r for r in table(cases)if r['count']=='1024'];indexed={(r['arm'],int(r['workers']),int(r['block'])):r for r in population};groups=collections.defaultdict(list)
   for r in population:groups[r['arm'],int(r['workers'])].append(r)
   if len(indexed)!=4*3*48 or len(groups)!=12:raise ValueError('incomplete batch cells')
   for(arm,workers),group in sorted(groups.items()):
    if arm=='native':continue
    group=sorted(group,key=lambda r:int(r['block']));blocks=[int(r['block'])for r in group]
    if blocks!=list(range(48)):raise ValueError('incomplete balanced blocks')
    elapsed=[int(r['batch_ns'])for r in group];native=[int(indexed['native',workers,b]['batch_ns'])for b in blocks];single=[int(indexed[arm,1,b]['batch_ns'])for b in blocks];native_single=[int(indexed['native',1,b]['batch_ns'])for b in blocks];ratios=[v/n for v,n in zip(elapsed,native)];scaling=[workers*s/v for s,v in zip(single,elapsed)];native_scaling=[workers*s/v for s,v in zip(native_single,native)]
    row=dict(kind='batch_quantile',fixture=fixture,function=function,copy=copy,arm=arm,workers=workers,calls_per_request=1024,requests_per_batch=workers*128,blocks=48,batch_median_ns=statistics.median(elapsed),native_batch_median_ns=statistics.median(native),batch_p95_ns=quantile(elapsed,.95),native_batch_p95_ns=quantile(native,.95),p95_batch_ratio_native=quantile(elapsed,.95)/quantile(native,.95),paired_batch_ratio_native=statistics.median(ratios),paired_batch_ratio_p95_native=quantile(ratios,.95),paired_throughput_vs_one=statistics.median(scaling),paired_throughput_p05_vs_one=quantile(scaling,.05),native_paired_throughput_vs_one=statistics.median(native_scaling),native_paired_throughput_p05_vs_one=quantile(native_scaling,.05));prices.append(row);rows.append(row)
 counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'}
 if state['complete']and(counts['KVM_boots']!=2 or counts['admitted_loads']!=24 or counts['source_call_sites']!=24 or len(prices)!=18):raise ValueError('incomplete private fixture evaluation')
 summaries=[]
 for function in plan['functions'].values():
  group=[r for r in prices if r['function']==function and r['workers']==4]
  def span(key):return f'{min(r[key]for r in group):.3f}–{max(r[key]for r in group):.3f}'
  if group:summaries.append(function+f': four/one throughput {span("paired_throughput_vs_one")}x; paired batch/native median {span("paired_batch_ratio_native")}x, p95 {span("paired_batch_ratio_p95_native")}x')
 text=('Private-instance concurrency: 'if state['complete']else'Incomplete private-instance concurrency: ')+'; '.join(summaries)+f'. {state["KVM_boots"]} KVM guests admit {counts.get("admitted_loads",0)} loads and check {counts.get("timed_requests",0):,} timed requests plus {counts.get("output_checks",0)-counts.get("timed_requests",0):,} boundaries; {counts.get("source_call_sites",0)} captured calls reach original bodies through any ABI wrapper. Unchanged BPF/native objects use 1/2/4 private callers, 0/1/1,024 calls/request, 128 requests/worker and 48 balanced blocks. Private136-byte merge/four192-byte VMA objects, circular lists and opaque identity objects retain the existing reset/readback recipe; no live MM lifecycle or shared-object contention is measured. Parent HPET batches include coordination, recipes, loop/hash and test API; checks follow timing. Nearest-rank quantiles describe batches, not individual-request latency bounds. Concurrent coverage is '+('25/279 (+1)'if state['complete']else'incomplete')+f'; no new original admission or agent credit. Shared host, generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
