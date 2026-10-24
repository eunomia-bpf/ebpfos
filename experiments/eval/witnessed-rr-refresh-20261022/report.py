#!/usr/bin/env python3
"""NULL/empty-table prices retain signed data and their limited input scope."""
import argparse,csv,gzip,io,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);rows=[];state=record(raw/'state.json.gz')
 for key,value in state.items():rows.append(dict(kind='orchestration',metric=key,value=value))
 for key,value in record(raw/'plan.json.gz').items():rows.append(dict(kind='protocol',metric=key,value=value))
 rows.append(dict(kind='protocol',metric='data_run',value=str(raw)))
 if(raw/'eligibility.csv.gz').exists():rows.extend(dict(kind='generic_intake',**r)for r in table(raw/'eligibility.csv.gz'))
 if(raw/'compiler-results.json.gz').exists():rows.extend(dict(kind='compiler',**r)for r in record(raw/'compiler-results.json.gz'))
 if(raw/'native.csv.gz').exists():rows.extend(dict(kind='native_host_check',**r)for r in table(raw/'native.csv.gz'))
 proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};complete=bool(proof.get('new_controlled_names'))
 if complete:
  proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items())
  for copy in [1,2]:
   guest=raw/f'paired/copy-{copy}';rows.extend(dict(kind='admission',stage='paired',copy=copy,**r)for r in table(guest/'admission.csv.gz'));cases=table(guest/'cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count'])):int(r['job_ns'])for r in cases};prices={}
   for arm in ['native','older','older-copy','latest']:
    values=[F(idx[arm,b,16384]-idx[arm,b,4096],16*(16384-4096))for b in range(48)];q=statistics.quantiles(values,n=4,method='inclusive');prices[arm]=statistics.median(values);rows.append(dict(kind='per_call_price',copy=copy,arm=arm,clock='hpet',low=4096,high=16384,replays=16,blocks=48,median_ns=float(prices[arm]),q25_ns=float(q[0]),q75_ns=float(q[2]),nonpositive=sum(v<=0 for v in values),scope='additional source plus private policy0..3 and original timeslice25 recipe,loop and test-API/control variance;not isolated body/binding cost'))
   for r in rows:
    if r['kind']=='per_call_price'and r['copy']==copy:r.update(native_ns=float(prices['native']),ratio_native=float(prices[r['arm']]/prices['native'])if prices['native']>0 else'')
   guest=raw/f'cpu-scale/copy-{copy}';rows.extend(dict(kind='admission',stage='CPU scale',copy=copy,**r)for r in table(guest/'rt-interval-admission.csv.gz'));cases=table(guest/'rt-interval-cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
   for workers in [8,16]:
    denominator=workers*16*(16384-1024)
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     native=[int(idx['native',b,16384,workers][column])-int(idx['native',b,1024,workers][column])for b in range(48)]
     for arm in ['native','compiled-a','compiled-b','compiled-c']:
      values=[int(idx[arm,b,16384,workers][column])-int(idx[arm,b,1024,workers][column])for b in range(48)];v=sorted(F(x,denominator)for x in values);available=all(n>0 for n in native);row=dict(kind='scale_price',copy=copy,workers=workers,arm=arm,clock=clock,low=1024,high=16384,replays=16,blocks=48,median_ns=float(statistics.median(v)),p05_ns=float(v[math.ceil(len(v)/20)-1]),p95_ns=float(v[math.ceil(19*len(v)/20)-1]),nonpositive=sum(x<=0 for x in values),ratio_available=int(available),extra_calls=denominator,scope='signed sequential count-window differences;recipe,loop,test API and accounting variance remain;CPU may include host descheduling;parallel wall per aggregate call is not latency')
      if available:
       ratios=sorted(F(c,n)for c,n in zip(values,native));row.update(ratio_median=float(statistics.median(ratios)),ratio_p95=float(ratios[math.ceil(19*len(ratios)/20)-1]))
      rows.append(row)
  for workers in [8,16]:
   group=[r for r in rows if r['kind']=='scale_price'and r['clock']=='task-clock'and r['workers']==workers and r['arm']!='native'];eligible=all(r['ratio_available']and not r['nonpositive']for r in group);rows.append(dict(kind='CPU_summary',workers=workers,loaded_instances=6,completed_guest_copies=2,eligible=int(eligible),paired_ratio_median=max(r['ratio_median']for r in group)if eligible else'',paired_ratio_p95=max(r['ratio_p95']for r in group)if eligible else'',scope='worst of six separately loaded instances;private policy0..3 and original timeslice25 recipe only'))
  if(raw/'report-path-recovery.json.gz').exists():rows.extend(dict(kind='report_recovery',metric=k,value=v)for k,v in record(raw/'report-path-recovery.json.gz').items())
  def span(kind,clock,arm_set,key,workers=None):
   v=[float(r[key])for r in rows if r['kind']==kind and r['clock']==clock and r['arm']in arm_set and(workers is None or r.get('workers')==workers)];return f'{min(v):.3f}–{max(v):.3f}'
  compiled=span('per_call_price','hpet',['older','older-copy','latest'],'median_ns');native=span('per_call_price','hpet',['native'],'median_ns');cpu=span('scale_price','task-clock',['compiled-a','compiled-b','compiled-c'],'median_ns');ncpu=span('scale_price','task-clock',['native'],'median_ns')
  text=f'get_rr_interval_rt adds one controlled name, bringing reports to 29/279, for quiescent private policy values0..3 and the original sched_rr_timeslice initializer25. Single-caller additional recipe/loop costs are {compiled}ns compiled versus {native}ns native; at eight/sixteen callers, guest CPU differences are {cpu}ns versus {ncpu}ns per additional call. Four KVM runs admit102 instances and check614,400 timed requests/9,216 boundaries;36,864 worker CPU records sum in3,072 groups. Source calls remain in102 stock-JIT instances. Costs include recipe,loop,test API and accounting work, with possible host descheduling; sixteen callers share eight guest CPUs. Generic verifier extensions/cap2,048 versus upstream256; no compiler/idiom/verifier change, live scheduler behavior, agent decision or application-benefit claim. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 elif proof:
  rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items());text=f'get_rr_interval_rt remains unpriced: {proof["compiler_failure"]}. The compiler comparison is {proof["previous_source_key"][:12]} to {proof["compiler_source_key"][:12]}; the existing private-object recipe is unchanged. Caller and callee argument layouts still cannot be bound. Independent native host checks cover 20,528 requests/692,224 calls over policy values0..3 and the original timeslice25 in private16KiB storage. This is a host diagnostic: zero KVM attempts, admissions, new controlled prices or agent credit; controlled coverage stays28/279. Owner lane {proof["owner_lane"]}. No compiler, source or verifier edits; whole compiled-kernel overhead remains unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 else:text=f'RT policy-reader refresh is incomplete: phase {state["phase"]}, {state["KVM_boots"]} KVM attempts. No new controlled price or application benefit promoted. [CSV](results.csv); raw `results/{raw.name}/`.\n'

 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
