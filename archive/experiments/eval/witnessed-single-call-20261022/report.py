#!/usr/bin/env python3
"""Render measured low-count request costs without dropping signed differences."""
import argparse,csv,gzip,io,json,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[]
 for key,value in state.items():rows.append(dict(kind='state',metric=key,value=value))
 if state['complete']:
  for label,function in plan['functions'].items():
   for copy in [1,2]:
    guest=raw/f'copy-{copy}';data=table(guest/(label+'-cases.csv.gz'));idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in data};rows.append(dict(kind='admission_count',function=function,copy=copy,value=len(table(guest/(label+'-admission.csv.gz')))))
    for workers in [8,16]:
     divisor=workers*1024
     for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
      for arm in ['native','compiled-a','compiled-b','compiled-c']:
       for count in [0,1]:
        v=sorted(F(int(idx[arm,b,count,workers][column]),divisor)for b in range(48));rows.append(dict(kind='request',function=function,copy=copy,workers=workers,clock=clock,arm=arm,count=count,median_ns=float(statistics.median(v)),p05_ns=float(v[2]),p95_ns=float(v[45]),nonpositive=sum(x<=0 for x in v)))
       delta=sorted(F(int(idx[arm,b,1,workers][column])-int(idx[arm,b,0,workers][column]),divisor)for b in range(48));rows.append(dict(kind='one_minus_zero',function=function,copy=copy,workers=workers,clock=clock,arm=arm,median_ns=float(statistics.median(delta)),p05_ns=float(delta[2]),p95_ns=float(delta[45]),nonpositive=sum(x<=0 for x in delta)))
  proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='count',metric=k,value=v)for k,v in proof.items());cpu=[r for r in rows if r['kind']=='request'and r['count']==1 and r['clock']=='task-clock'];c=[r['median_ns']for r in cpu if r['arm']!='native'];n=[r['median_ns']for r in cpu if r['arm']=='native'];d=[r for r in rows if r['kind']=='one_minus_zero'and r['clock']=='task-clock'and r['arm']!='native'];negative=sum(r['median_ns']<=0 for r in d)
  text=f'Zero/one-call requests across all 28 controlled fixtures use bursts of 1,024 requests at eight/sixteen callers, 64 times the earlier burst. One-call CPU medians span {min(c):.3f}–{max(c):.3f} ns compiled and {min(n):.3f}–{max(n):.3f} ns native per request, including input recipes, loops, test API and accounting. {negative}/{len(d)} compiled one-minus-zero CPU medians are nonpositive; {proof["compiled_increment_empirical_tails_include_zero"]}/{len(d)} empirical 5th–95th percentile intervals include zero. These are observed windows, not confidence bounds. Raw data retains signed windows; CSV reports both clocks. Two KVM guests admit {proof["admissions"]:,} instances; {proof["timed_requests"]:,} timed requests match native results and worker CPU counters sum exactly. Objects and bounded input classes are unchanged; no new coverage, agent decision or benefit credit. Sixteen callers share eight guest CPUs; task-clock may include host descheduling. Parallel wall per aggregate request measures throughput cost. Generic verifier extensions/cap 2,048 versus upstream 256; isolated source/binding costs, full agent net and whole compiled-kernel overhead remain unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 else:
  partial=record(raw/'first-copy-readback.json.gz')if(raw/'first-copy-readback.json.gz').exists()else{}
  rows.extend(dict(kind='partial_readback',metric=k,value=v)for k,v in partial.items())
  detail=(f'First guest completes {partial["completed_fixture_controls"]} fixtures/{partial["admitted_instances"]:,} admissions/{partial["timed_requests"]:,} matching timed requests and {partial["exact_CPU_sum_groups"]:,} exact CPU-counter sums. 'if partial else'')
  text=f'Low-call cohort incomplete:phase={state["phase"]},KVM attempts={state["KVM_boots"]}. {detail}The second guest,combined prices and complete JIT readback remain pending;state and compressed logs are retained. No new function coverage,agent decision or application benefit promoted. [CSV](results.csv);raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
