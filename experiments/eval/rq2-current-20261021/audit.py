#!/usr/bin/env python3
"""Check retained RQ2 rows and independently price the matched CRC cells."""
import argparse,collections,csv,gzip,io,json,math
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):
 data=p.read_bytes();data=gzip.decompress(data)if p.suffix=='.gz'else data
 return list(csv.DictReader(io.StringIO(data.decode())))
def median(values):
 values=sorted(values);return(values[(len(values)-1)//2]+values[len(values)//2])/2
def audit(raw,report=None,matched_run=None):
 output=table(report or raw/'report.csv.gz');plan=record(raw/'plan.json.gz');snapshots=0
 for source in plan['sources']:
  if not source['available']:continue
  origin=Path(source['source']);origin=origin if origin.is_absolute()else ROOT/origin
  assert table(raw/(source['label']+'.csv.gz'))==table(origin),source['label'];snapshots+=1
 fact=next(s for s in plan['sources']if s['label']=='matched_git'and s['available']);origin=Path(fact['source']);origin=origin if origin.is_absolute()else ROOT/origin
 source=matched_run or(origin.parent if origin.name=='report.csv.gz'else ROOT/'results/wk-git-crc-matched-cpu-20261022-01')
 assert record(source/'state.json.gz')['complete'];cells=[r for r in output if r['source']=='matched_git'and r['kind']in ['application_CPU_native_ratio','application_native_ratio']];assert len(cells)==20
 indexed={(r['kind'],int(r['copy']),int(r['workers'])):r for r in cells};assert len(indexed)==20
 numeric=windows=0
 for copy in [1,2]:
  batches=table(source/f'mixed-{copy}/batches.csv.gz');timed={(r['arm'],int(r['workers']),int(r['block']),int(r['replay'])):r for r in batches if r['stage']=='timed'}
  for workers in [1,2,4,8,16]:
   for kind,field,clock in [('application_CPU_native_ratio','task_clock_ns','task-clock'),('application_native_ratio','batch_ns','hpet')]:
    row=indexed[kind,copy,workers];left=[int(timed['selected',workers,b,r][field])for b in range(24)for r in range(4)];right=[int(timed['native-candidate',workers,b,r][field])for b in range(24)for r in range(4)];assert min(right)>0;paired=sorted(Fraction(a,b)for a,b in zip(left,right));expected=dict(ratio_native=Fraction(sum(left),sum(right)),paired_ratio_median=median(paired),paired_ratio_p95=paired[math.ceil(.95*len(paired))-1])
    for key,value in expected.items():assert math.isclose(float(row[key]),float(value),rel_tol=1e-12,abs_tol=1e-12),(kind,copy,workers,key);numeric+=1
    assert row['reference']=='native-candidate'and row['arm']=='selected'and row['clock']==clock;windows+=len(paired)
 readonly_available=any(s['label']=='ro'and s['available']for s in plan['sources'])
 if readonly_available:
  ro_table=table(raw/'ro.csv.gz');data_run=Path(next(r['value']for r in ro_table if r['kind']=='protocol'and r['metric']=='data_run'));assert record(data_run/'paired/state.json.gz')['complete']and record(data_run/'cpu-scale/state.json.gz')['complete']
  joined={(int(r['copy']),r['arm']):r for r in output if r['kind']=='controlled_per_call'and r['source']=='ro'};assert len(joined)==6
  for copy in [1,2]:
   rows=table(data_run/f'paired/copy-{copy}/cases.csv.gz');prices={(r['arm'],int(r['block']),int(r['count'])):int(r['job_ns'])for r in rows};n=median([Fraction(prices['native',b,16384]-prices['native',b,4096],16*12288)for b in range(48)])
   for arm in ['older','older-copy','latest']:
    c=median([Fraction(prices[arm,b,16384]-prices[arm,b,4096],16*12288)for b in range(48)])
    for key,value in dict(native_ns=n,compiled_ns=c,ratio_native=c/n).items():assert math.isclose(float(joined[copy,arm][key]),float(value),rel_tol=1e-12,abs_tol=1e-12),(copy,arm,key);numeric+=1
  joined_CPU={int(r['workers']):r for r in output if r['kind']=='controlled_cpu_summary'and r['source']=='ro'};assert set(joined_CPU)=={8,16}
  for workers,row in joined_CPU.items():
   medians=[];tails=[]
   for copy in [1,2]:
    cells=table(data_run/f'cpu-scale/copy-{copy}/dentry-cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count'])):int(r['cpu_total_ns'])for r in cells if int(r['workers'])==workers};n=[idx['native',b,16384]-idx['native',b,1024]for b in range(48)];assert min(n)>0
    for arm in ['compiled-a','compiled-b','compiled-c']:
     c=[idx[arm,b,16384]-idx[arm,b,1024]for b in range(48)];assert min(c)>0;ratios=sorted(Fraction(a,b)for a,b in zip(c,n));medians.append(median(ratios));tails.append(ratios[45])
   for key,value in dict(paired_ratio_median=max(medians),paired_ratio_p95=max(tails)).items():assert math.isclose(float(row[key]),float(value),rel_tol=1e-12),(workers,key);numeric+=1
 prior=raw/'before-results.csv.gz';preserved=0
 if prior.exists()and not readonly_available:
  # Adding a baseline must not change existing price rows or coverage.
  def identity(r):return tuple(sorted((k,v)for k,v in r.items()if v))
  changed={'application_native_ratios','application_CPU_native_ratios'}
  old=[r for r in table(prior)if not(r['kind']=='count'and r['metric']in changed)]
  new=[r for r in output if r['source']!='matched_git'and not(r['kind']=='count'and r['metric']in changed|{'matched_Git_CPU_comparisons','matched_Git_wall_comparisons'})]
  assert collections.Counter(map(identity,old))==collections.Counter(map(identity,new));preserved=len(old)
  a={r['metric']:int(r['value'])for r in table(prior)if r['kind']=='count'};b={r['metric']:int(r['value'])for r in output if r['kind']=='count'}
  assert b['application_native_ratios']==a['application_native_ratios']+10 and b['application_CPU_native_ratios']==a['application_CPU_native_ratios']+10
 if prior.exists()and readonly_available:
  changed={'controlled_names','controlled_gained','controlled_overlap_traced','controlled_per_call_cells','controlled_cpu_scale_names','controlled_cpu_scale_summaries'}
  def identity(r):return tuple(sorted((k,v)for k,v in r.items()if v))
  old=[r for r in table(prior)if r['kind']!='source_status'and not(r['kind']=='count'and r['metric']in changed)]
  new=[r for r in output if r['source']!='ro'and r['kind']!='source_status'and not(r['kind']=='controlled_delta'and r['function']=='d_op_flags')and not(r['kind']=='count'and r['metric']in changed)]
  assert collections.Counter(map(identity,old))==collections.Counter(map(identity,new));preserved=len(old)
  prior_status={r['source']:{k:v for k,v in r.items()if v and k!='scope'}for r in table(prior)if r['kind']=='source_status'};current_status={r['source']:{k:v for k,v in r.items()if v and k!='scope'}for r in output if r['kind']=='source_status'}
  for key,value in prior_status.items():assert current_status[key]==value,key
 counts={r['metric']:int(r['value'])for r in output if r['kind']=='count'}
 for metric,kind in [('application_native_ratios','application_native_ratio'),('application_CPU_native_ratios','application_CPU_native_ratio')]:assert counts[metric]==sum(r['kind']==kind for r in output)
 if readonly_available:
  assert counts['controlled_names']==len({r['function']for r in output if r['kind']=='controlled_per_call'})==28 and counts['controlled_per_call_cells']==213 and counts['controlled_cpu_scale_names']==28 and counts['controlled_cpu_scale_summaries']==56
 assert counts['matched_Git_CPU_comparisons']==counts['matched_Git_wall_comparisons']==10 and counts['new_KVM_boots']==counts['new_agent_credit_ns']==0
 proof=dict(sources=snapshots,matched_CPU_cells=10,matched_wall_cells=10,independent_numeric_fields=numeric,paired_window_checks=windows,prior_rows_preserved=preserved,CSV_bytes=len(gzip.decompress((report or raw/'report.csv.gz').read_bytes()))if(report or raw/'report.csv.gz').suffix=='.gz'else(report or raw/'report.csv.gz').stat().st_size,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);p.add_argument('--matched-run',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report,a.matched_run)
