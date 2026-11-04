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
 text=('Witnessed fault_in_kernel_space at1/2/4/8/16 private callers on eight KVM vCPUs. '+outcome+f'{state["KVM_boots"]} KVM attempts,{admitted} independent admissions,{timed:,} timed requests and {checks-timed:,} boundaries; {source_calls} captured call sites target the unchanged original body. Exact BPF/native objects and16 numeric-address classes are reused,without dereferencing an address. Each caller receives equal work per population across48 blocks;cyclic windows use all16 start positions three times,and the full16-caller set repeats48 times;all24 arm orders occur twice,with reversed allocation,fork,count and arm order in copy2. HPET parent batches include coordination,input preparation,loop and test API;checks follow timing. Separate clock/CPU cohorts remain distinct;reported batch quantiles are not individual-request latency bounds. Controlled coverage remains27/279;no new original admission,agent decision or credit. Shared host,generic verifier extensions/cap2,048 versus upstream256;whole compiled-kernel overhead unmeasured. '+f'[CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 text=text.replace('at1/2','at 1/2').replace(';at eight','; at eight').replace('CPUs:throughput','CPUs: throughput').replace('x,paired','x, paired').replace('attempts,','attempts, ').replace('admissions,','admissions, ').replace('and{checks','and {checks').replace('; {source_calls}','; {source_calls}').replace('and16','and 16').replace('reused,without','reused, without').replace('the16','the 16').replace(';cyclic','; cyclic').replace('all16','all 16').replace('times,and','times, and').replace('full16','full 16').replace('repeats48','repeats 48').replace('across48','across 48').replace(';all24','; all 24').replace('twice,with','twice, with').replace('coordination,input','coordination, input').replace('API;checks','API; checks').replace('distinct;reported','distinct; reported').replace('remains27','remains 27').replace(';no new','; no new').replace('admission,agent','admission, agent').replace('host,generic','host, generic').replace('cap2,048 versus upstream256','cap 2,048 versus upstream 256').replace('256;whole','256; whole')
 if state.get('error'):text='Incomplete: '+state['error']+'. '+text
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
