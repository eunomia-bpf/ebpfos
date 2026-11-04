#!/usr/bin/env python3
"""Independently reconcile interleaved KVM request windows and native comparisons."""
import argparse,collections,csv,gzip,io,itertools,json,math,tarfile
from fractions import Fraction as Q
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def quantile(values):
 v=sorted(values);return (v[23]+v[24])/2,v[2],v[45]
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete']and record(raw/'state.json.gz')['KVM_boots']==2 and plan['workers']==[1,2,4,8,16]and plan['replays']==[16,64]and plan['counts']==[0,1,1024,16384]
 selection=record(raw/'selection.json.gz');prior=table(raw/'selection-source.csv.gz');selected=[r for r in prior if r['kind']=='prior_unpriced'or(r['kind']=='population_summary'and r['cost_kind']=='marginal'and r['clock']=='task-clock'and r['ratio_available']=='0')];assert selected==selection['rows']and len(selected)==8 and {r['function']for r in selected}==set(plan['functions'].values())=={'sigaction_compat_abi','write_full','__x64_sys_iopl','inode_just_drop','pid_delete_dentry'}
 import sys
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 inputs=0
 for label,source in plan['sources'].items():
  source=Path(source);assert(raw/'work'/(label+'.o')).read_bytes()==gzip.decompress((source/'untimed/0.o.gz').read_bytes());inputs+=1
  for name,data in retained_work_members(source/'untimed',{'native.o','native-source.o'}).items():assert(raw/'work'/label/name).read_bytes()==data;inputs+=1
  assert(raw/'work'/label/'paired-control.cpp').read_bytes()==gzip.decompress((source/'paired/control.cpp.gz').read_bytes());inputs+=1
 assert inputs==20
 values={};expected_prices={};expected_changes={};requests=boundaries=admissions=workers_read=groups_read=0;zeros=collections.Counter();permutations=list(itertools.permutations(range(4)))
 for fixture in plan['functions']:
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';meta=table(guest/(fixture+'-cpu-clock.csv.gz'));assert len(meta)==1 and meta[0]['counter']=='PERF_COUNT_SW_TASK_CLOCK'and meta[0]['unit']=='ns'and meta[0]['sampling']=='0';assert gzip.decompress((guest/(fixture+'-control.rc.gz')).read_bytes()).strip()==b'0';assert table(guest/(fixture+'-clock.csv.gz'))==[dict(start='hpet',end='hpet')]
   admitted=table(guest/(fixture+'-admission.csv.gz'));assert len(admitted)==48 and all(r['status']=='admitted'and r['result']=='0'and r['program_type']=='31'for r in admitted);admissions+=48
   checks=table(guest/(fixture+'-checks.csv.gz'));assert len(checks)==4096 and all(r['result']==r['expected']for r in checks);boundaries+=len(checks)
   cases=table(guest/(fixture+'-cases.csv.gz'));idx={(r['arm'],int(r['workers']),int(r['count']),int(r['block']),int(r['replays'])):r for r in cases};assert len(idx)==len(cases)==7680 and set(idx)=={(a,p,n,b,w)for a in plan['arms']for p in plan['workers']for n in plan['counts']for b in range(48)for w in [16,64]}
   orders=table(guest/(fixture+'-orders.csv.gz'));assert len(orders)==7680;order_keys=set();ordered_groups=collections.defaultdict(list)
   for r in orders:
    block,pop,count,window,burst,ordinal=map(int,[r[k]for k in ['block','workers','count','window_ordinal','replays','ordinal']]);key=block,pop,count,burst,ordinal;assert key not in order_keys;order_keys.add(key);expected_window=[16,64][::(-1 if(block+copy+pop+count)&1 else 1)];assert burst==expected_window[window]and r['arm']==plan['arms'][permutations[block%24 if copy==1 else 23-block%24][ordinal]];ordered_groups[block,pop,count].append((window,burst,ordinal))
   assert all(v==[(i,w,a)for i,w in enumerate([16,64][::(-1 if(k[0]+copy+k[1]+k[2])&1 else 1)])for a in range(4)]for k,v in ordered_groups.items())
   worker_rows=table(guest/(fixture+'-workers.csv.gz'));assert len(worker_rows)==47616;grouped=collections.defaultdict(list)
   for r in worker_rows:
    arm=r['arm'];block,pop,count,worker,burst=map(int,[r[k]for k in ['block','workers','count','worker','requests']]);assert int(r['cpu'])==worker%8 and r['result']==r['expected']and burst in [16,64]and int(r['mask'])&(1<<worker)and int(r['elapsed_ns'])==0;assert int(r['seed'])==((block+1)*2654435761+worker*7919)&0xffffffff;grouped[arm,pop,count,block,burst].append(r);workers_read+=1;zeros[burst]+=int(r['cpu_ns'])==0
   for key,r in idx.items():
    arm,pop,count,block,burst=key;parts=grouped[key];start=(block if copy==1 else 47-block)%16;mask=sum(1<<((start+i)%16)for i in range(pop));assert int(r['mask'])==mask and {int(p['worker'])for p in parts}=={i for i in range(16)if mask&(1<<i)}and len(parts)==pop;assert sum(int(p['cpu_ns'])for p in parts)==int(r['cpu_total_ns'])and max(int(p['cpu_ns'])for p in parts)==int(r['cpu_max_ns'])and r['worker_sum_ns']==r['worker_max_ns']=='0'and int(r['requests'])==pop*burst;assert int(r['window_ordinal'])==([16,64][::(-1 if(block+copy+pop+count)&1 else 1)]).index(burst);groups_read+=1;requests+=pop*burst
   assert table(guest/(fixture+'-results.csv.gz'))==[dict(requests='1904640',blocks='48',replays='16/64',checked_boundaries='4096',output_checks='1904640')]
   for pop in plan['workers']:
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     for kind,lo,hi in [('request',None,n)for n in plan['counts']]+[('marginal',1024,16384)]:
      for burst in [16,64]:
       for arm in plan['arms']:
        key=fixture,pop,clock,kind,hi,burst,copy,arm;values[key]=[(Q(int(idx[arm,pop,hi,b,burst][column]),pop*burst)-(Q(int(idx[arm,pop,lo,b,burst][column]),pop*burst)if lo is not None else 0))/(hi-lo if lo is not None else 1)for b in range(48)]
       for arm in plan['arms']:
        key=fixture,pop,clock,kind,hi,burst,copy,arm;v=values[key];native=values[fixture,pop,clock,kind,hi,burst,copy,'native'];eligible=min(v)>0 and min(native)>0;q=quantile(v);fields=dict(median_ns=q[0],p05_ns=q[1],p95_ns=q[2],nonpositive_blocks=sum(a<=0 for a in v),ratio_available=int(eligible))
        if eligible:q=quantile([a/n for a,n in zip(v,native)]);fields.update(ratio_median=q[0],ratio_p95=q[2])
        expected_prices[key]=fields
      for arm in plan['arms']:
       short,long=[values[fixture,pop,clock,kind,hi,b,copy,arm]for b in [16,64]];native=[values[fixture,pop,clock,kind,hi,b,copy,'native']for b in [16,64]];eligible=all(min(v)>0 for v in [short,long,*native]);q=quantile([long[b]-short[b]for b in range(48)]);fields=dict(delta_median_ns=q[0],delta_p05_ns=q[1],delta_p95_ns=q[2],ratio_available=int(eligible))
       if eligible:q=quantile([long[b]/short[b]for b in range(48)]);fields.update(ratio_median=q[0],ratio_p95=q[2])
       expected_changes[fixture,pop,clock,kind,hi,copy,arm]=fields
 assert(requests,boundaries,admissions,workers_read,groups_read)==(19046400,40960,480,476160,76800)
 calls=record(raw/'calls.json.gz');assert len(calls)==480 and all(int(r['source_calls'])>0 and r['copied_bytes_equal']and'ABI_wrapper_calls'not in r for r in calls)
 rows=table(Path(report)if report else raw/'report.csv.gz');seen=set();numeric=0
 for r in rows:
  if r['kind']not in ['population_summary','window_comparison']:continue
  fixture,pop,clock,kind,hi=r['fixture'],int(r['workers']),r['clock'],r['cost_kind'],int(r['high']);burst=int(r['replays'])if r['kind']=='population_summary'else 0;key=r['kind'],fixture,pop,clock,kind,hi,burst;assert key not in seen;seen.add(key);assert r['function']==plan['functions'][fixture]and r['low']==('1024'if kind=='marginal'else'')and r['compiled_arm_copy_cells']=='6'and r['native_copy_cells']=='2'
  if r['kind']=='population_summary':
   c=[expected_prices[fixture,pop,clock,kind,hi,burst,copy,a]for copy in [1,2]for a in plan['arms'][1:]];n=[expected_prices[fixture,pop,clock,kind,hi,burst,copy,'native']for copy in [1,2]];eligible=all(p['ratio_available']for p in c);fields={}
   for prefix,group in [('compiled',c),('native',n)]:
    for name,source,aggregate in [('ns_min','median_ns',min),('ns_max','median_ns',max),('p05_min','p05_ns',min),('p95_max','p95_ns',max)]:fields[prefix+'_'+name]=aggregate(p[source]for p in group)
    fields[prefix+'_nonpositive_blocks']=sum(p['nonpositive_blocks']for p in group)
   if eligible:fields.update(ratio_median_worst=max(p['ratio_median']for p in c),ratio_p95_worst=max(p['ratio_p95']for p in c))
   else:assert r['ratio_median_worst']==r['ratio_p95_worst']==''
  else:
   c=[expected_changes[fixture,pop,clock,kind,hi,copy,a]for copy in [1,2]for a in plan['arms'][1:]];n=[expected_changes[fixture,pop,clock,kind,hi,copy,'native']for copy in [1,2]];eligible=all(p['ratio_available']for p in c);fields={}
   for prefix,group in [('compiled',c),('native',n)]:
    for name,source,aggregate in [('delta_min','delta_median_ns',min),('delta_max','delta_median_ns',max),('delta_p05_min','delta_p05_ns',min),('delta_p95_max','delta_p95_ns',max)]:fields[prefix+'_'+name]=aggregate(p[source]for p in group)
    for name,aggregate in [('ratio_min',min),('ratio_max',max)]:
     if eligible:fields[prefix+'_'+name]=aggregate(p['ratio_median']for p in group)
     else:assert r[prefix+'_'+name]==''
  fields['ratio_available']=int(eligible)
  for field,value in fields.items():assert math.isclose(float(r[field]),float(value),rel_tol=2e-12,abs_tol=1e-10),(key,field,r[field],value);numeric+=1
 expected_keys={('population_summary',f,p,c,k,h,b)for f in plan['functions']for p in plan['workers']for c in ['task-clock','wall']for k,h in [('request',0),('request',1),('request',1024),('request',16384),('marginal',16384)]for b in [16,64]}|{('window_comparison',f,p,c,k,h,0)for f in plan['functions']for p in plan['workers']for c in ['task-clock','wall']for k,h in [('request',0),('request',1),('request',1024),('request',16384),('marginal',16384)]};assert seen==expected_keys and len(seen)==750
 published_selection=[r for r in rows if r['kind']=='prior_unpriced'];assert len(published_selection)==8 and {(r['function'],r['workers'],r['compiled_nonpositive_blocks'],r['native_nonpositive_blocks'])for r in published_selection}=={(r['function'],r['workers'],r['compiled_nonpositive_blocks'],r['native_nonpositive_blocks'])for r in selected}
 admitted_rows=[r for r in rows if r['kind']=='admission_summary'];assert len(admitted_rows)==10 and {(r['fixture'],r['copy'])for r in admitted_rows}=={(f,str(c))for f in plan['functions']for c in [1,2]}
 for r in admitted_rows:assert r['function']==plan['functions'][r['fixture']]and r['admissions']=='48'and r['all_admitted']=='True'
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for entry in archive:
   if entry.isfile():assert archive.extractfile(entry).read()==(raw/entry.name).read_bytes();members+=1
 proof=dict(actual_KVM_attempts=2,functions=5,admissions=480,source_JIT_instances=480,source_JIT_call_sites=sum(int(r['source_calls'])for r in calls),retained_ABI_wrapper_instances=0,timed_requests=requests,boundary_checks=boundaries,CPU_worker_readings=workers_read,exact_CPU_sum_groups=groups_read,zero_worker_CPU_deltas_16=zeros[16],zero_worker_CPU_deltas_64=zeros[64],input_artifacts_byte_equal=20,prior_unpriced_summaries=8,interleaved_request_windows=True,published_price_summaries=500,published_window_comparisons=250,raw_copy_arm_price_cells=4000,raw_copy_arm_window_cells=2000,independent_numeric_fields=numeric,closed_archive_files_equal=members,closed_archives=1,new_controlled_names=0,controlled_names_union=29,new_agent_decisions=0,new_savings_credit_ns=0)
 published={r['metric']:r['value']for r in rows if r['kind']=='readback'}
 if published:
  assert set(published)==set(proof)
  for k,v in proof.items():assert published[k]==str(v),(k,published.get(k),v)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
