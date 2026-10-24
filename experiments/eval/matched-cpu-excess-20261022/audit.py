#!/usr/bin/env python3
"""Read paired CPU differences independently from original guest tables."""
import argparse,collections,csv,gzip,json,math
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def quantiles(v):
 v=sorted(v);n=len(v);return dict(median_ns=(v[(n-1)//2]+v[n//2])/2,p05_ns=v[(n+19)//20-1],p95_ns=v[(19*n+19)//20-1],nonpositive_pairs=sum(x<=0 for x in v))
def audit(raw,report):
 plan=record(raw/'plan.json.gz');snapshots=0
 for source in plan['sources']:
  for name in source['files']:assert(raw/source['name']/name).read_bytes()==(Path(source['source_run'])/name).read_bytes();snapshots+=1
 rows=list(csv.DictReader(report.open()));recipe={(r['function'],int(r['copy']),r['arm'],int(r['workers'])):r for r in rows if r['kind']=='recipe_CPU_difference'};apps={(r['workload'],int(r['copy']),int(r['size']),int(r['workers'])):r for r in rows if r['kind']=='application_CPU_difference'};numeric=recipe_pairs=app_pairs=cpu_sums=recipe_nonpositive_medians=recipe_nonpositive_pairs=application_nonpositive_pairs=0
 def numbers(row,expected):
  nonlocal numeric
  for key,value in expected.items():
   if isinstance(value,(F,float)):assert math.isclose(float(row[key]),float(value),rel_tol=1e-12,abs_tol=1e-12),(key,row[key],str(value))
   else:assert int(row[key])==value,(key,row[key],value)
   numeric+=1
 source=raw/'witnessed/source';original=record(source/'plan.json.gz');assert len(original['functions'])==27 and original['counts']==[0,1,1024,16384]and original['replays']==16
 retained={(r['function'],int(r['copy']),r['arm'],int(r['workers']),int(r['block'])):r for r in table(raw/'recipe-pairs.csv.gz')}
 for copy in [1,2]:
  for fixture,function in original['functions'].items():
   cases=table(source/f'copy-{copy}'/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block'])):r for r in cases};assert len(idx)==len(cases)==1536
   for workers in [8,16]:
    divisor=workers*16*(16384-1024)
    for arm in ['compiled-a','compiled-b','compiled-c']:
     values=[]
     for block in range(48):
      c=int(idx[arm,workers,16384,block]['cpu_total_ns'])-int(idx[arm,workers,1024,block]['cpu_total_ns']);n=int(idx['native',workers,16384,block]['cpu_total_ns'])-int(idx['native',workers,1024,block]['cpu_total_ns']);saved=retained[function,copy,arm,workers,block];assert int(saved['compiled_difference_ns'])==c and int(saved['native_difference_ns'])==n and int(saved['extra_calls'])==divisor
      assert all(int(idx[a,workers,count,block]['requests'])==workers*16 for a in [arm,'native']for count in [1024,16384]);values.append(F(c-n,divisor));recipe_pairs+=1
     numbers(recipe[function,copy,arm,workers],dict(blocks=48,low=1024,high=16384,extra_calls_per_batch=divisor,**quantiles(values)))
     q=quantiles(values);recipe_nonpositive_medians+=q['median_ns']<=0;recipe_nonpositive_pairs+=q['nonpositive_pairs']
 assert len(recipe)==324 and len(retained)==recipe_pairs==15552
 retained={(r['workload'],int(r['copy']),int(r['size']),int(r['workers']),int(r['block']),int(r['replay'])):r for r in table(raw/'application-pairs.csv.gz')}
 for workload,prefix,selected,native in [('git','mixed','selected','native-candidate'),('openssl','scale','proposal','native-128')]:
  for copy in [1,2]:
   base=raw/workload/f'{prefix}-{copy}';timings=table(base/'batches.csv.gz');data=table(base/'jobs.csv.gz');groups=collections.defaultdict(dict);jobs=collections.defaultdict(list)
   for r in timings:
    if r['stage']=='timed'and r['arm']in [selected,native]:groups[int(r.get('size',0)),int(r['workers']),int(r['block']),int(r['replay'])][r['arm']]=r
   for r in data:
    if r['stage']=='timed'and r['arm']in [selected,native]:jobs[int(r.get('size',0)),int(r['workers']),int(r['block']),int(r['replay']),r['arm']].append(r)
   population=collections.defaultdict(list)
   for (size,workers,block,replay),pair in groups.items():
    assert set(pair)=={selected,native};a=pair[selected];b=pair[native];aj=jobs[size,workers,block,replay,selected];bj=jobs[size,workers,block,replay,native];assert len(aj)==len(bj)==int(a['jobs'])==int(b['jobs'])==workers
    for arm in [selected,native]:assert sum(int(x['task_clock_ns'])for x in jobs[size,workers,block,replay,arm])==int(pair[arm]['task_clock_ns']);cpu_sums+=1
    requests=sum(int(x['commands'])for x in aj);assert requests==sum(int(x['commands'])for x in bj)>0
    saved=retained[workload,copy,size,workers,block,replay];expected=dict(jobs=workers,compiled_requests=requests,compiled_CPU_ns=int(a['task_clock_ns']),native_CPU_ns=int(b['task_clock_ns']),compiled_wall_ns=int(a['batch_ns']),native_wall_ns=int(b['batch_ns']))
    assert all(int(saved[k])==v for k,v in expected.items());population[size,workers].append(expected);app_pairs+=1
   for (size,workers),group in population.items():
    assert len(group)==(96 if workload=='git'else 40);count=sum(x['jobs']for x in group);requests=sum(x['compiled_requests']for x in group);c=sum(x['compiled_CPU_ns']for x in group);n=sum(x['native_CPU_ns']for x in group)
    expected=dict(blocks=len(group),jobs=count,compiled_requests=requests,compiled_CPU_total_ns=c,native_CPU_total_ns=n,CPU_difference_total_ns=c-n,CPU_difference_mean_ns_per_job=F(c-n,count),compiled_CPU_mean_ns_per_job=F(c,count),native_CPU_mean_ns_per_job=F(n,count),provider_requests_per_job=F(requests,count),whole_job_CPU_difference_ns_per_provider_request=F(c-n,requests),**quantiles([F(x['compiled_CPU_ns']-x['native_CPU_ns'],x['jobs'])for x in group]));numbers(apps[workload,copy,size,workers],expected);application_nonpositive_pairs+=expected['nonpositive_pairs']
 assert len(apps)==30 and len(retained)==app_pairs==1760 and cpu_sums==3520
 counts={r['metric']:r for r in rows if r['kind']=='count'};expected=dict(controlled_functions=27,controlled_denominator=279,recipe_cells=324,recipe_block_pairs=15552,application_cells=30,application_block_pairs=1760,source_KVM_guests=6,recipe_nonpositive_medians=recipe_nonpositive_medians,recipe_nonpositive_pairs=recipe_nonpositive_pairs,application_nonpositive_pairs=application_nonpositive_pairs,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 for key,value in expected.items():numbers(counts[key],dict(value=value))
 assert record(raw/'git/independent-controls.json.gz')['candidate_source_byte_equal']and record(raw/'git/independent-controls.json.gz')['provider_source_byte_equal']
 assert record(raw/'openssl/independent-controls.json.gz')['frozen_artifacts_equal']==6
 proof=dict(independent_numeric_fields=numeric,recipe_block_pairs=recipe_pairs,application_block_pairs=app_pairs,child_CPU_sums=cpu_sums,source_snapshot_files_equal=snapshots,recipe_cells=len(recipe),application_cells=len(apps),controlled_functions=27,controlled_denominator=279,source_KVM_guests=6,recipe_nonpositive_medians=recipe_nonpositive_medians,recipe_nonpositive_pairs=recipe_nonpositive_pairs,application_nonpositive_pairs=application_nonpositive_pairs,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
