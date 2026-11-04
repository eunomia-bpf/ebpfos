#!/usr/bin/env python3
"""Report interleaved request-window controls without repricing earlier studies."""
import argparse,csv,gzip,io,json
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(values):
 v=sorted(values);return (v[23]+v[24])/2,v[2],v[45]
def csv_bytes(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];rows=[];cells=[];prices={};changes={}
 for fixture,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';cases=table(guest/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block']),int(r['replays'])):r for r in cases};assert len(idx)==len(cases);admitted=table(guest/(fixture+'-admission.csv.gz'));rows.append(dict(kind='admission_summary',fixture=fixture,function=function,copy=copy,admissions=len(admitted),all_admitted=all(r['status']=='admitted'for r in admitted)))
   for pop in plan['workers']:
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     for low,high,kind in [(None,n,'request')for n in plan['counts']]+[(1024,16384,'marginal')]:
      values={}
      for burst in plan['replays']:
       for arm in plan['arms']:values[burst,arm]=[F(int(idx[arm,pop,high,b,burst][column])-(int(idx[arm,pop,low,b,burst][column])if low is not None else 0),pop*burst*(high-low if low is not None else 1))for b in range(48)]
       for arm in plan['arms']:
        v=values[burst,arm];native=values[burst,'native'];med,p05,p95=stats(v);eligible=all(a>0 and n>0 for a,n in zip(v,native));ratio=stats([a/n for a,n in zip(v,native)])if eligible else None;row=dict(kind='price_cell',cost_kind=kind,fixture=fixture,function=function,copy=copy,workers=pop,clock=clock,arm=arm,replays=burst,low=''if low is None else low,high=high,median_ns=float(med),p05_ns=float(p05),p95_ns=float(p95),nonpositive_blocks=sum(a<=0 for a in v),ratio_available=int(eligible),ratio_median=float(ratio[0])if eligible else'',ratio_p95=float(ratio[2])if eligible else'');prices[fixture,pop,clock,kind,high,burst,copy,arm]=row;cells.append(row)
      for arm in plan['arms']:
       short,long=values[16,arm],values[64,arm];delta=stats([b-a for a,b in zip(short,long)]);eligible=all(v>0 for group in [short,long,values[16,'native'],values[64,'native']]for v in group);ratio=stats([b/a for a,b in zip(short,long)])if eligible else None;row=dict(kind='change_cell',cost_kind=kind,fixture=fixture,function=function,copy=copy,workers=pop,clock=clock,arm=arm,low=''if low is None else low,high=high,delta_median_ns=float(delta[0]),delta_p05_ns=float(delta[1]),delta_p95_ns=float(delta[2]),ratio_available=int(eligible),ratio_median=float(ratio[0])if eligible else'',ratio_p95=float(ratio[2])if eligible else'');changes[fixture,pop,clock,kind,high,copy,arm]=row;cells.append(row)
  for pop in plan['workers']:
   for clock in ['task-clock','wall']:
    for low,high,kind in [(None,n,'request')for n in plan['counts']]+[(1024,16384,'marginal')]:
     unit='ns per additional function call including caller loop'if kind=='marginal'else'aggregate ns per complete request;wall is not individual latency'
     for burst in plan['replays']:
      c=[prices[fixture,pop,clock,kind,high,burst,copy,a]for copy in [1,2]for a in plan['arms'][1:]];n=[prices[fixture,pop,clock,kind,high,burst,copy,'native']for copy in [1,2]];eligible=all(r['ratio_available']for r in c);row=dict(kind='population_summary',cost_kind=kind,fixture=fixture,function=function,workers=pop,clock=clock,replays=burst,low=''if low is None else low,high=high,compiled_arm_copy_cells=6,native_copy_cells=2,ratio_available=int(eligible),unit=unit)
      for prefix,group in [('compiled',c),('native',n)]:
       for name,field,aggregate in [('ns_min','median_ns',min),('ns_max','median_ns',max),('p05_min','p05_ns',min),('p95_max','p95_ns',max)]:row[prefix+'_'+name]=aggregate(r[field]for r in group)
       row[prefix+'_nonpositive_blocks']=sum(r['nonpositive_blocks']for r in group)
      row.update(ratio_median_worst=max(r['ratio_median']for r in c)if eligible else'',ratio_p95_worst=max(r['ratio_p95']for r in c)if eligible else'');rows.append(row)
     c=[changes[fixture,pop,clock,kind,high,copy,a]for copy in [1,2]for a in plan['arms'][1:]];n=[changes[fixture,pop,clock,kind,high,copy,'native']for copy in [1,2]];eligible=all(r['ratio_available']for r in c);row=dict(kind='window_comparison',cost_kind=kind,fixture=fixture,function=function,workers=pop,clock=clock,low=''if low is None else low,high=high,compiled_arm_copy_cells=6,native_copy_cells=2,ratio_available=int(eligible),unit=unit+';64 minus16 requests/worker;ratios64/16')
     for prefix,group in [('compiled',c),('native',n)]:
      for name,field,aggregate in [('delta_min','delta_median_ns',min),('delta_max','delta_median_ns',max),('delta_p05_min','delta_p05_ns',min),('delta_p95_max','delta_p95_ns',max)]:row[prefix+'_'+name]=aggregate(r[field]for r in group)
      for name,aggregate in [('ratio_min',min),('ratio_max',max)]:row[prefix+'_'+name]=aggregate(r['ratio_median']for r in group)if eligible else''
     rows.append(row)
 rows.extend(dict(kind='prior_unpriced',function=r['function'],workers=r['workers'],compiled_nonpositive_blocks=r['compiled_nonpositive_blocks'],native_nonpositive_blocks=r['native_nonpositive_blocks'],unit='prior run only;selection,not new prices')for r in record(raw/'selection.json.gz')['rows']);proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items());cpu=[r for r in rows if r['kind']=='population_summary'and r['cost_kind']=='marginal'and r['clock']=='task-clock'];positive={b:sum(r['ratio_available']for r in cpu if r['replays']==b)for b in [16,64]}
 text=(f'Five functions selected by eight prior nonpositive CPU-increment summaries are measured with interleaved 16/64-request windows at 1/2/4/8/16 callers in two sequential eight-vCPU KVM guests. The unchanged 20 compiled/native/template inputs yield 480 admissions retaining implementation calls, 19,046,400 matching timed requests and 40,960 boundary checks. Positive increments in every paired block occur for {positive[16]}/25 caller-count summaries at 16 requests and {positive[64]}/25 at 64; ratios are omitted elsewhere. CSV separates complete-request worker CPU, aggregate wall and incremental call/loop costs, with signed within-block 64-minus-16 differences and 64/16 ratios across six copy/compiled-arm cells. Raw retains every cell and zero CPU delta. Window order alternates; fixture, allocation and arm order reverse between guests. Batch size also changes working-set and coordination costs; this does not identify a counter-error cause. Guest task-clock may include host descheduling; sixteen callers oversubscribe eight CPUs. Earlier prices and coverage (29/279) stay unchanged; no isolated body/binding price, agent credit or whole-kernel overhead claim. Generic verifier extensions/cap 2,048 versus upstream 256. '
  f'[CSV](results.csv); raw `results/{raw.name}/`.\n')
 payload=csv_bytes(rows);assert len(payload)<=1_000_000;(dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(payload));(raw/'cells.csv.gz').write_bytes(gzip.compress(csv_bytes(cells)));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
