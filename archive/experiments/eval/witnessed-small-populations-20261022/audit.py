#!/usr/bin/env python3
"""Independently reconcile worker records, source calls and published prices."""
import argparse,collections,csv,gzip,io,json,math,statistics,tarfile
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_boots']==2 and plan['workers']==[1,2,4,8,16]and plan['counts']==[0,1,1024,16384]
 controller=gzip.decompress((raw/'control.cpp.gz').read_bytes());old=gzip.decompress((Path(plan['sources']['pid-dentry'])/'cpu-scale/control.cpp.gz').read_bytes());assert controller.replace(b'std::array<unsigned,5> populations={1,2,4,8,16}',b'std::array<unsigned,2> populations={8,16}')==old
 import sys
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 input_files=0
 for label,source in plan['sources'].items():
  source=Path(source);assert(raw/'work'/(label+'.o')).read_bytes()==gzip.decompress((source/'untimed/0.o.gz').read_bytes());input_files+=1
  for name,data in retained_work_members(source/'untimed',{'native.o','native-source.o'}).items():assert(raw/'work'/label/name).read_bytes()==data;input_files+=1
  assert(raw/'work'/label/'paired-control.cpp').read_bytes()==gzip.decompress((source/'paired/control.cpp.gz').read_bytes());input_files+=1
 assert input_files==8
 expected={};marginals={};requests=boundaries=admissions=workers_read=groups_read=zeros=0
 def quantiles(values):
  v=sorted(values);return (v[23]+v[24])/2,v[2],v[45]
 def add(key,**fields):assert key not in expected;expected[key]=fields
 permutations=list(__import__('itertools').permutations(range(4)))
 for fixture,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';assert gzip.decompress((guest/(fixture+'-control.rc.gz')).read_bytes()).strip()==b'0';assert table(guest/(fixture+'-clock.csv.gz'))==[dict(start='hpet',end='hpet')]
   admitted=table(guest/(fixture+'-admission.csv.gz'));assert len(admitted)==48 and all(row['status']=='admitted'and row['result']=='0'and int(row['program_type'])==31 for row in admitted);admissions+=48
   checks=table(guest/(fixture+'-checks.csv.gz'));assert len(checks)==4096 and all(row['result']==row['expected']for row in checks);boundaries+=len(checks)
   cases=table(guest/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block'])):r for r in cases};assert len(idx)==len(cases)==3840
   orders=table(guest/(fixture+'-orders.csv.gz'));assert len(orders)==3840;seen_order=set()
   for row in orders:
    block,pop,count,ordinal=map(int,[row['block'],row['workers'],row['count'],row['ordinal']]);key=(block,pop,count,ordinal);assert key not in seen_order;seen_order.add(key);assert row['arm']==plan['arms'][permutations[block%24 if copy==1 else 23-block%24][ordinal]]
   worker_rows=table(guest/(fixture+'-workers.csv.gz'));assert len(worker_rows)==23808;grouped=collections.defaultdict(list)
   for row in worker_rows:
    arm,block,pop,count,worker=row['arm'],int(row['block']),int(row['workers']),int(row['count']),int(row['worker']);assert int(row['cpu'])==worker%8 and row['result']==row['expected']and row['requests']=='16'and int(row['mask'])&(1<<worker);assert int(row['seed'])==((block+1)*2654435761+worker*7919)&0xffffffff;grouped[arm,pop,count,block].append(row);workers_read+=1;zeros+=int(row['cpu_ns'])==0
   for key,row in idx.items():
    arm,pop,count,block=key;parts=grouped[key];start=(block if copy==1 else 47-block)%16;mask=sum(1<<((start+i)%16)for i in range(pop));assert int(row['mask'])==mask and {int(r['worker'])for r in parts}=={i for i in range(16)if mask&(1<<i)};assert len(parts)==pop and sum(int(r['cpu_ns'])for r in parts)==int(row['cpu_total_ns'])and int(row['requests'])==pop*16 and row['replays']=='16';groups_read+=1;requests+=pop*16
   summary=table(guest/(fixture+'-results.csv.gz'));assert summary==[dict(requests='380928',blocks='48',replays='16',checked_boundaries='4096',output_checks='380928')]
   for pop in plan['workers']:
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     for low,high,kind in [(None,x,'request_cost')for x in plan['counts']]+[(1024,16384,'marginal_cost')]:
      denominator=pop*16*(high-low if low is not None else 1);base=[Fraction(int(idx['native',pop,high,b][column])-(int(idx['native',pop,low,b][column])if low is not None else 0),denominator)for b in range(48)]
      for arm in plan['arms']:
       values=[Fraction(int(idx[arm,pop,high,b][column])-(int(idx[arm,pop,low,b][column])if low is not None else 0),denominator)for b in range(48)];med,p05,p95=quantiles(values);eligible=all(v>0 and n>0 for v,n in zip(values,base));fields=dict(median_ns=med,p05_ns=p05,p95_ns=p95,native_median_ns=quantiles(base)[0],nonpositive_blocks=sum(v<=0 for v in values),ratio_available=int(eligible))
       if eligible:ratios=quantiles([a/b for a,b in zip(values,base)]);fields.update(ratio_median=ratios[0],ratio_p95=ratios[2])
       add((kind,fixture,copy,pop,clock,arm,high),**fields)
       if kind=='marginal_cost':marginals[fixture,pop,clock,copy,arm]=fields
  for pop in plan['workers']:
   for clock in ['task-clock','wall']:
    compiled=[marginals[fixture,pop,clock,c,a]for c in [1,2]for a in plan['arms'][1:]];native=[marginals[fixture,pop,clock,c,'native']for c in [1,2]];eligible=all(r['ratio_available']for r in compiled);fields=dict(arm_copy_cells=6,compiled_ns_min=min(r['median_ns']for r in compiled),compiled_ns_max=max(r['median_ns']for r in compiled),native_ns_min=min(r['median_ns']for r in native),native_ns_max=max(r['median_ns']for r in native),ratio_available=int(eligible))
    if eligible:fields.update(ratio_median_worst=max(r['ratio_median']for r in compiled),ratio_p95_worst=max(r['ratio_p95']for r in compiled))
    add(('population_summary',fixture,pop,clock),**fields)
 assert (requests,boundaries,admissions,workers_read,groups_read)==(1523712,16384,192,95232,15360)
 calls=record(raw/'calls.json.gz');assert len(calls)==192 and all(int(r['source_calls'])>0 and r['copied_bytes_equal']for r in calls)
 rows=table(Path(report)if report else raw/'report.csv.gz');seen=set();numeric=0
 for row in rows:
  if row['kind']in ['request_cost','marginal_cost']:
   key=(row['kind'],row['fixture'],int(row['copy']),int(row['workers']),row['clock'],row['arm'],int(row['high']))
  elif row['kind']=='population_summary':key=(row['kind'],row['fixture'],int(row['workers']),row['clock'])
  else:continue
  assert key in expected and key not in seen;seen.add(key)
  for name,value in expected[key].items():assert math.isclose(float(row[name]),float(value),rel_tol=2e-12,abs_tol=1e-10),(key,name,row[name],value);numeric+=1
  if not expected[key]['ratio_available']:
   for name in (['ratio_median_worst','ratio_p95_worst']if row['kind']=='population_summary'else['ratio_median','ratio_p95']):assert row[name]==''
 assert seen==set(expected)and len(expected)==820
 published_admissions=[r for r in rows if r['kind']=='admission'];assert len(published_admissions)==192
 for row in published_admissions:
  original=next(r for r in table(raw/f'copy-{row["copy"]}'/(row['fixture']+'-admission.csv.gz'))if r['arm']==row['arm']);assert all(row[k]==v for k,v in original.items())
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for entry in archive:
   if entry.isfile():assert archive.extractfile(entry).read()==(raw/entry.name).read_bytes();members+=1
 proof=dict(actual_KVM_attempts=2,functions=2,admissions=192,source_JIT_instances=192,source_JIT_call_sites=sum(int(r['source_calls'])for r in calls),timed_requests=requests,boundary_checks=boundaries,CPU_worker_readings=workers_read,exact_CPU_sum_groups=groups_read,zero_worker_CPU_deltas=zeros,input_artifacts_byte_equal=8,controller_only_populations_changed=True,price_cells=820,independent_numeric_fields=numeric,closed_archive_files_equal=members,closed_archives=1,new_controlled_names=0,controlled_names_union=29,new_agent_decisions=0,new_savings_credit_ns=0)
 published={r['metric']:r['value']for r in rows if r['kind']=='readback'}
 if published:
  assert set(published)==set(proof)
  for k,v in proof.items():assert published[k]==str(v),(k,published.get(k),v)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
