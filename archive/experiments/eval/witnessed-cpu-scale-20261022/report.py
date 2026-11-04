#!/usr/bin/env python3
"""Report summed worker CPU demand separately from concurrent HPET makespan."""
import argparse,collections,csv,gzip,io,itertools,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def q(values,p):return sorted(values)[math.ceil(len(values)*p)-1]
def summary(values):return dict(median=float(statistics.median(values)),p05=float(q(values,.05)),p95=float(q(values,.95)))
def report(raw,destination=None):
 dest=destination or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[];completed=admitted=timed=boundaries=0
 for key in ['counts','workers','max_workers','guest_cpus','clock','copies','blocks','replays','arms','orders','scope','cpu_clock','cpu_clock_scope']:
  rows.append(dict(kind='protocol',metric=key,value=plan[key]))
 for entry in record(raw/'input-readback.json.gz')if(raw/'input-readback.json.gz').exists()else[]:
  if not entry['compiled_bytes_equal']or not entry['native_bytes_equal']:raise ValueError('fixture object changed')
  rows.append(dict(kind='inputs',fixture=entry['fixture'],function=entry['function'],metric='compiled_native_bytes_equal',value=True))
 ncases=plan['blocks']*len(plan['counts'])*len(plan['workers'])*len(plan['arms']);nworkers=plan['blocks']*len(plan['counts'])*sum(plan['workers'])*len(plan['arms']);nchecks=len(plan['counts'])*16*plan['max_workers']*len(plan['arms']);nrequests=nworkers*plan['replays']
 for copy in [1,2]:
  guest=raw/f'copy-{copy}'
  for fixture,function in plan['functions'].items():
   rc=guest/(fixture+'-control.rc.gz')
   if not rc.exists():continue
   exitcode=int(gzip.decompress(rc.read_bytes()));rows.append(dict(kind='guest',fixture=fixture,function=function,copy=copy,value=exitcode))
   loaded=table(guest/(fixture+'-admission.csv.gz'))if(guest/(fixture+'-admission.csv.gz')).exists()else[];admitted+=sum(r['status']=='admitted'for r in loaded)
   if exitcode:continue
   if len(loaded)!=48 or any(r['status']!='admitted'for r in loaded):raise ValueError('admission population')
   if table(guest/(fixture+'-clock.csv.gz'))!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
   cpu_clock=table(guest/(fixture+'-cpu-clock.csv.gz'))
   if len(cpu_clock)!=1 or cpu_clock[0]['counter']!='PERF_COUNT_SW_TASK_CLOCK' or cpu_clock[0]['unit']!='ns' or cpu_clock[0]['sampling']!='0':raise ValueError('CPU clock metadata')
   rows.append(dict(kind='cpu_clock',fixture=fixture,function=function,copy=copy,metric='counter_unit',value=cpu_clock[0]['unit']))
   cases=table(guest/(fixture+'-cases.csv.gz'));workers=table(guest/(fixture+'-workers.csv.gz'));checks=table(guest/(fixture+'-checks.csv.gz'));totals=table(guest/(fixture+'-results.csv.gz'))
   if(len(cases),len(workers),len(checks))!=(ncases,nworkers,nchecks):raise ValueError('incomplete observations')
   if totals!=[{k:str(v)for k,v in dict(requests=nrequests,blocks=plan['blocks'],replays=plan['replays'],checked_boundaries=nchecks,output_checks=nrequests).items()}]:raise ValueError('request/output accounting')
   if any(r['result']!=r['expected']for r in workers+checks):raise ValueError('oracle mismatch')
   indexed={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
   if len(indexed)!=ncases:raise ValueError('duplicate observations')
   permutations=list(itertools.permutations(range(4)));expected_orders=[];worker_groups=collections.defaultdict(list)
   for r in workers:worker_groups[r['arm'],int(r['block']),int(r['count']),int(r['workers'])].append(r)
   for block in range(plan['blocks']):
    populations=plan['workers'][:];counts=plan['counts'][:]
    if(block+copy)&1:populations.reverse();counts.reverse()
    for population in populations:
     start=(block if copy==1 else 47-block)%16;mask=sum(1<<((start+offset)%16)for offset in range(population))
     for count in counts:
      for ordinal,variant in enumerate(permutations[block%24 if copy==1 else 23-block%24]):expected_orders.append(dict(block=str(block),count=str(count),workers=str(population),mask=str(mask),ordinal=str(ordinal),arm=plan['arms'][variant]))
   if table(guest/(fixture+'-orders.csv.gz'))!=expected_orders:raise ValueError('arm/population/count orders differ')
   for key,r in indexed.items():
    group=worker_groups[key];population=key[3];mask=int(r['mask'])
    if len(group)!=population or {int(x['worker'])for x in group}!={i for i in range(16)if mask&(1<<i)}:raise ValueError('worker subset')
    if int(r['requests'])!=population*plan['replays']or int(r['replays'])!=plan['replays']or any(int(r[k])for k in ['worker_sum_ns','worker_max_ns']):raise ValueError('batch accounting/worker clocks')
    if sum(int(x['cpu_ns'])for x in group)!=int(r['cpu_total_ns'])or max(int(x['cpu_ns'])for x in group)!=int(r['cpu_max_ns']):raise ValueError('worker CPU sum/max accounting')
    for x in group:
     worker=int(x['worker']);seed=((key[1]+1)*2654435761+worker*7919)&0xffffffff
     if int(x['cpu'])!=worker%8 or int(x['elapsed_ns'])or int(x['requests'])!=plan['replays']or int(x['seed'])!=seed:raise ValueError('worker placement/recipe')
   for arm in plan['arms']:
    for population in plan['workers']:
     for count in plan['counts']:
      elapsed=[int(indexed[arm,b,count,population]['batch_ns'])for b in range(48)];native=[int(indexed['native',b,count,population]['batch_ns'])for b in range(48)];requests=population*plan['replays']
      values=summary([F(v,n)for v,n in zip(elapsed,native)])
      row=dict(kind='batch',fixture=fixture,function=function,copy=copy,arm=arm,workers=population,calls=count,blocks=48,requests_per_batch=requests,batch_median_ns=float(statistics.median(elapsed)),batch_p95_ns=q(elapsed,.95),native_ratio_median=values['median'],native_ratio_p05=values['p05'],native_ratio_p95=values['p95']);rows.append(row)
      cpu=[int(indexed[arm,b,count,population]['cpu_total_ns'])for b in range(48)];native_cpu=[int(indexed['native',b,count,population]['cpu_total_ns'])for b in range(48)];cpu_ratio=summary([F(v,n)for v,n in zip(cpu,native_cpu)])
      row.update(cpu_zero_workers=sum(int(x['cpu_ns'])==0 for b in range(48)for x in worker_groups[arm,b,count,population]),cpu_total_median_ns=float(statistics.median(cpu)),cpu_native_ratio_median=cpu_ratio['median'],cpu_native_ratio_p05=cpu_ratio['p05'],cpu_native_ratio_p95=cpu_ratio['p95'],cpu_per_wall_median=float(statistics.median(F(v,n)for v,n in zip(cpu,elapsed))))
      if count in [1024,16384]:
       cpu_zero=[int(indexed[arm,b,0,population]['cpu_total_ns'])for b in range(48)];cpu_one=[int(indexed[arm,b,1,population]['cpu_total_ns'])for b in range(48)];native_cpu_one=[int(indexed['native',b,1,population]['cpu_total_ns'])for b in range(48)]
       extra=[v-z for v,z in zip(cpu,cpu_one)];native_extra=[v-z for v,z in zip(native_cpu,native_cpu_one)];cpu_extra=summary([F(v,requests*(count-1))for v in extra])
       row.update(cpu_ns_per_call_median=float(statistics.median(F(v,requests*count)for v in cpu)),cpu_zero_fraction_median=float(statistics.median(F(z,v)for z,v in zip(cpu_zero,cpu))),cpu_extra_call_median_ns=cpu_extra['median'],cpu_extra_call_p05_ns=cpu_extra['p05'],cpu_extra_call_p95_ns=cpu_extra['p95'],cpu_positive_blocks=sum(v>0 for v in extra),cpu_native_positive_blocks=sum(v>0 for v in native_extra))
       if all(v>0 for v in native_extra):row['cpu_extra_native_ratio_median']=float(statistics.median(F(v,n)for v,n in zip(extra,native_extra)))
      if count in [1024,16384]:
       zero=[int(indexed[arm,b,0,population]['batch_ns'])for b in range(48)];native_zero=[int(indexed['native',b,0,population]['batch_ns'])for b in range(48)]
       delta=[v-z for v,z in zip(elapsed,zero)];native_delta=[v-z for v,z in zip(native,native_zero)]
       zero_share=summary([F(z,v)for z,v in zip(zero,elapsed)]);row.update(zero_control_fraction_median=zero_share['median'],zero_control_fraction_p95=zero_share['p95'])
       signed=summary([F(v,requests*count)for v in delta]);row.update(signed_extra_call_median_ns=signed['median'],signed_extra_call_p05_ns=signed['p05'],signed_extra_call_p95_ns=signed['p95'],positive_blocks=sum(v>0 for v in delta),native_positive_blocks=sum(v>0 for v in native_delta))
       if all(v>0 for v in native_delta):
        contrast=summary([F(v,n)for v,n in zip(delta,native_delta)]);row.update(extra_call_native_ratio_median=contrast['median'],extra_call_native_ratio_p05=contrast['p05'],extra_call_native_ratio_p95=contrast['p95'])
       else:row['contrast_note']='native zero contrast nonpositive; ratio unavailable'
       if count==16384:
        small=[int(indexed[arm,b,1024,population]['batch_ns'])for b in range(48)];gain=summary([F(16*s,v)for s,v in zip(small,elapsed)])
        rows.append(dict(kind='batching_gain',fixture=fixture,function=function,copy=copy,arm=arm,workers=population,calls=16384,blocks=48,throughput_ratio_median=gain['median'],throughput_ratio_p05=gain['p05'],throughput_ratio_p95=gain['p95']))
   completed+=1;timed+=nrequests;boundaries+=nchecks
 calls=record(raw/'calls.json.gz')if(raw/'calls.json.gz').exists()else[];source_calls=sum(int(r['source_calls'])for r in calls)
 for fixture,function in plan['functions'].items():
  group=[r for r in calls if r['fixture']==fixture];rows.append(dict(kind='function_evidence',fixture=fixture,function=function,admissions=sum(r['fixture']==fixture for r in calls),source_calls=sum(int(r['source_calls'])for r in group),source_jit_bytes_min=min((int(r['source_jit_bytes'])for r in group),default=0),source_jit_bytes_max=max((int(r['source_jit_bytes'])for r in group),default=0)))
 if state['complete']:
  if completed!=54 or admitted!=2592 or source_calls!=2592:raise ValueError('incomplete admission/call population')
  for population in plan['workers']:
   for count in [1024,16384]:
    for metric in ['native_ratio_median','native_ratio_p95']:
     for percent in [10,25,50]:
      passed=0
      for function in plan['functions'].values():
       group=[r for r in rows if r['kind']=='batch'and r['function']==function and r['workers']==population and r['calls']==count and r['arm']!='native']
       if len(group)!=6:raise ValueError('missing loaded instance')
       passed+=all(r[metric]<=1+percent/100 for r in group)
      rows.append(dict(kind='threshold',workers=population,calls=count,metric=metric,threshold_percent=percent,value=passed))
 if state['complete']:
  for population in plan['workers']:
   for count in [1024,16384]:
    passed=0
    for function in plan['functions'].values():
     group=[r for r in rows if r['kind']=='batch'and r['function']==function and r['workers']==population and r['calls']==count and r['arm']=='native']
     if len(group)!=2:raise ValueError('missing native control')
     passed+=all(r['zero_control_fraction_median']>=.5 for r in group)
    rows.append(dict(kind='native_control_share_count',workers=population,calls=count,metric='median_zero_control_fraction_at_least_half',value=passed))
 if state['complete']:
  for population in plan['workers']:
   for count in [1024,16384]:
    for metric in ['cpu_native_ratio_median','cpu_native_ratio_p95']:
     for percent in [10,25,50]:
      passed=sum(all(r[metric]<=1+percent/100 for r in rows if r['kind']=='batch'and r['function']==function and r['workers']==population and r['calls']==count and r['arm']!='native')for function in plan['functions'].values())
      rows.append(dict(kind='cpu_threshold',workers=population,calls=count,metric=metric,threshold_percent=percent,value=passed))
 if(raw/'whole-raw-storage.json.gz').exists():
  storage=record(raw/'whole-raw-storage.json.gz')
  for key,value in dict(closed_raw_files=len(storage['closed_compressed_files']),closed_raw_bytes=storage['bytes'],canonical_IR_BTF_images_copied=storage['canonical_IR_BTF_images_copied'],backing=str(Path(storage['closed_compressed_files'][0]['backing']).parent)).items():rows.append(dict(kind='storage',metric=key,value=value))
 counts=dict(KVM_boots=state['KVM_boots'],completed_function_guests=completed,admissions=admitted,timed_requests=timed,boundaries=boundaries,output_checks=timed+boundaries,source_call_sites=source_calls,batch_cells=sum(r['kind']=='batch'for r in rows),batching_gain_cells=sum(r['kind']=='batching_gain'for r in rows),functions=27,new_priced_functions=0,new_agent_credit_ns=0)
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 def thresholds(population,count):return '/'.join(str(next(r['value']for r in rows if r['kind']=='threshold'and r['workers']==population and r['calls']==count and r['metric']=='native_ratio_median'and r['threshold_percent']==p))for p in [10,25,50])
 def cpu_thresholds(population):
  return '/'.join(str(next(r['value']for r in rows if r['kind']=='cpu_threshold'and r['workers']==population and r['calls']==16384 and r['metric']=='cpu_native_ratio_median'and r['threshold_percent']==p))for p in [10,25,50])
 if state['complete']:
  text=f'Across all six guest/compiled-arm groups, summed guest task-clock cost at 16,384 calls/request is within 10%/25%/50% native for {cpu_thresholds(8)} of 27 functions at eight callers and {cpu_thresholds(16)} at sixteen. Corresponding full-batch wall counts are {thresholds(8,16384)} and {thresholds(16,16384)}. Two KVM guests on eight CPUs retain {admitted:,} admissions, {timed:,} timed requests, {boundaries:,} boundaries and {source_calls:,} original-body JIT call sites. Passive PERF_COUNT_SW_TASK_CLOCK reads bracket each worker invoke loop; Guest task-clock time includes recipe/loop/test API and counter-read overhead, excludes guest sleeping, and can include host descheduling; it is not host CPU service time. Parent HPET wall includes coordination and accounting reads. CSV retains zero worker readings, full CPU/native ratios, CPU per aggregate call, signed one-call control differences and zero controls; none isolates function-body cost or individual-call latency. Same compiled/native objects and input recipes; sixteen callers oversubscribe eight CPUs. Coverage stays 27/279, no agent credit. Shared host, generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured.'
 else:text=f'Worker CPU accounting is incomplete: {completed}/54 function/guest sessions, {admitted} admissions and {state["KVM_boots"]} KVM attempts; {state.get("error",state["phase"])}. Partial results are diagnostic; coverage remains 27/279 and no agent credit.'
 try:raw_name=str(raw.relative_to(ROOT))
 except ValueError:raw_name=str(raw)
 text+=' [CSV](results.csv); raw `'+raw_name+'/` (compressed large outputs use the recorded external backing).\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text,flush=True);return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
