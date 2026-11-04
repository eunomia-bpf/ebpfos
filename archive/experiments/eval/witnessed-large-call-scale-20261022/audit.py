#!/usr/bin/env python3
"""Independently recompute prices and check retained objects, outputs and archive."""
import argparse,collections,csv,gzip,json,math,sys,tarfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def obj(p):return json.loads(gzip.decompress(p.read_bytes()))
def csvs(p):return list(csv.DictReader(gzip.open(p,'rt')))
def median(values):
 v=sorted(values);n=len(v);return F(v[n//2]+v[(n-1)//2],2)
def stat(values,suffix):
 v=sorted(values);return median(v)if suffix=='median'else v[math.ceil(len(v)*({'p05':.05,'p95':.95}[suffix]))-1]
def audit(raw):
 plan=obj(raw/'plan.json.gz');state=obj(raw/'state.json.gz');assert state['complete']
 rows=list(csv.DictReader(gzip.open(raw/'report.csv.gz','rt')));numeric=oracle=placements=archive_files=source_inputs=thresholds=0;prices={};gains={}
 for copy in [1,2]:
  for fixture,function in plan['functions'].items():
   guest=raw/f'copy-{copy}';prefix=fixture+'-';cases=csvs(guest/(prefix+'cases.csv.gz'));indexed={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):int(r['batch_ns'])for r in cases}
   assert len(indexed)==1536
   loads=csvs(guest/(prefix+'admission.csv.gz'));assert len(loads)==48 and all(r['status']=='admitted'for r in loads)
   workergroups=collections.Counter()
   for r in csvs(guest/(prefix+'workers.csv.gz')):
    worker=int(r['worker']);block=int(r['block']);population=int(r['workers']);start=(block if copy==1 else 47-block)%16;members={(start+i)%16 for i in range(population)}
    assert worker in members and int(r['mask'])==sum(1<<i for i in members)
    assert int(r['cpu'])==worker%8 and int(r['requests'])==16 and int(r['elapsed_ns'])==0
    assert int(r['seed'])==((block+1)*2654435761+worker*7919)&0xffffffff
    assert r['result']==r['expected'];oracle+=1;placements+=1;workergroups[r['arm'],block,int(r['count']),population]+=1
   assert len(workergroups)==1536 and all(n==k[3]for k,n in workergroups.items())
   for r in csvs(guest/(prefix+'checks.csv.gz')):assert r['result']==r['expected'];oracle+=1
   for arm in ['native','compiled-a','compiled-b','compiled-c']:
    for population in [8,16]:
     for count in [0,1,1024,16384]:
      elapsed=[indexed[arm,b,count,population]for b in range(48)];native=[indexed['native',b,count,population]for b in range(48)];ratios=[F(v,n)for v,n in zip(elapsed,native)]
      expected=dict(batch_median_ns=median(elapsed),batch_p95_ns=stat(elapsed,'p95'))
      expected.update({'native_ratio_'+s:stat(ratios,s)for s in ['median','p05','p95']})
      if count>1:
       delta=[indexed[arm,b,count,population]-indexed[arm,b,0,population]for b in range(48)];ndelta=[indexed['native',b,count,population]-indexed['native',b,0,population]for b in range(48)]
       expected.update({'zero_control_fraction_'+s:stat([F(indexed[arm,b,0,population],indexed[arm,b,count,population])for b in range(48)],s)for s in ['median','p95']})
       expected.update({'signed_extra_call_'+s+'_ns':stat([F(d,population*16*count)for d in delta],s)for s in ['median','p05','p95']});expected.update(positive_blocks=sum(v>0 for v in delta),native_positive_blocks=sum(v>0 for v in ndelta))
       if all(v>0 for v in ndelta):expected.update({'extra_call_native_ratio_'+s:stat([F(d,n)for d,n in zip(delta,ndelta)],s)for s in ['median','p05','p95']})
      prices[fixture,copy,arm,population,count]=expected
     values=[F(16*indexed[arm,b,1024,population],indexed[arm,b,16384,population])for b in range(48)]
     gains[fixture,copy,arm,population]={s:stat(values,s)for s in ['median','p05','p95']}
 for r in rows:
  if r['kind']=='batch':
   expected=prices[r['fixture'],int(r['copy']),r['arm'],int(r['workers']),int(r['calls'])]
   for field,value in expected.items():assert float(r[field])==float(value),(r['function'],field,r[field],value);numeric+=1
   if'extra_call_native_ratio_median'not in expected:assert not r.get('extra_call_native_ratio_median')
  elif r['kind']=='batching_gain':
   expected=gains[r['fixture'],int(r['copy']),r['arm'],int(r['workers'])]
   for suffix,value in expected.items():assert float(r['throughput_ratio_'+suffix])==float(value);numeric+=1
  elif r['kind']=='threshold':
   population=int(r['workers']);count=int(r['calls']);metric=r['metric'];limit=F(100+int(r['threshold_percent']),100)
   passed=sum(all(prices[fixture,copy,arm,population,count][metric]<=limit for copy in [1,2]for arm in ['compiled-a','compiled-b','compiled-c'])for fixture in plan['functions'])
   assert int(r['value'])==passed;thresholds+=1
  elif r['kind']=='native_control_share_count':
   population=int(r['workers']);count=int(r['calls']);passed=sum(all(prices[fixture,copy,'native',population,count]['zero_control_fraction_median']>=F(1,2)for copy in [1,2])for fixture in plan['functions'])
   assert int(r['value'])==passed;thresholds+=1
 for fixture,run in plan['sources'].items():
  source=Path(run)/'untimed';assert(raw/'work'/(fixture+'.o')).read_bytes()==gzip.decompress((source/'0.o.gz').read_bytes())
  restored=retained_work_members(source,{'native.o','native-source.o'})
  assert len(restored)==2
  for name,data in restored.items():assert(raw/'work'/fixture/name).read_bytes()==data
  source_inputs+=1
 calls=obj(raw/'calls.json.gz');assert len(calls)==2592 and all(r['copied_bytes_equal']and int(r['source_calls'])==1 for r in calls)
 with tarfile.open(raw/'work.tar.gz','r:gz')as archive:
  for member in archive:
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();archive_files+=1
 counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'}
 assert counts==dict(KVM_boots=2,completed_function_guests=54,admissions=2592,timed_requests=15925248,boundaries=221184,output_checks=16146432,source_call_sites=2592,batch_cells=1728,batching_gain_cells=432,functions=27,new_priced_functions=0,new_agent_credit_ns=0),counts
 storage=obj(raw/'whole-raw-storage.json.gz')if(raw/'whole-raw-storage.json.gz').exists()else None
 if storage:
  assert storage['bytes']==1172409020 and len(storage['closed_compressed_files'])==5 and storage['canonical_IR_BTF_images_copied']==0
  for receipt in storage['closed_compressed_files']:
   path=ROOT/receipt['path'];assert path.is_symlink()and path.resolve()==Path(receipt['backing'])and path.stat().st_size==receipt['bytes']and receipt['byte_equal']
 result=dict(independent_Fraction_fields=numeric,independent_threshold_counts=thresholds,worker_output_placement_checks=placements,boundary_and_worker_oracle_records=oracle,unchanged_source_fixtures=source_inputs,original_body_JIT_calls=len(calls),archive_files_byte_equal=archive_files,completed_KVM_guests=2)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));(raw/'independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);a=p.parse_args();audit(a.raw.absolute())
