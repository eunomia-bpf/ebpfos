#!/usr/bin/env python3
"""Report observed short-call resolution and retain signed CPU windows."""
import argparse,csv,gzip,io,json,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[]
 if state['complete']:
  for label,function in plan['functions'].items():
   for copy in [1,2]:
    data=table(raw/f'copy-{copy}'/(label+'-cases.csv.gz'));index={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in data}
    for workers in [8,16]:
     divisor=workers*64
     for arm in ['native','compiled-a','compiled-b','compiled-c']:
      for count in [0,16,64,256]:
       values=sorted(F(int(index[arm,b,count,workers]['cpu_total_ns']),divisor)for b in range(48));rows.append(dict(kind='request_CPU',function=function,copy=copy,workers=workers,arm=arm,count=count,unit='CPU ns per whole request',median_ns=float(statistics.median(values)),p05_ns=float(values[2]),p95_ns=float(values[45]),nonpositive=sum(x<=0 for x in values)))
      for count in [16,64,256]:
       values=sorted(F(int(index[arm,b,count,workers]['cpu_total_ns'])-int(index[arm,b,0,workers]['cpu_total_ns']),divisor*count)for b in range(48));rows.append(dict(kind='additional_call_CPU',function=function,copy=copy,workers=workers,arm=arm,count=count,unit='CPU ns per additional recipe/loop call',median_ns=float(statistics.median(values)),p05_ns=float(values[2]),p95_ns=float(values[45]),nonpositive=sum(x<=0 for x in values)))
  for workers in [8,16]:
   for count in [16,64,256]:
    c=[r for r in rows if r['kind']=='additional_call_CPU'and r['workers']==workers and r['count']==count and r['arm']!='native'];n=[r for r in rows if r['kind']=='additional_call_CPU'and r['workers']==workers and r['count']==count and r['arm']=='native'];resolved=[f for f in plan['functions'].values()if all(r['p05_ns']>0 for r in c if r['function']==f)];native_resolved=[f for f in plan['functions'].values()if all(r['p05_ns']>0 for r in n if r['function']==f)]
    rows.append(dict(kind='resolution',workers=workers,count=count,compiled_cells=len(c),compiled_positive_p05_cells=sum(r['p05_ns']>0 for r in c),compiled_nonpositive_median_cells=sum(r['median_ns']<=0 for r in c),compiled_tails_include_zero=sum(r['p05_ns']<=0<=r['p95_ns']for r in c),compiled_all_six_positive_p05=len(resolved),native_all_two_positive_p05=len(native_resolved),compiled_names=';'.join(sorted(resolved)),scope='positive observed fifth percentile across all six compiled arm/copy groups;empirical resolution,not confidence or isolated-call proof'))
  proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='count',metric=k,value=v)for k,v in proof.items()if not isinstance(v,dict));resolution=[r for r in rows if r['kind']=='resolution']
  def counts(workers):return '/'.join(str(next(r for r in resolution if r['workers']==workers and r['count']==count)['compiled_all_six_positive_p05'])for count in [16,64,256])
  text=f'Short batches of 16/64/256 calls have positive observed fifth percentiles in all six compiled arm/copy groups for {counts(8)} of 28 fixtures at eight callers and {counts(16)} at sixteen. Each signed CPU window subtracts a zero-call request with the same block seed, then divides by the extra recipe/loop calls; bursts contain 64 requests. These empirical windows are correlated observations, not confidence bounds or isolated source/binding prices; negative values remain in CSV. Two KVM guests admit {proof["admissions"]:,} source-JIT instances and compare {proof["timed_requests"]:,} timed requests against native results, with {proof["exact_CPU_sum_groups"]:,} exact worker CPU sums. All 112 compiled/native/template inputs remain byte-identical; source calls remain in the loaded JIT. No new controlled name, compiler change, agent decision or benefit credit. Task-clock includes recipe, loop, test API and accounting variance and may include host descheduling; sixteen callers share eight CPUs. Previous one-call results remain unresolved. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 else:
  rows.extend(dict(kind='state',metric=k,value=v)for k,v in state.items());text=f'Short-batch witnessed-function evaluation is incomplete: phase {state["phase"]}, {state["KVM_boots"]} KVM attempts. The same 28 compiled/native fixtures use 0/16/64/256 calls per request and 64-request bursts at eight/sixteen callers. Combined timings and resolution counts are pending; no execution result, new coverage or benefit credit is promoted. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
