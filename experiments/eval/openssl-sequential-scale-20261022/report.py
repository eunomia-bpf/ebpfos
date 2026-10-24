#!/usr/bin/env python3
"""Read complete-job wall/CPU measurements; no isolated SHA-call attribution."""
import argparse,csv,gzip,io,json,math
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
ARMS=['original','proposal','native-16','native-128','openssl-default']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))if p.exists()else[]
def quantile(values,p):
 values=sorted(values);position=(len(values)-1)*p;lo=math.floor(position);hi=math.ceil(position);return values[lo]+(values[hi]-values[lo])*(position-lo)
def read(run):
 plan=record(run/'plan.json.gz');fixtures=record(run/'fixtures.json.gz')if(run/'fixtures.json.gz').exists()else{};copies={};sums=0;complete=record(run/'state.json.gz')['complete']
 for copy in [1,2]:
  source=run/('scale-'+str(copy));jobs=table(source/'jobs.csv.gz');batches=table(source/'batches.csv.gz');groups=defaultdict(list)
  for r in jobs:
   key=tuple(r[k]for k in ['stage','size','workers','arm','block','replay','ordinal']);groups[key].append(r)
   if r['digest']!=fixtures[r['size']]:raise ValueError('SHA digest differs')
   if int(r['failures']):raise ValueError('provider failure')
  for b in batches:
   key=tuple(b[k]for k in ['stage','size','workers','arm','block','replay','ordinal']);parts=groups[key]
   if len(parts)!=int(b['jobs']):
    if not complete:continue
    raise ValueError('incomplete child readback')
   if sum(int(r['task_clock_ns'])for r in parts)!=int(b['task_clock_ns']):raise ValueError('child task-clock sum differs')
   sums+=1
  copies[copy]=dict(jobs=jobs,batches=batches,owners=table(source/'owners.csv.gz'),clock=table(source/'clock.csv.gz'),complete=table(source/'complete.csv.gz'))
 return plan,copies,sums
