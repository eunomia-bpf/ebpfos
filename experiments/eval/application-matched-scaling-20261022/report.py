#!/usr/bin/env python3
"""Separate throughput scaling from CPU demand and normalized overhead."""
import argparse,csv,gzip,io,json,math
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def median(v):
 v=sorted(v);return(v[(len(v)-1)//2]+v[len(v)//2])/2
def statistics(v):
 v=sorted(v);return dict(paired_median=float(median(v)),paired_p05=float(v[math.ceil(.05*len(v))-1]),paired_p95=float(v[math.ceil(.95*len(v))-1]))
def report(raw,destination=None):
 dest=destination or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];points=ratios=contrasts=checks=0
 for source in plan['sources']:
  label=source['label'];base=raw/label;facts={r['metric']:r['value']for r in table(base/'report.csv.gz')if r['kind']=='count'};counts=record(base/'state.json.gz');assert counts['complete']
  rows.append(dict(kind='source',workload=label,source=source['source_run'],source_completed_KVM_guests=int(facts['completed_KVM_boots'if label=='git'else'completed_KVM_guests']),source_checked_outputs=int(facts['exact_Git_jobs'if label=='git'else'checked_digests'])))
  cases=[('mixed','selected',['native-candidate','native-zlib'],24,4)]if label=='git'else[(str(size),'proposal',['native-128','openssl-default'],20,2)for size in [1048576,67108864]]
  for copy in [1,2]:
   batches=table(base/f'batches-{copy}.csv.gz')
   for case,compiled,natives,blocks,replays in cases:
    part=[r for r in batches if r['stage']=='timed'and(label=='git'or r['size']==case)];idx={(r['arm'],int(r['workers']),int(r['block']),int(r['replay'])):r for r in part};assert len(idx)==len(part);n=blocks*replays
    for clock,field in [('wall','batch_ns'),('task-clock','task_clock_ns')]:
     values={(a,w):[int(idx[a,w,b,r][field])for b in range(blocks)for r in range(replays)]for a in [compiled]+natives for w in [1,2,4,8,16]};assert all(min(v)>0 for v in values.values())
     for(a,workers),v in values.items():
      rows.append(dict(kind='price',workload=label,case=case,copy=copy,workers=workers,clock=clock,arm=a,timed_batches=n,timed_jobs=n*workers,total_ns=sum(v),mean_batch_ns=float(F(sum(v),n)),mean_ns_per_job=float(F(sum(v),n*workers))));points+=1
     for workers in [1,2,4,8,16]:
      for native in natives:
       left=values[compiled,workers];right=values[native,workers];rows.append(dict(kind='native_ratio',workload=label,case=case,copy=copy,workers=workers,clock=clock,arm=compiled,native=native,timed_batches=n,ratio_of_sums=float(F(sum(left),sum(right))),**statistics([F(a,b)for a,b in zip(left,right)])));ratios+=1
     for lower,upper in plan['intervals']:
      for native in natives:
       cl,cu=values[compiled,lower],values[compiled,upper];nl,nu=values[native,lower],values[native,upper]
       if clock=='wall':cg=F(upper*sum(cl),lower*sum(cu));ng=F(upper*sum(nl),lower*sum(nu));unit='aggregate jobs/second growth'
       else:cg=F(lower*sum(cu),upper*sum(cl));ng=F(lower*sum(nu),upper*sum(nl));unit='guest CPU/job growth'
       growth=F(sum(cu),sum(nu))/F(sum(cl),sum(nl));assert growth==(ng/cg if clock=='wall'else cg/ng)
       paired=[F(c1,n1)/F(c0,n0)for c0,c1,n0,n1 in zip(cl,cu,nl,nu)];checks+=len(paired)
       rows.append(dict(kind='scaling',workload=label,case=case,copy=copy,clock=clock,arm=compiled,native=native,lower_callers=lower,upper_callers=upper,paired_windows=n,growth_unit=unit,compiled_growth=float(cg),native_growth=float(ng),native_normalized_overhead_growth=float(growth),**statistics(paired)));contrasts+=1
 for metric,value in dict(price_cells=points,native_ratio_cells=ratios,scaling_cells=contrasts,paired_window_checks=checks,source_KVM_guests=4,source_exact_application_outputs=50848,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(workload,case,key,clock='wall'):
  part=[float(r[key])for r in rows if r['kind']=='scaling'and r['workload']==workload and r['case']==case and r['clock']==clock and r['lower_callers']==8 and r['upper_callers']==16 and r['native']==('native-candidate'if workload=='git'else'native-128')];return f'{min(part):.3f}–{max(part):.3f}'
 text=f'Doubling callers from eight to sixteen on eight guest CPUs changes Git throughput by {span("git","mixed","compiled_growth")}x compiled/{span("git","mixed","native_growth")}x matched native; 64MiB OpenSSL changes by {span("openssl","67108864","compiled_growth")}x/{span("openssl","67108864","native_growth")}x. Relative compiled/native wall overhead changes by {span("git","mixed","native_normalized_overhead_growth")}x for Git and {span("openssl","67108864","native_normalized_overhead_growth")}x for OpenSSL; CPU/job overhead changes by {span("git","mixed","native_normalized_overhead_growth","task-clock")}x/{span("openssl","67108864","native_normalized_overhead_growth","task-clock")}x. CSV preserves all five caller counts, both native/default baselines, 1MiB/64MiB SHA inputs and 1→8/8→16/1→16 intervals. Matched native runs identical CRC candidate C++ or SHA batch-128 bodies. Growth compares sequential density stages; block labels align within each copy, not simultaneous controls or isolated function calls. Guest task-clock can include host descheduling; CPU demand and whole-job wall time remain separate. Four retained KVM guests checked 50,848 application outputs; this derivation adds zero execution, agent decisions or savings credit. Shared host; sixteen callers oversubscribe eight guest CPUs; generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/` (compressed backing `{plan["raw_backing"]}`).\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
