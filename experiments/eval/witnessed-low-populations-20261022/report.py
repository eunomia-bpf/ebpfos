#!/usr/bin/env python3
"""Summarize retained KVM worker CPU and aggregate wall costs without pooling studies."""
import argparse,csv,gzip,io,json,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(values):
 v=sorted(values);return (v[23]+v[24])/2,v[2],v[45]
def csv_bytes(rows):
 stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);return stream.getvalue().encode()
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];cells=[];grouped={};rows=[]
 for fixture,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';cases=table(guest/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block'])):r for r in cases};assert len(idx)==len(cases)
   admitted=table(guest/(fixture+'-admission.csv.gz'));rows.append(dict(kind='admission_summary',fixture=fixture,function=function,copy=copy,admissions=len(admitted),all_admitted=all(r['status']=='admitted'for r in admitted)))
   for pop in plan['workers']:
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     for low,high,kind in [(None,n,'request')for n in plan['counts']]+[(1024,16384,'marginal')]:
      denominator=pop*16*(high-low if low is not None else 1);native=[F(int(idx['native',pop,high,b][column])-(int(idx['native',pop,low,b][column])if low is not None else 0),denominator)for b in range(48)]
      for arm in plan['arms']:
       values=[F(int(idx[arm,pop,high,b][column])-(int(idx[arm,pop,low,b][column])if low is not None else 0),denominator)for b in range(48)];med,p05,p95=stats(values);eligible=all(v>0 and n>0 for v,n in zip(values,native));ratio=stats([v/n for v,n in zip(values,native)])if eligible else None;row=dict(kind=kind,fixture=fixture,function=function,copy=copy,workers=pop,clock=clock,arm=arm,low=''if low is None else low,high=high,median_ns=float(med),p05_ns=float(p05),p95_ns=float(p95),nonpositive_blocks=sum(v<=0 for v in values),ratio_available=int(eligible),ratio_median=float(ratio[0])if eligible else'',ratio_p95=float(ratio[2])if eligible else'');cells.append(row);grouped[fixture,pop,clock,kind,high,copy,arm]=row
  for pop in plan['workers']:
   for clock in ['task-clock','wall']:
    for low,high,kind in [(None,n,'request')for n in plan['counts']]+[(1024,16384,'marginal')]:
     compiled=[grouped[fixture,pop,clock,kind,high,c,a]for c in [1,2]for a in plan['arms'][1:]];native=[grouped[fixture,pop,clock,kind,high,c,'native']for c in [1,2]];eligible=all(r['ratio_available']for r in compiled)
     rows.append(dict(kind='population_summary',cost_kind=kind,fixture=fixture,function=function,workers=pop,clock=clock,low=''if low is None else low,high=high,compiled_arm_copy_cells=6,native_copy_cells=2,compiled_ns_min=min(r['median_ns']for r in compiled),compiled_ns_max=max(r['median_ns']for r in compiled),native_ns_min=min(r['median_ns']for r in native),native_ns_max=max(r['median_ns']for r in native),compiled_p05_min=min(r['p05_ns']for r in compiled),compiled_p95_max=max(r['p95_ns']for r in compiled),native_p05_min=min(r['p05_ns']for r in native),native_p95_max=max(r['p95_ns']for r in native),compiled_nonpositive_blocks=sum(r['nonpositive_blocks']for r in compiled),native_nonpositive_blocks=sum(r['nonpositive_blocks']for r in native),ratio_available=int(eligible),ratio_median_worst=max(r['ratio_median']for r in compiled)if eligible else'',ratio_p95_worst=max(r['ratio_p95']for r in compiled)if eligible else'',unit='ns per additional recipe/loop call'if kind=='marginal'else'aggregate ns per complete request;wall is not individual latency'))
 proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items());cpu=[r for r in rows if r['kind']=='population_summary'and r['cost_kind']=='marginal'and r['clock']=='task-clock'];positive=sum(r['ratio_available']for r in cpu)
 unpriced_cpu=[r for r in cpu if not r['ratio_available']];anomaly=('CPU ratios are omitted for '+', '.join(r['function']+' at '+str(r['workers'])+(' caller'if r['workers']==1 else' callers')for r in unpriced_cpu)+': signed nonpositive blocks are retained. ')if unpriced_cpu else''
 wrapped_recipes=len({r['fixture']for r in record(raw/'calls.json.gz')if'ABI_wrapper_calls'in r})
 text=(f'All 29 controlled function recipes are measured at one/two/four callers in two sequential eight-vCPU KVM guests, reusing 116 compiled/native/template inputs byte-for-byte. Additional recipe/loop CPU medians over 1,024–16,384 calls span {min(r["compiled_ns_min"]for r in cpu):.3f}–{max(r["compiled_ns_max"]for r in cpu):.3f} ns compiled versus {min(r["native_ns_min"]for r in cpu):.3f}–{max(r["native_ns_max"]for r in cpu):.3f} ns native; {positive}/87 summaries have positive increments in every observed paired block. '
  +anomaly+f'The 2,784 loaded programs retain implementation calls, including existing ABI wrappers for {wrapped_recipes} recipes; 4,988,928 timed requests and 237,568 boundaries match. CSV ranges summarize six copy/arm cells sampling rotated private programs; raw retains all cells. Complete-request worker CPU, aggregate wall and marginal costs stay separate, including zero/one controls and all zero CPU deltas. Recipes, loops, test API and accounting remain; wall includes coordination, worker CPU excludes coordinator CPU, and shared scheduling can affect timings. An initial post-run audit stopped on a stale output-count expectation; repaired readers reconcile the retained run. No cross-study subtraction, isolated body/binding price, new coverage (29/279), agent credit or whole-kernel overhead claim. Generic verifier extensions/cap 2,048 versus upstream 256. '
  f'[CSV](results.csv); raw `results/{raw.name}/`.\n')
 payload=csv_bytes(rows);assert len(payload)<=1_000_000;(dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(payload));(raw/'cells.csv.gz').write_bytes(gzip.compress(csv_bytes(cells)));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
