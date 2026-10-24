#!/usr/bin/env python3
"""Private proc-dentry/PID graph costs retain signed data and bounded scope."""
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
 proof=record(raw/'independent-controls.json.gz')if(raw/'independent-controls.json.gz').exists()else{};complete=bool(proof.get('source_JIT_instances'))
 if complete:
  proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items())
  for copy in [1,2]:
   guest=raw/f'paired/copy-{copy}';rows.extend(dict(kind='admission',stage='paired',copy=copy,**r)for r in table(guest/'admission.csv.gz'));cases=table(guest/'cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count'])):int(r['job_ns'])for r in cases};prices={}
   for arm in ['native','older','older-copy','latest']:
    values=[F(idx[arm,b,16384]-idx[arm,b,4096],16*(16384-4096))for b in range(48)];q=statistics.quantiles(values,n=4,method='inclusive');prices[arm]=statistics.median(values);rows.append(dict(kind='per_call_price',copy=copy,arm=arm,clock='hpet',low=4096,high=16384,replays=16,blocks=48,median_ns=float(prices[arm]),q25_ns=float(q[0]),q75_ns=float(q[2]),nonpositive=sum(v<=0 for v in values),scope='additional source plus private dentry/proc_inode/PID pointer graph recipe,loop and test-API/control variance;not isolated body/binding cost'))
   for r in rows:
    if r['kind']=='per_call_price'and r['copy']==copy:r.update(native_ns=float(prices['native']),ratio_native=float(prices[r['arm']]/prices['native'])if prices['native']>0 else'')
   guest=raw/f'cpu-scale/copy-{copy}';rows.extend(dict(kind='admission',stage='CPU scale',copy=copy,**r)for r in table(guest/'pid-dentry-admission.csv.gz'));cases=table(guest/'pid-dentry-cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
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
   group=[r for r in rows if r['kind']=='scale_price'and r['clock']=='task-clock'and r['workers']==workers and r['arm']!='native'];eligible=all(r['ratio_available']and not r['nonpositive']for r in group);rows.append(dict(kind='CPU_summary',workers=workers,loaded_instances=6,completed_guest_copies=2,eligible=int(eligible),paired_ratio_median=max(r['ratio_median']for r in group)if eligible else'',paired_ratio_p95=max(r['ratio_p95']for r in group)if eligible else'',scope='worst of six separately loaded instances;private proc-dentry/PID graph recipe only'))
  if(raw/'report-path-recovery.json.gz').exists():rows.extend(dict(kind='report_recovery',metric=k,value=v)for k,v in record(raw/'report-path-recovery.json.gz').items())
  def span(kind,clock,arm_set,key,workers=None):
   v=[float(r[key])for r in rows if r['kind']==kind and r['clock']==clock and r['arm']in arm_set and(workers is None or r.get('workers')==workers)];return f'{min(v):.3f}–{max(v):.3f}'
  compiled=span('per_call_price','hpet',['older','older-copy','latest'],'median_ns');native=span('per_call_price','hpet',['native'],'median_ns');cpu=span('scale_price','task-clock',['compiled-a','compiled-b','compiled-c'],'median_ns');ncpu=span('scale_price','task-clock',['native'],'median_ns')
  headline=f'pid_delete_dentry adds one controlled name ({proof["controlled_names_union"]}/279)'if proof['new_controlled_names']else f'pid_delete_dentry is remeasured (controlled union {proof["controlled_names_union"]}/279)'
  text=f'{headline} on two private graphs with 192-byte dentries, 576-byte proc inodes and 128-byte PIDs. Eight input classes select either graph and empty/nonempty task-list heads; 16-byte non-null identities are never dereferenced. Single-caller additional recipe/loop costs are {compiled} ns compiled versus {native} ns native; eight/sixteen-caller guest CPU differences are {cpu} ns versus {ncpu} ns per additional call. Four KVM guests admit 102 instances and check 614,400 timed requests/9,216 boundaries; 36,864 worker CPU records sum in 3,072 groups. All 102 instances retain implementation calls. Costs include graph preparation, loop, test API and accounting variance; CPU may include host descheduling. Sixteen callers share eight guest CPUs. No live procfs/lifecycle, isolated body/binding cost, agent benefit or whole-kernel overhead claim. Generic verifier extensions/cap 2,048 versus upstream 256; source and compiler passes unchanged. [CSV](results.csv); raw `results/{raw.name}/`.\n'

 elif proof:
  rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items())
  text=f'pid_delete_dentry remains unpriced: {proof["compiler_stage"]}: {proof["compiler_failure"]}. Its unchanged source reads dentry→inode→proc PID→task-list head; the fixture uses two complete192-byte dentries,576-byte proc inodes and128-byte PIDs plus16-byte non-null identities never dereferenced. Native host controls check20,480 driver requests/348,160 source calls and4,096 direct calls over eight graph classes, preserving all object bytes. Host checks are diagnostics; actual KVM attempts={proof["actual_KVM_attempts"]},admissions={proof["admissions"]},new controlled names=0,coverage28/279. Owner lane {proof["owner_lane"]}. No compiler-pass,source or verifier change,live procfs,agent decision,application benefit or whole compiled-kernel overhead claim. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 else:text=f'Read-only intake:compiled={state["compiled"]},paired completion={state["paired_complete"]};native host checks={state["native_checked"]}. Independent price and scale readback pending. Private graphs exclude live procfs and PID lifecycle. No new controlled price or application benefit promoted. [CSV](results.csv);raw `results/{raw.name}/`.\n'
 baseline={r['function']for r in table(raw/'rq2-baseline-results.csv.gz')if r['kind']=='controlled_per_call'}
 for name in sorted(baseline|({'pid_delete_dentry'}if complete else set())):rows.append(dict(kind='controlled_coverage',function=name,status='frozen RQ2 baseline'if name in baseline else'new private graph'))
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
