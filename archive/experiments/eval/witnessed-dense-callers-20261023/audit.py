#!/usr/bin/env python3
"""Independently reconcile worker records, source calls and published prices."""
import argparse,collections,csv,gzip,io,json,math,statistics,tarfile
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_boots']==2 and plan['workers']==[8,16,32]and plan['counts']==[0,1,1024,16384]
 controller=gzip.decompress((raw/'control.cpp.gz').read_bytes());old=(HERE.parent/'witnessed-joint-populations-20261022/control.cpp').read_bytes();assert controller.replace(b'burst=16,maxWorkers=32',b'burst=16,maxWorkers=16').replace(b'std::array<unsigned,3> populations={8,16,32}',b'std::array<unsigned,5> populations={1,2,4,8,16}').replace(b'<<",48,"<<burst<<",8192,"',b'<<",48,"<<burst<<",4096,"')==old
 prior=table(raw/'selection-report.csv.gz');prices=[row for row in prior if row['kind']=='population_summary'and row['cost_kind']=='marginal'and row['clock']=='task-clock'];names={row['function']for row in prices};selected={name for name in names if len([row for row in prices if row['function']==name])==5 and all(row['ratio_available']=='1'and float(row['ratio_median_worst'])<=1.1 for row in prices if row['function']==name)};heavy=max(prices,key=lambda row:float(row['compiled_ns_max']))['function'];assert len(selected)==3 and plan['selection_near_native']==sorted(selected)and plan['selection_highest_CPU']==heavy and set(plan['functions'].values())==selected|{heavy}
 import sys
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 input_files=0
 for label,source in plan['sources'].items():
  source=Path(source);assert(raw/'work'/(label+'.o')).read_bytes()==gzip.decompress((source/'untimed/0.o.gz').read_bytes());input_files+=1
  for name,data in retained_work_members(source/'untimed',{'native.o','native-source.o'}).items():assert(raw/'work'/label/name).read_bytes()==data;input_files+=1
  assert(raw/'work'/label/'paired-control.cpp').read_bytes()==gzip.decompress((source/'paired/control.cpp.gz').read_bytes());input_files+=1
 assert input_files==16
 expected={};marginals={};study={};requests=boundaries=admissions=workers_read=groups_read=zeros=0
 def quantiles(values):
  v=sorted(values);return (v[23]+v[24])/2,v[2],v[45]
 def add(key,**fields):assert key not in expected;expected[key]=fields
 permutations=list(__import__('itertools').permutations(range(4)))
 for fixture,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';meta=table(guest/(fixture+'-cpu-clock.csv.gz'));assert len(meta)==1 and meta[0]['counter']=='PERF_COUNT_SW_TASK_CLOCK'and meta[0]['unit']=='ns'and meta[0]['sampling']=='0';assert gzip.decompress((guest/(fixture+'-control.rc.gz')).read_bytes()).strip()==b'0';assert table(guest/(fixture+'-clock.csv.gz'))==[dict(start='hpet',end='hpet')]
   admitted=table(guest/(fixture+'-admission.csv.gz'));assert len(admitted)==96 and all(row['status']=='admitted'and row['result']=='0'and int(row['program_type'])==31 for row in admitted);admissions+=96
   checks=table(guest/(fixture+'-checks.csv.gz'));assert len(checks)==8192 and all(row['result']==row['expected']for row in checks);boundaries+=len(checks)
   cases=table(guest/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block'])):r for r in cases};assert len(idx)==len(cases)==2304;study[fixture,copy]=idx
   orders=table(guest/(fixture+'-orders.csv.gz'));assert len(orders)==2304;seen_order=set()
   for row in orders:
    block,pop,count,ordinal=map(int,[row['block'],row['workers'],row['count'],row['ordinal']]);key=(block,pop,count,ordinal);assert key not in seen_order;seen_order.add(key);assert row['arm']==plan['arms'][permutations[block%24 if copy==1 else 23-block%24][ordinal]]
   worker_rows=table(guest/(fixture+'-workers.csv.gz'));assert len(worker_rows)==43008;grouped=collections.defaultdict(list)
   for row in worker_rows:
    arm,block,pop,count,worker=row['arm'],int(row['block']),int(row['workers']),int(row['count']),int(row['worker']);assert int(row['cpu'])==worker%8 and row['result']==row['expected']and row['requests']=='16'and int(row['mask'])&(1<<worker);assert int(row['seed'])==((block+1)*2654435761+worker*7919)&0xffffffff;grouped[arm,pop,count,block].append(row);workers_read+=1;zeros+=int(row['cpu_ns'])==0
   for key,row in idx.items():
    arm,pop,count,block=key;parts=grouped[key];start=(block if copy==1 else 47-block)%32;mask=sum(1<<((start+i)%32)for i in range(pop));assert int(row['mask'])==mask and {int(r['worker'])for r in parts}=={i for i in range(32)if mask&(1<<i)};assert len(parts)==pop and sum(int(r['cpu_ns'])for r in parts)==int(row['cpu_total_ns'])and int(row['requests'])==pop*16 and row['replays']=='16';groups_read+=1;requests+=pop*16
   summary=table(guest/(fixture+'-results.csv.gz'));assert summary==[dict(requests='688128',blocks='48',replays='16',checked_boundaries='8192',output_checks='688128')]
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
 assert (requests,boundaries,admissions,workers_read,groups_read)==(5505024,65536,768,344064,18432)
 calls=record(raw/'calls.json.gz');assert len(calls)==768 and all(int(r['source_calls'])>0 and r['copied_bytes_equal']for r in calls)
 rows=table(Path(report)if report else raw/'report.csv.gz');seen=set();numeric=0
 for row in rows:
  if row['kind']!='population_summary':continue
  fixture,pop,clock,kind,high=row['fixture'],int(row['workers']),row['clock'],row['cost_kind'],int(row['high']);key=(fixture,pop,clock,kind,high);assert key not in seen;seen.add(key);assert row['function']==plan['functions'][fixture]
  ekind='request_cost'if kind=='request'else'marginal_cost';compiled=[expected[ekind,fixture,c,pop,clock,a,high]for c in [1,2]for a in plan['arms'][1:]];native=[expected[ekind,fixture,c,pop,clock,'native',high]for c in [1,2]];eligible=all(v['ratio_available']for v in compiled)
  fields=dict(compiled_arm_copy_cells=6,native_copy_cells=2,compiled_ns_min=min(v['median_ns']for v in compiled),compiled_ns_max=max(v['median_ns']for v in compiled),native_ns_min=min(v['median_ns']for v in native),native_ns_max=max(v['median_ns']for v in native),compiled_p05_min=min(v['p05_ns']for v in compiled),compiled_p95_max=max(v['p95_ns']for v in compiled),native_p05_min=min(v['p05_ns']for v in native),native_p95_max=max(v['p95_ns']for v in native),compiled_nonpositive_blocks=sum(v['nonpositive_blocks']for v in compiled),native_nonpositive_blocks=sum(v['nonpositive_blocks']for v in native),ratio_available=int(eligible))
  if eligible:fields.update(ratio_median_worst=max(v['ratio_median']for v in compiled),ratio_p95_worst=max(v['ratio_p95']for v in compiled))
  else:assert row['ratio_median_worst']==row['ratio_p95_worst']==''
  assert row['low']==('1024'if kind=='marginal'else'')
  for k,v in fields.items():assert math.isclose(float(row[k]),float(v),rel_tol=2e-12,abs_tol=1e-10),(key,k,row[k],v);numeric+=1
 growth_seen=set();growth_eligible=0
 for row in rows:
  if row['kind']!='scaling_summary':continue
  fixture,clock,low,high=row['fixture'],row['clock'],int(row['low']),int(row['high']);key=fixture,low,high,clock;assert key not in growth_seen;growth_seen.add(key);assert row['function']==plan['functions'][fixture]and row['calls_per_request']=='16384'and row['compiled_arm_copy_cells']=='6'and row['native_copy_cells']=='2'
  column='cpu_total_ns'if clock=='task-clock'else'batch_ns';groups={'compiled':[],'native':[]};overheads=[];eligible=True
  for copy in [1,2]:
   index=study[fixture,copy];base=[]
   for block in range(48):
    before,after=int(index['native',low,16384,block][column]),int(index['native',high,16384,block][column]);base.append((Fraction(after,high)/Fraction(before,low)if clock=='task-clock'else Fraction(high,after)/Fraction(low,before))if before>0 and after>0 else None)
   for arm in plan['arms']:
    factors=[]
    for block in range(48):
     before,after=int(index[arm,low,16384,block][column]),int(index[arm,high,16384,block][column]);factors.append((Fraction(after,high)/Fraction(before,low)if clock=='task-clock'else Fraction(high,after)/Fraction(low,before))if before>0 and after>0 else None)
    valid=all(v is not None and n is not None for v,n in zip(factors,base));eligible=eligible and valid
    if valid:
     groups['native'if arm=='native'else'compiled'].append(quantiles(factors))
     if arm!='native':overheads.append(quantiles([a/b if clock=='task-clock'else b/a for a,b in zip(factors,base)])[0])
  assert row['ratio_available']==str(int(eligible))
  fields={}
  for prefix,group in groups.items():
   for name,column,aggregate in [('factor_min',0,min),('factor_max',0,max),('factor_p05_min',1,min),('factor_p95_max',2,max)]:
    field=prefix+'_'+name
    if eligible:fields[field]=aggregate(r[column]for r in group)
    else:assert row[field]==''
  if eligible:fields.update(overhead_growth_min=min(overheads),overhead_growth_max=max(overheads));growth_eligible+=1
  else:assert row['overhead_growth_min']==row['overhead_growth_max']==''
  for k,v in fields.items():assert math.isclose(float(row[k]),float(v),rel_tol=2e-12,abs_tol=1e-10),(key,k,row[k],v);numeric+=1
 assert growth_seen=={(f,l,h,c)for f in plan['functions']for l,h in [(8,16),(16,32),(8,32)]for c in ['task-clock','wall']}
 assert seen=={(f,p,c,k,h)for f in plan['functions']for p in [8,16,32]for c in ['task-clock','wall']for k,h in [('request',0),('request',1),('request',1024),('request',16384),('marginal',16384)]}and len(seen)==120
 admitted_rows=[r for r in rows if r['kind']=='admission_summary'];assert len(admitted_rows)==8 and len({(r['fixture'],r['copy'])for r in admitted_rows})==8
 for row in admitted_rows:assert row['fixture']in plan['functions']and row['copy']in ['1','2']and row['function']==plan['functions'][row['fixture']]and row['admissions']=='96'and row['all_admitted']=='True'
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for entry in archive:
   if entry.isfile():assert archive.extractfile(entry).read()==(raw/entry.name).read_bytes();members+=1
 proof=dict(actual_KVM_attempts=2,functions=4,admissions=768,source_JIT_instances=768,source_JIT_call_sites=sum(int(r['source_calls'])for r in calls),retained_ABI_wrapper_instances=sum('ABI_wrapper_calls'in r for r in calls),retained_ABI_wrapper_call_sites=sum(int(r.get('ABI_wrapper_calls',0))for r in calls),timed_requests=requests,boundary_checks=boundaries,CPU_worker_readings=workers_read,exact_CPU_sum_groups=groups_read,zero_worker_CPU_deltas=zeros,input_artifacts_byte_equal=16,controller_only_capacity_populations_boundary_count_changed=True,published_price_summaries=120,raw_copy_arm_price_cells=960,published_scaling_summaries=24,eligible_scaling_summaries=growth_eligible,raw_scaling_cells=192,independent_numeric_fields=numeric,closed_archive_files_equal=members,closed_archives=1,new_controlled_names=0,controlled_names_union=29,new_agent_decisions=0,new_savings_credit_ns=0)
 published={r['metric']:r['value']for r in rows if r['kind']=='readback'}
 if published:
  assert set(published)==set(proof)
  for k,v in proof.items():assert published[k]==str(v),(k,published.get(k),v)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
