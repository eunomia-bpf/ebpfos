#!/usr/bin/env python3
"""Report original scalar function scaling on eight guest CPUs,with16 callers explicitly oversubscribed."""
import argparse,collections,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True)
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');size=len(plan['functions']);coverage=plan.get('controlled_names',22);rows=[];prices=[];admitted=timed=checks=completed=0
 for key,value in plan.items():
  if key not in ['sources','functions']:rows.append(dict(kind='protocol',metric=key,value=value))
 for entry in record(raw/'input-readback.json.gz')if(raw/'input-readback.json.gz').exists()else[]:
  if not entry['compiled_bytes_equal']or not entry['native_bytes_equal']:raise ValueError('changed fixture bytes')
  rows.append(dict(kind='reused_inputs',**entry))
 for previous in plan.get('prior_runs',[]):
  previous=Path(previous);old=record(previous/'state.json.gz');rows.append(dict(kind='prior_failure',source=str(previous.relative_to(ROOT)),KVM_boots=old['KVM_boots'],message=old.get('error',old['phase'])))
 overrides=record(raw/'copy-overrides.json.gz')if(raw/'copy-overrides.json.gz').exists()else{}
 for copy in [1,2]:
  guest=raw/overrides.get(str(copy),f'copy-{copy}')
  for fixture,function in plan['functions'].items():
   context_path=raw/(fixture+'-context.json.gz')
   if context_path.exists():
    context=record(context_path);rows.append(dict(kind='compiler',fixture=fixture,function=function,copy=copy,source_key=context['compiler_identity']['source_key'],image=context['image']))
   prefix=guest/fixture;rc=guest/(fixture+'-control.rc.gz')
   if not rc.exists():continue
   result=int(gzip.decompress(rc.read_bytes()));rows.append(dict(kind='guest',fixture=fixture,function=function,copy=copy,result=result))
   selection=guest/(fixture+'-clock-selection.csv.gz')
   if selection.exists():rows.extend(dict(kind='clock_selection',fixture=fixture,copy=copy,**r)for r in table(selection))
   admission=guest/(fixture+'-admission.csv.gz')
   if admission.exists():
    for row in table(admission):
     admitted+=row['status']=='admitted';rows.append(dict(kind='admission',fixture=fixture,function=function,copy=copy,**row))
   if result:continue
   if table(guest/(fixture+'-clock.csv.gz'))!=[dict(start=plan['clock'],end=plan['clock'])]:raise ValueError('clock changed')
   cases=table(guest/(fixture+'-cases.csv.gz'));workers=table(guest/(fixture+'-workers.csv.gz'));boundaries=table(guest/(fixture+'-checks.csv.gz'));totals=table(guest/(fixture+'-results.csv.gz'))
   if len(cases)!=2880 or len(workers)!=17856 or len(boundaries)!=3072:raise ValueError('incomplete function population')
   if len(totals)!=1 or any(int(totals[0][k])!=v for k,v in dict(requests=2285568,blocks=48,replays=128,checked_boundaries=3072,output_checks=2285568).items()):raise ValueError('request/check totals differ')
   if any(r['result']!=r['expected']for r in boundaries+workers):raise ValueError('differential output mismatch')
   if any(int(r['worker'])%8!=int(r['cpu'])or int(r['requests'])!=128 for r in workers):raise ValueError('worker placement differs')
   indexed={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
   if len(indexed)!=2880:raise ValueError('duplicated timing cell')
   worker_groups=collections.defaultdict(list)
   for r in workers:worker_groups[r['arm'],int(r['block']),int(r['count']),int(r['workers'])].append(r)
   expected_orders=[];permutations=__import__('itertools').permutations(range(4));permutations=list(permutations);variants=plan['arms']
   for block in range(48):
    populations=[1,2,4,8,16];counts=[0,1,1024]
    if(block+copy)&1:populations.reverse();counts.reverse()
    for population in populations:
     start=(block if copy==1 else 47-block)%16;mask=sum(1<<((start+offset)%16)for offset in range(population))
     for count in counts:
      order=permutations[block%24 if copy==1 else 23-block%24]
      for ordinal,variant in enumerate(order):expected_orders.append(dict(block=str(block),count=str(count),workers=str(population),mask=str(mask),ordinal=str(ordinal),arm=variants[variant]))
   if table(guest/(fixture+'-orders.csv.gz'))!=expected_orders:raise ValueError('balanced order changed')
   groups=collections.defaultdict(list)
   for key,row in indexed.items():
    group=worker_groups[key];population=key[3];mask=int(row['mask'])
    if len(group)!=population or {int(r['worker'])for r in group}!={i for i in range(16)if mask&(1<<i)}:raise ValueError('wrong worker subset')
    if int(row['requests'])!=population*128 or int(row['worker_sum_ns'])!=sum(int(r['elapsed_ns'])for r in group)or int(row['worker_max_ns'])!=max(int(r['elapsed_ns'])for r in group):raise ValueError('batch/worker accounting differs')
    groups[row['arm'],int(row['count']),population].append(row)
   for(arm,count,population),group in sorted(groups.items()):
    if len(group)!=48:raise ValueError('incomplete order cohort')
    worker_prices=[int(r['worker_sum_ns'])/int(r['requests'])for r in group];batch_prices=[int(r['batch_ns'])/int(r['requests'])for r in group]
    native=[indexed['native',int(r['block']),count,population]for r in group];single=[indexed[arm,int(r['block']),count,1]for r in group]
    row=dict(kind='price',fixture=fixture,function=function,copy=copy,arm=arm,count=count,workers=population,blocks=48,requests=sum(int(r['requests'])for r in group),batch_ns_per_request=statistics.median(batch_prices),batch_requests_per_second=statistics.median(1e9/x for x in batch_prices),paired_batch_ratio_native=statistics.median(int(r['batch_ns'])/int(n['batch_ns'])for r,n in zip(group,native)),paired_throughput_vs_one=statistics.median(population*int(s['batch_ns'])/int(r['batch_ns'])for r,s in zip(group,single)))
    if plan['clock']=='tsc':row.update(worker_ns_per_request=statistics.median(worker_prices),worker_q25_ns=statistics.quantiles(worker_prices,n=4,method='inclusive')[0],worker_q75_ns=statistics.quantiles(worker_prices,n=4,method='inclusive')[2],paired_worker_ratio_native=statistics.median(int(r['worker_sum_ns'])/int(n['worker_sum_ns'])for r,n in zip(group,native)))
    elif any(int(r['worker_sum_ns'])or int(r['worker_max_ns'])for r in group):raise ValueError('HPET worker clock reads reintroduced')
    prices.append(row);rows.append(row)
   def quantile(values,fraction):return sorted(values)[__import__('math').ceil(fraction*len(values))-1]
   for arm in plan['arms'][1:]:
    for population in plan['workers']:
     elapsed=[int(indexed[arm,b,1024,population]['batch_ns'])for b in range(48)];native=[int(indexed['native',b,1024,population]['batch_ns'])for b in range(48)];one=[int(indexed[arm,b,1024,1]['batch_ns'])for b in range(48)];eight=[int(indexed[arm,b,1024,8]['batch_ns'])for b in range(48)];native_one=[int(indexed['native',b,1024,1]['batch_ns'])for b in range(48)]
     ratios=[v/n for v,n in zip(elapsed,native)];scaling=[population*s/v for s,v in zip(one,elapsed)];versus_eight=[population*s/(8*v)for s,v in zip(eight,elapsed)];native_scaling=[population*s/v for s,v in zip(native_one,native)]
     rows.append(dict(kind='batch_quantile',fixture=fixture,function=function,copy=copy,arm=arm,workers=population,calls_per_request=1024,requests_per_batch=population*128,blocks=48,guest_cpus=8,oversubscribed=population>8,batch_median_ns=statistics.median(elapsed),native_batch_median_ns=statistics.median(native),batch_p95_ns=quantile(elapsed,.95),native_batch_p95_ns=quantile(native,.95),p95_batch_ratio_native=quantile(elapsed,.95)/quantile(native,.95),paired_batch_ratio_native=statistics.median(ratios),paired_batch_ratio_p95_native=quantile(ratios,.95),paired_throughput_vs_one=statistics.median(scaling),paired_throughput_p05_vs_one=quantile(scaling,.05),paired_throughput_vs_eight=statistics.median(versus_eight),paired_throughput_p05_vs_eight=quantile(versus_eight,.05),native_paired_throughput_vs_one=statistics.median(native_scaling),native_paired_throughput_p05_vs_one=quantile(native_scaling,.05)))
   timed+=2285568;checks+=2285568+3072;completed+=1
 for entry in record(raw/'calls.json.gz')if(raw/'calls.json.gz').exists()else[]:rows.append(dict(kind='stock_JIT_call',**entry))
 for entry in record(raw/'clock-refusals.json.gz')if(raw/'clock-refusals.json.gz').exists()else[]:rows.append(dict(kind='clock_refusal',**entry))
 for path in sorted(raw.glob('copy-*-command.json.gz')):
  entry=record(path)
  if'image_sha256'in entry:rows.append(dict(kind='image',metric=path.name,value=entry['image_sha256']))
 source_calls=sum(int(r['source_calls'])for r in rows if r['kind']=='stock_JIT_call')
 if state['complete']and(completed!=2*size or admitted!=96*size or source_calls!=96*size):raise ValueError('incomplete admissions or source-call readback')
 if(raw/'host-controls.json.gz').exists():rows.append(dict(kind='host_controls',**record(raw/'host-controls.json.gz')))
 if(raw/'untimed-native-readback.json.gz').exists():rows.extend(dict(kind='native_clock_readback',**r)for r in record(raw/'untimed-native-readback.json.gz'))
 for metric,value in dict(KVM_boots=state['KVM_boots'],completed_function_guests=completed,admitted_loads=admitted,timed_requests=timed,output_checks=checks,source_call_sites=source_calls,controlled_functions=size,new_priced_functions=0).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(key,population):
  values=[float(r[key])for r in rows if r['kind']=='batch_quantile'and r['workers']==population];return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 outcome=(f'Eight/one-caller throughput is {span("paired_throughput_vs_one",8)}x;at eight callers,paired compiled/native batch-ratio medians are {span("paired_batch_ratio_native",8)}x and paired-ratio p95 is {span("paired_batch_ratio_p95_native",8)}x. Sixteen callers oversubscribe eight CPUs:throughput versus eight is {span("paired_throughput_vs_eight",16)}x,paired native medians {span("paired_batch_ratio_native",16)}x and paired-ratio p95 {span("paired_batch_ratio_p95_native",16)}x. 'if state['complete']else'No complete scale price. ')
 if size>1:
  # Keep every loaded-instance scale statistic; repetitive program receipts stay
  # in their compressed guest tables rather than expanding this CSV beyond1MB.
  evidence=[]
  for fixture,function in plan['functions'].items():
   loaded=[r for r in rows if r['kind']=='admission'and r['fixture']==fixture];calls=[r for r in rows if r['kind']=='stock_JIT_call'and r['fixture']==fixture]
   evidence.append(dict(kind='function_evidence',fixture=fixture,function=function,admitted_loads=sum(r['status']=='admitted'for r in loaded),source_call_sites=sum(int(r['source_calls'])for r in calls),source_jit_bytes_min=min((int(r['source_jit_bytes'])for r in calls),default=0),source_jit_bytes_max=max((int(r['source_jit_bytes'])for r in calls),default=0),entry_slots_min=min((int(r['entry_slots'])for r in loaded),default=0),entry_slots_max=max((int(r['entry_slots'])for r in loaded),default=0)))
   for population in plan['workers']:
    for count in [0,1]:
     group=[r for r in prices if r['fixture']==fixture and r['workers']==population and r['count']==count and r['arm']!='native']
     if group:evidence.append(dict(kind='request_control',fixture=fixture,function=function,workers=population,count=count,loaded_instances=len(group),paired_batch_ratio_native_min=min(r['paired_batch_ratio_native']for r in group),paired_batch_ratio_native_max=max(r['paired_batch_ratio_native']for r in group)))
  rows=[r for r in rows if r['kind']in ['count','protocol','reused_inputs','image','clock_refusal','batch_quantile']]+evidence
  if state['complete']:
   for population in [8,16]:
    for metric in ['paired_batch_ratio_native','paired_batch_ratio_p95_native']:
     for percent in [10,25,50]:
      passed=0
      for function in plan['functions'].values():
       group=[r for r in rows if r['kind']=='batch_quantile'and r['function']==function and r['workers']==population]
       if len(group)!=6:raise ValueError('missing loaded scale instance')
       passed+=all(float(r[metric])<=1+percent/100 for r in group)
      rows.append(dict(kind='threshold_count',workers=population,statistic=metric,threshold_percent=percent,value=passed,complete_functions=size))
  def all_span(key,population):
   values=[float(r[key])for r in rows if r['kind']=='batch_quantile'and r['workers']==population];return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
  threshold_notes='; '.join(str(population)+' callers: '+ '/'.join(str(next(r['value']for r in rows if r['kind']=='threshold_count'and r['workers']==population and r['statistic']=='paired_batch_ratio_native'and r['threshold_percent']==percent))for percent in [10,25,50])+' functions within10%/25%/50% native median batch overhead across all six instances'for population in [8,16])if state['complete']else''
  def threshold_text(population,metric):return '/'.join(str(next(r['value']for r in rows if r['kind']=='threshold_count'and r['workers']==population and r['statistic']==metric and r['threshold_percent']==percent))for percent in [10,25,50])if state['complete']else'unmeasured'
  text=f'All {size} controlled witnessed functions were measured at1/2/4/8/16 private callers on eight KVM vCPUs. At eight callers,{threshold_text(8,"paired_batch_ratio_native")} functions meet10%/25%/50% native overhead on median paired batch ratios across all six instances;p95 counts are {threshold_text(8,"paired_batch_ratio_p95_native")}. Sixteen callers oversubscribe eight CPUs;median threshold counts are {threshold_text(16,"paired_batch_ratio_native")}. Two KVM guests retain {admitted} independent admissions,{timed:,} timed requests/{checks-timed:,} boundaries and {source_calls} captured original-body call sites. CSV preserves {sum(r["kind"]=="batch_quantile"for r in rows)} function/copy/arm/worker cells and zero/one-call controls. Compiled/native objects and original input recipes are unchanged. HPET batch costs include coordination,preparation,loop/readback and test API;quantiles are batch statistics. Coverage remains27/279;no new source admission or agent credit. Shared host,generic verifier extensions/cap2,048 versus upstream256;whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/` (large compressed outputs use the recorded external backing).\n'
  for old,new in [('at1/2','at 1/2'),('callers,','callers, '),('meet10%','meet 10%'),(';p95','; p95'),('CPUs;median','CPUs; median'),('retain {admitted}','retain {admitted}'),('admissions,','admissions, '),('and {source_calls}','and {source_calls}'),('preserves810','preserves 810'),('coordination,preparation','coordination, preparation'),('API;quantiles','API; quantiles'),('remains27','remains 27'),(';no new','; no new'),('host,generic','host, generic'),('cap2,048 versus upstream256','cap 2,048 versus upstream 256'),('256;whole','256; whole')]:text=text.replace(old,new)
 else:text='No cohort catalog.\n'
 if not state['complete']:text=f'Incomplete planned{size}-function scale cohort: {completed}/{size*2} fixture/guest sessions completed,{admitted} admissions and {source_calls} audited call sites across{state["KVM_boots"]} KVM attempts. '+state.get('error',state['phase'])+'. Partial rows remain diagnostic;prior27/279 controlled coverage is unchanged. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 if(raw/'archive-completion-repair.json.gz').exists():
  rows.append(dict(kind='archive_finalization_repair',**record(raw/'archive-completion-repair.json.gz')));text=text.rstrip()+' An early archive-reader stop was repaired after producer exit;timings are unchanged.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
