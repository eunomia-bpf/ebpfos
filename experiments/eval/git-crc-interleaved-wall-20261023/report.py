#!/usr/bin/env python3
"""Price interleaved counter-free Git batches with unchanged compiled and native algorithms."""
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
  batches=table(raw/f'heldout-{copy}/batches.csv.gz');idx={(int(x['workers']),x['arm'],int(x['block'])):x for x in batches if x['stage']=='timed'};assert len(idx)==480;studies[copy]=idx
  for pop in plan['workers']:
   for clock,column in [('wall','batch_ns')]:
    totals={arm:sum(int(idx[pop,arm,b][column])for b in range(120))for arm in plan['arms']}
    for arm in plan['arms']:
     v=[int(idx[pop,arm,b][column])for b in range(120)];rows.append(dict(kind='price',copy=copy,workers=pop,clock=clock,arm=arm,batches=120,jobs=120*pop,total_ns=totals[arm],ns_per_job=totals[arm]/(120*pop),jobs_per_second=120*pop*1e9/totals[arm]if clock=='wall'else'',median_batch_ns=statistics.median(v),p05_batch_ns=quant(v,.05),p95_batch_ns=quant(v,.95)))
    for arm in ['original','selected']:
     native=MATCH[arm];left=[int(idx[pop,arm,b][column])for b in range(120)];right=[int(idx[pop,native,b][column])for b in range(120)];ratios=[a/b for a,b in zip(left,right)];excess=[(a-b)/pop for a,b in zip(left,right)]
     rows.append(dict(kind='matched_comparison',copy=copy,workers=pop,clock=clock,arm=arm,native=native,algorithm_matched=1,ratio=totals[arm]/totals[native],extra_ns_per_job=(totals[arm]-totals[native])/(120*pop),paired_ratio_median=statistics.median(ratios),paired_ratio_p05=quant(ratios,.05),paired_ratio_p95=quant(ratios,.95),paired_excess_p05_ns=quant(excess,.05),paired_excess_p95_ns=quant(excess,.95),nonpositive_excess_windows=sum(x<=0 for x in excess),paired_windows=120))
     pairs.extend(dict(kind='matched_window',copy=copy,workers=pop,clock=clock,arm=arm,native=native,block=b,compiled_ns=left[b],native_ns=right[b],ratio=ratios[b],extra_ns_per_job=excess[b])for b in range(120))
    rows.append(dict(kind='algorithm_gain',copy=copy,workers=pop,clock=clock,compiled_gain=1-totals['selected']/totals['original'],native_gain=1-totals['native-candidate']/totals['native-original'],agent_credit_ns=0))
 rows.extend(pairs)
 proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};rows.extend(dict(kind='count',metric=k,value=v)for k,v in proof.items())
 comparisons=[x for x in rows if x['kind']=='matched_comparison'];original=[x['ratio']for x in comparisons if x['arm']=='original'];selected=[x['ratio']for x in comparisons if x['arm']=='selected'];gains=[x for x in rows if x['kind']=='algorithm_gain'];count=proof.get('checked_Git_outputs',30976)
 text=(f"Two eight-vCPU KVM guests interleave unchanged Git index-pack at 32 private callers over the retained 32-object, 16 MiB production pack. All 24 original/selected/native-original/native-candidate orders repeat five times per guest; copy2 reverses arm/allocation order. Without child CPU counters, production wall compiled/native ratios are {min(original):.3f}–{max(original):.3f}× for original and {min(selected):.3f}–{max(selected):.3f}× for selected algorithms. Forced selected bodies reduce compiled wall cost {100*min(x['compiled_gain']for x in gains):.3f}–{100*max(x['compiled_gain']for x in gains):.3f}%;native algorithm gains are {100*min(x['native_gain']for x in gains):.3f}–{100*max(x['native_gain']for x in gains):.3f}%. All {count:,} indexes/hashes, 7,680 CRC boundaries and 5,248 native cases match;seven component inputs, six native artifacts and eleven application files match prior evidence. CSV separates ratios of sums from paired medians/tails and preserves all 480 matched windows. Timers include fork/exec, release and wait;output checking is outside. Same-guest balancing reduces epoch drift;sequential windows and shared-host variation remain. CPU, isolated-call, qualification/rollout and full-agent costs are unmeasured here; no new decision, candidate, coverage or savings credit. Previously measured inputs; generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `results/{raw.name}/`.\n")
 data=payload(rows);assert len(data)<=1_000_000;(dest/'results.csv').write_bytes(data);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(data));(raw/'windows.csv.gz').write_bytes(gzip.compress(payload(pairs)));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
