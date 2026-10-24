#!/usr/bin/env python3
"""Recompute application scaling from frozen batch clocks and job counts."""
import argparse,csv,gzip,json,math
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def quantiles(values):
 v=sorted(values);n=len(v);return dict(paired_median=(v[(n-1)//2]+v[n//2])/2,paired_p05=v[math.ceil(.05*n)-1],paired_p95=v[math.ceil(.95*n)-1])
def audit(raw,report):
 plan=record(raw/'plan.json.gz');numeric=snapshots=paired=guests=outputs=0;data={};references={}
 for source in plan['sources']:
  label=source['label'];base=raw/label;origin=Path(source['source_run'])
  for saved,original in [(name,origin/name)for name in ['plan.json.gz','state.json.gz','report.csv.gz']]+[(f'batches-{copy}.csv.gz',origin/f'{source["guest_prefix"]}-{copy}/batches.csv.gz')for copy in [1,2]]:
   assert gzip.decompress((base/saved).read_bytes())==gzip.decompress(original.read_bytes());snapshots+=1
  counts={r['metric']:r['value']for r in table(base/'report.csv.gz')if r['kind']=='count'};guests+=int(counts['completed_KVM_boots'if label=='git'else'completed_KVM_guests']);outputs+=int(counts['exact_Git_jobs'if label=='git'else'checked_digests'])
  for copy in [1,2]:
   for r in table(base/f'batches-{copy}.csv.gz'):
    if r['stage']!='timed':continue
    case='mixed'if label=='git'else r['size'];key=(label,case,copy,r['arm'],int(r['workers']));data.setdefault(key,[]).append((int(r['block']),int(r['replay']),int(r['batch_ns']),int(r['task_clock_ns'])))
 with report.open()as stream:rows=list(csv.DictReader(stream))
 prices=ratios=scaling=0;seen=set()
 def values(label,case,copy,arm,workers,clock):
  part=sorted(data[label,case,copy,arm,workers]);n=96 if label=='git'else 40;assert len(part)==n and len({(b,r)for b,r,w,c in part})==n
  v=[r[2 if clock=='wall'else 3]for r in part];assert min(v)>0;return v
 def equal(row,expected):
  nonlocal numeric
  for key,value in expected.items():assert math.isclose(float(row[key]),float(value),rel_tol=1e-12,abs_tol=1e-12),(row['kind'],row['workload'],row['case'],row['copy'],row['clock'],key);numeric+=1
 for row in rows:
  kind=row['kind']
  if kind not in ['price','native_ratio','scaling']:continue
  label,case,copy,clock=row['workload'],row['case'],int(row['copy']),row['clock'];assert clock in ['wall','task-clock'];compiled='selected'if label=='git'else'proposal';assert row['arm']==compiled or(kind=='price'and row['arm']in(['native-candidate','native-zlib']if label=='git'else['native-128','openssl-default']))
  identity=tuple(row[k]for k in ['kind','workload','case','copy','clock','arm','native','workers','lower_callers','upper_callers']);assert identity not in seen;seen.add(identity)
  if kind=='price':
   workers=int(row['workers']);v=values(label,case,copy,row['arm'],workers,clock);equal(row,dict(timed_batches=len(v),timed_jobs=len(v)*workers,total_ns=sum(v),mean_batch_ns=Fraction(sum(v),len(v)),mean_ns_per_job=Fraction(sum(v),len(v)*workers)));prices+=1
  elif kind=='native_ratio':
   workers=int(row['workers']);a=values(label,case,copy,compiled,workers,clock);b=values(label,case,copy,row['native'],workers,clock);equal(row,dict(timed_batches=len(a),ratio_of_sums=Fraction(sum(a),sum(b)),**quantiles([Fraction(x,y)for x,y in zip(a,b)])));ratios+=1
  else:
   lower,upper=int(row['lower_callers']),int(row['upper_callers']);assert[lower,upper]in plan['intervals'];a=values(label,case,copy,compiled,lower,clock);b=values(label,case,copy,compiled,upper,clock);c=values(label,case,copy,row['native'],lower,clock);d=values(label,case,copy,row['native'],upper,clock)
   # Independently express growth through per-job costs, keeping the factor
   # from eight to sixteen jobs explicit for both clocks.
   cost_comp_low=Fraction(sum(a),lower);cost_comp_high=Fraction(sum(b),upper);cost_native_low=Fraction(sum(c),lower);cost_native_high=Fraction(sum(d),upper)
   cg=cost_comp_low/cost_comp_high if clock=='wall'else cost_comp_high/cost_comp_low;ng=cost_native_low/cost_native_high if clock=='wall'else cost_native_high/cost_native_low;growth=(cost_comp_high/cost_native_high)/(cost_comp_low/cost_native_low)
   v=[Fraction(bv*cv,dv*av)for av,bv,cv,dv in zip(a,b,c,d)];equal(row,dict(paired_windows=len(a),compiled_growth=cg,native_growth=ng,native_normalized_overhead_growth=growth,**quantiles(v)));paired+=len(a);scaling+=1
   assert row['growth_unit']==('aggregate jobs/second growth'if clock=='wall'else'guest CPU/job growth')
 counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'};assert counts==dict(price_cells=prices,native_ratio_cells=ratios,scaling_cells=scaling,paired_window_checks=paired,source_KVM_guests=guests,source_exact_application_outputs=outputs,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 assert(prices,ratios,scaling)==(180,120,72)
 proof=dict(price_cells=prices,native_ratio_cells=ratios,scaling_cells=scaling,paired_window_checks=paired,source_snapshots_byte_equal=snapshots,source_KVM_guests=guests,source_exact_application_outputs=outputs,independent_numeric_fields=numeric,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
