#!/usr/bin/env python3
"""Independent exact-rational readback of active-caller throughput and native ratios."""
import argparse,csv,gzip,json,math
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(values):
 v=sorted(values);n=len(v);return dict(median=(v[(n-1)//2]+v[n//2])/2,p05=v[(n+19)//20-1],p95=v[(19*n+19)//20-1])
def audit(raw,report):
 with report.open()as stream:rows=list(csv.DictReader(stream))
 plan=record(raw/'plan.json.gz');numeric=ranges=flags=snapshots=0;evidence={}
 def equal(saved,origin):
  nonlocal snapshots
  assert gzip.decompress(saved.read_bytes())==gzip.decompress(origin.read_bytes()),str(saved);snapshots+=1
 for label,origin in plan['sources'].items():
  for name in ['plan.json.gz','state.json.gz','report.csv.gz']:equal(raw/label/name,Path(origin)/name)
 def check(target,key,value):
  nonlocal numeric
  assert math.isclose(float(target[key]),float(value),rel_tol=1e-12,abs_tol=1e-10),(target['function'],target['arm'],key,target[key],str(value));numeric+=1
 def evaluate(target,indexed,keys,reference):
  a=[indexed[target['arm'],8,k]for k in keys];b=[indexed[target['arm'],16,k]for k in keys];values={}
  for label,series in [('throughput_vs_eight',[F(2*x,y)for x,y in zip(a,b)]),('batch_growth',[F(y,x)for x,y in zip(a,b)]),('per_caller_throughput_vs_eight',[F(x,y)for x,y in zip(a,b)])]:
   for stat,v in stats(series).items():check(target,label+'_'+stat,v);values[label+'_'+stat]=v
  check(target,'throughput_gain_percent_median',100*(values['throughput_vs_eight_median']-1));check(target,'ratio_of_mean_throughput',F(2*sum(a),sum(b)))
  if reference:
   for workers in [8,16]:
    for stat,v in stats([F(indexed[target['arm'],workers,k],indexed[reference,workers,k])for k in keys]).items():check(target,f'paired_native_ratio_at{workers}_'+stat,v);values[f'paired_native_ratio_at{workers}_'+stat]=v
   overhead=[F(indexed[target['arm'],16,k]*indexed[reference,8,k],indexed[reference,16,k]*indexed[target['arm'],8,k])for k in keys]
   for stat,v in stats(overhead).items():check(target,'relative_native_overhead_change_'+stat,v)
  assert int(target['paired_windows'])==len(keys)and target['oversubscribed_after']=='True'
  return values
 fp=record(raw/'functions/plan.json.gz');origin=Path(plan['sources']['functions']);overrides=record(origin/'copy-overrides.json.gz')if(origin/'copy-overrides.json.gz').exists()else{}
 targets={(r['function'],int(r['copy']),r['arm']):r for r in rows if r['kind']in ['function_instance','function_native']};assert len(targets)==216
 for copy in [1,2]:
  for fixture,function in fp['functions'].items():
   p=raw/'functions'/f'copy-{copy}'/(fixture+'-cases.csv.gz');equal(p,origin/overrides.get(str(copy),f'copy-{copy}')/p.name);cases=table(p);indexed={(r['arm'],int(r['workers']),int(r['block'])):int(r['batch_ns'])for r in cases if r['count']=='1024'and r['workers']in ['8','16']};assert len(indexed)==384
   for arm in fp['arms']:evidence[function,copy,arm]=evaluate(targets[function,copy,arm],indexed,list(range(48)),None if arm=='native'else'native')
 for row in rows:
  if row['kind']=='function_summary':
   compiled=[v for(f,c,a),v in evidence.items()if f==row['function']and a!='native'];native=[v for(f,c,a),v in evidence.items()if f==row['function']and a=='native']
   for field in ['throughput_vs_eight_median','throughput_vs_eight_p05','paired_native_ratio_at8_median','paired_native_ratio_at16_median','paired_native_ratio_at8_p95','paired_native_ratio_at16_p95']:
    for stat,value in [('min',min(v[field]for v in compiled)),('max',max(v[field]for v in compiled))]:assert math.isclose(float(row[field+'_'+stat]),float(value),rel_tol=1e-12);ranges+=1
   for field in ['throughput_vs_eight_median','throughput_vs_eight_p05']:
    for stat,value in [('min',min(v[field]for v in native)),('max',max(v[field]for v in native))]:assert math.isclose(float(row['native_'+field+'_'+stat]),float(value),rel_tol=1e-12);ranges+=1
  elif row['kind']=='function_gain_count':
   field='throughput_vs_eight_'+row['statistic'];threshold=F(100+int(row['threshold_percent']),100);passed=0
   for function in fp['functions'].values():
    group=[v for(f,c,a),v in evidence.items()if f==function and(a=='native')==(row['population']=='native')];assert len(group)==int(row['instances_per_function']);passed+=all(v[field]>=threshold for v in group)
   assert int(row['value'])==passed;flags+=1
 app_targets={(int(r['copy']),r['arm']):r for r in rows if r['kind']=='application'};assert len(app_targets)==8
 for copy in [1,2]:
  p=raw/'application'/f'copy-{copy}.csv.gz';equal(p,Path(plan['sources']['application'])/f'mixed-{copy}/batches.csv.gz');cases=table(p);indexed={(r['arm'],int(r['workers']),(int(r['block']),int(r['replay']))):int(r['batch_ns'])for r in cases if r['stage']=='timed'and r['workers']in ['8','16']};assert len(indexed)==768
  for arm in ['original','selected','native-source','native-zlib']:evaluate(app_targets[copy,arm],indexed,[(b,r)for b in range(24)for r in range(4)],'native-source'if arm in ['original','selected']else None)
 counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'};assert counts==dict(functions=27,function_instances=162,native_function_instances=54,application_cells=8,source_KVM_guests=4,source_function_admissions=2592,source_function_timed_requests=123420672,source_Git_outputs=23936,new_KVM_boots=0,new_agent_credit_ns=0)
 result=dict(function_instances=162,native_function_instances=54,application_cells=8,independent_Fraction_fields=numeric,independent_range_fields=ranges,independent_threshold_counts=flags,source_snapshot_payloads_equal=snapshots,new_KVM_boots=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(result))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
