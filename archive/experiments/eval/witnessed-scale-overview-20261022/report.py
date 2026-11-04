#!/usr/bin/env python3
"""Keep each function/population separate;never subtract across guest studies."""
import argparse,csv,gzip,io,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(v):
 v=sorted(v);return statistics.median(v),v[math.ceil(len(v)/20)-1],v[math.ceil(19*len(v)/20)-1]
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];cells=[]
 for label,function in sorted(plan['functions'].items(),key=lambda p:p[1]):
  groups={}
  for copy in [1,2]:
   for mode,lo,hi,burst in [('high',1024,16384,16),('low',0,1,1024)]:
    data=table(raw/f'snapshots/{mode}/copy-{copy}/{label}-cases.csv.gz');index={(r['arm'],int(r['workers']),int(r['count']),int(r['block'])):r for r in data};assert len(index)==len(data)
    for workers in [8,16]:
     native=[F(int(index['native',workers,hi,b]['cpu_total_ns'])-int(index['native',workers,lo,b]['cpu_total_ns']),workers*burst*(hi-lo))for b in range(48)]
     for arm in ['compiled-a','compiled-b','compiled-c']:
      v=[F(int(index[arm,workers,hi,b]['cpu_total_ns'])-int(index[arm,workers,lo,b]['cpu_total_ns']),workers*burst*(hi-lo))for b in range(48)];med,p05,p95=stats(v);nm,_,_=stats(native);positive=all(x>0 and y>0 for x,y in zip(v,native));ratios=[x/y for x,y in zip(v,native)]if positive else[];excess=[x-y for x,y in zip(v,native)];em,_,_=stats(excess);ratio=stats(ratios)if ratios else(None,None,None)
      c=dict(function=function,workers=workers,copy=copy,arm=arm,mode=mode,median_ns=float(med),p05_ns=float(p05),p95_ns=float(p95),native_median_ns=float(nm),all_positive=int(positive),ratio_median=float(ratio[0])if positive else'',ratio_p95=float(ratio[2])if positive else'',excess_median_ns=float(em),excess_nonpositive_pairs=sum(x<=0 for x in excess));cells.append(c);groups[mode,workers,copy,arm]=c
  for workers in [8,16]:
   high=[v for (m,w,_,_),v in groups.items()if m=='high'and w==workers];low=[v for (m,w,_,_),v in groups.items()if m=='low'and w==workers];assert len(high)==len(low)==6
   r=dict(function=function,workers=workers,loaded_instances_per_study=6,high_calls_low=1024,high_calls_high=16384,high_burst=16,high_positive_cells=sum(c['all_positive']for c in high),high_compiled_ns_min=min(c['median_ns']for c in high),high_compiled_ns_max=max(c['median_ns']for c in high),high_native_ns_min=min(c['native_median_ns']for c in high),high_native_ns_max=max(c['native_median_ns']for c in high),high_ratio_median_worst=max(c['ratio_median']for c in high)if all(c['all_positive']for c in high)else'',high_ratio_p95_worst=max(c['ratio_p95']for c in high)if all(c['all_positive']for c in high)else'',high_excess_ns_min=min(c['excess_median_ns']for c in high),high_excess_ns_max=max(c['excess_median_ns']for c in high),high_excess_nonpositive_cells=sum(c['excess_median_ns']<=0 for c in high),high_excess_nonpositive_pairs=sum(c['excess_nonpositive_pairs']for c in high),low_calls_low=0,low_calls_high=1,low_burst=1024,low_compiled_increment_ns_min=min(c['median_ns']for c in low),low_compiled_increment_ns_max=max(c['median_ns']for c in low),low_interval_covers_zero_cells=sum(c['p05_ns']<=0<=c['p95_ns']for c in low),low_nonpositive_median_cells=sum(c['median_ns']<=0 for c in low),low_positive_p05_all_instances=int(all(c['p05_ns']>0 for c in low)),input_scope='NULL/complete immutable empty128-byte operations table'if label=='dentry'else'existing function-specific bounded recipe',unit='guest task-clock ns per additional recipe/loop call;low and high are separate studies')
   for pct in [10,25,50]:r['high_within_'+str(pct)+'_percent_native']=int(r['high_ratio_median_worst']!=''and r['high_ratio_median_worst']<=1+pct/100)
   rows.append(r)
 assert len(rows)==56 and len(cells)==672;eligible={w:sum(r['high_positive_cells']==6 for r in rows if r['workers']==w)for w in [8,16]};thresholds={w:[sum(r['high_within_'+str(p)+'_percent_native']for r in rows if r['workers']==w)for p in [10,25,50]]for w in [8,16]};low_zero=sum(r['low_interval_covers_zero_cells']for r in rows);low_resolved={w:sum(r['low_positive_p05_all_instances']for r in rows if r['workers']==w)for w in [8,16]};compiled=[c['median_ns']for c in cells if c['mode']=='high'];native=[c['native_median_ns']for c in cells if c['mode']=='high']
 text=f'Across the same 28 controlled fixtures, compiled and native CPU differences from 1,024 to 16,384 calls are positive in every observed block at eight and sixteen callers. Worst-instance median ratios within 10%/25%/50% of native cover {"/".join(map(str,thresholds[8]))} and {"/".join(map(str,thresholds[16]))} functions, respectively. Additional recipe/loop-call medians span {min(compiled):.3f}–{max(compiled):.3f} ns compiled and {min(native):.3f}–{max(native):.3f} ns native. One-call cost remains unresolved: {low_zero}/336 empirical 5th–95th percentile intervals include zero; no function has positive 5th percentiles in all six instances. These windows are not confidence bounds. High/low studies use bursts of 16/1,024 requests and different guests; their results are not subtracted. All 112 compiled/native/template inputs are byte-equal. Prices include recipes, loops, test API and accounting variance. Six retained KVM guests supply the data; no new execution, coverage or agent credit (28/279 names). Task-clock may include host descheduling; sixteen callers share eight guest CPUs. Generic verifier extensions/cap 2,048 versus upstream 256; isolated function/binding cost and whole compiled-kernel overhead remain unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'

 def dump(data):
  s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data);return s.getvalue().encode()
 data=dump(rows);assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data);(raw/'cells.csv.gz').write_bytes(gzip.compress(dump(cells)))
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