def report(run,dest=None):
 run=Path(run).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);state=record(run/'state.json.gz');plan,copies,sums=read(run);rows=[]
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 previous={}
 if state['complete']:
  _,reference,_=read(Path(plan['controller_reference_run']))
  for copy,data in reference.items():
   for r in data['batches']:
    if r['stage']=='timed':previous.setdefault((copy,int(r['size']),int(r['workers']),r['arm']),[]).append(r)
 jobs=[r for copy in copies.values()for r in copy['jobs']]
 for metric,value in dict(attempted_KVM_guests=state['KVM_attempts'],completed_KVM_guests=sum(bool(c['complete'])for c in copies.values()),checked_digests=len(jobs),provider_receipts=sum(r['arm']!='openssl-default'for r in jobs),private_owners=sum(len(c['owners'])for c in copies.values()),child_counter_sum_groups=sums,partial_batch_readouts=sum(len(c['batches'])for c in copies.values())-sums,zero_child_task_clocks=sum(int(r['task_clock_ns'])==0 for r in jobs),compiled_provider_requests=sum(int(r['commands'])for r in jobs if r['compiled']=='1'),new_agent_credit_ns=0,complete=state['complete'],maximum_concurrent_guests=plan['concurrent_guests']).items():add('count',metric=metric,value=value)
 for copy,data in copies.items():
  source=run/('scale-'+str(copy));rc=source/'control.rc.gz'
  if rc.exists():add('guest_outcome',copy=copy,value=gzip.decompress(rc.read_bytes()).decode().strip(),method='controller return code')
  error=source/'stderr.gz'
  if rc.exists()and gzip.decompress(rc.read_bytes()).strip()!=b'0'and error.exists()and gzip.decompress(error.read_bytes()).strip():add('guest_message',copy=copy,value=gzip.decompress(error.read_bytes()).decode().strip().splitlines()[0],method='first raw controller stderr line;full output retained')
  for owner in data['owners']:add('owner',copy=copy,**owner)
  cells=defaultdict(dict)
  for r in data['batches']:
   if r['stage']=='timed':cells[(int(r['size']),int(r['workers']),r['arm'])][(int(r['block']),int(r['replay']))]=r
  if not state['complete']:continue
  for size in plan['sizes']:
   for workers in plan['workers']:
    for clock,column in [('wall','batch_ns'),('task-clock','task_clock_ns')]:
     for arm in ARMS:
      cell=cells[size,workers,arm];values=[int(r[column])for r in cell.values()];total=sum(values)
      add('price',copy=copy,size=size,workers=workers,arm=arm,clock=clock,mean_batch_ns=total/len(values),ns_per_job=total/(len(values)*workers),jobs_per_second=len(values)*workers*1e9/total,method='40 batches;aggregate cost/jobs is not latency')
      prior=previous[copy,size,workers,arm];assert len(prior)==len(values)
      add('schedule_comparison',copy=copy,size=size,workers=workers,arm=arm,native='earlier-concurrent',clock=clock,ratio=total/sum(int(r[column])for r in prior),method='same-arm aggregate cost;sequential/earlier concurrent;observational,not a scheduling effect')
     for arm in ARMS[:2]:
      compiled=cells[size,workers,arm]
      for native in ARMS[2:]:
       reference=cells[size,workers,native];ratios=[int(compiled[k][column])/int(reference[k][column])for k in sorted(compiled)if int(reference[k][column])]
       add('native_comparison',copy=copy,size=size,workers=workers,arm=arm,native=native,clock=clock,ratio=sum(int(r[column])for r in compiled.values())/sum(int(r[column])for r in reference.values()),paired_median=quantile(ratios,.5),paired_p95=quantile(ratios,.95),method='ratio of sums;40 paired batches;linear empirical quantiles;native batching explicit')
     baseline=cells[size,workers,'original'];proposal=cells[size,workers,'proposal'];gain=100*(1-sum(int(r[column])for r in proposal.values())/sum(int(r[column])for r in baseline.values()))
     add('forced_gain',copy=copy,size=size,workers=workers,clock=clock,percent=gain,method='retained proposal forced;no new decision or agent credit')
    for arm in ARMS:
     one=cells[size,1,arm];cell=cells[size,workers,arm]
     add('scaling',copy=copy,size=size,workers=workers,arm=arm,clock='wall',ratio=workers*sum(int(r['batch_ns'])for r in one.values())/sum(int(r['batch_ns'])for r in cell.values()),method='aggregate jobs/second versus one caller;16 callers share8 guest CPUs')
  add('clock',copy=copy,value=str(data['clock']),method='HPET;two sequential eight-vCPU guests on shared16-core host')
 add('protocol',metric='CPU_scope',value=plan['CPU_scope']);add('protocol',metric='wall_scope',value=plan['wall_scope']);add('protocol',metric='orders',value=plan['orders']);add('protocol',metric='placement',value=plan['placement'])
 fields=['kind','copy','stage','size','workers','arm','native','clock','metric','value','mean_batch_ns','ns_per_job','jobs_per_second','ratio','paired_median','paired_p95','percent','method','worker','map_id','cpu'];stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000
 if state['complete']:
  def span(kind,key,**filters):
   values=[float(r[key])for r in rows if r['kind']==kind and r.get('size')==64<<20 and r.get('workers')in[8,16]and all(r.get(k)==v for k,v in filters.items())];return f'{min(values):.3f}–{max(values):.3f}'
  paragraph=(f'On 64 MiB files at eight/sixteen callers, retained SHA batch128 costs {span("native_comparison","paired_median",arm="proposal",native="native-128",clock="task-clock")}x matched native-source task-clock and {span("native_comparison","paired_median",arm="proposal",native="native-128",clock="wall")}x wall time; task-clock versus OpenSSL default is {span("native_comparison","paired_median",arm="proposal",native="openssl-default",clock="task-clock")}x. Forced batch128 reduces task-clock by {span("forced_gain","percent",clock="task-clock")}% versus original batch16. Two sequential eight-vCPU KVM copies validate {len(jobs):,} digests and 64 private owners. CSV covers 1/2/4/8/16 callers, 1/64 MiB files, empirical tails and 200 cost ratios against the earlier concurrent cohort. Controller, six compiled/native inputs and fixtures are byte-identical; cross-study ratios are observational. Child task-clock includes OpenSSL/descendants and can include host descheduling; wall includes counter setup. Costs include process/file/provider/test-API work; isolated SHA-call cost and individual latency remain unmeasured. The host is shared with other lanes; sixteen callers share eight guest CPUs. Generic verifier extensions/cap 2048 versus upstream 256. No new agent decision or credit; whole compiled-kernel overhead unmeasured.')
 else:paragraph='OpenSSL scale attempt stopped during '+state['phase']+': '+' '.join(str(state.get('error','incomplete')).split())+f'. {len(jobs)} completed job readbacks; partial raw digest/receipt files remain retained. No complete scale comparison or new agent credit. CSV records saved outcomes; native and compiled workload results require a completed KVM guest.'
 if plan.get('prior_runs'):paragraph+=' Earlier [build](setup-refusal/results.csv) and [receipt-check](receipt-refusal/results.csv) refusals retain zero/two KVM attempts, without timing results.'
 paragraph+=f' [CSV](results.csv); raw `results/{run.name}/`.\n'
 (dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(paragraph);(run/'report.csv.gz').write_bytes(gzip.compress(payload));(run/'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.run,a.report_dir)
