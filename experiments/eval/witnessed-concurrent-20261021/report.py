#!/usr/bin/env python3
"""Read real KVM private-caller timings and keep native and coordination costs distinct."""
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
   if len(cases)!=1728 or len(workers)!=4032 or len(boundaries)!=768:raise ValueError('incomplete function population')
   if len(totals)!=1 or any(int(totals[0][k])!=v for k,v in dict(requests=516096,blocks=48,replays=128,checked_boundaries=768,output_checks=516096).items()):raise ValueError('request/check totals differ')
   if any(r['result']!=r['expected']for r in boundaries+workers):raise ValueError('differential output mismatch')
   if any(r['worker']!=r['cpu']or int(r['requests'])!=128 for r in workers):raise ValueError('worker placement differs')
   indexed={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases}
   if len(indexed)!=1728:raise ValueError('duplicated timing cell')
   worker_groups=collections.defaultdict(list)
   for r in workers:worker_groups[r['arm'],int(r['block']),int(r['count']),int(r['workers'])].append(r)
   expected_orders=[];permutations=__import__('itertools').permutations(range(4));permutations=list(permutations);variants=plan['arms']
   for block in range(48):
    populations=[1,2,4];counts=[0,1,1024]
    if(block+copy)&1:populations.reverse();counts.reverse()
    for population in populations:
     subset=block if copy==1 else 47-block;mask=(1<<(subset%4))if population==1 else [3,5,9,6,10,12][subset%6]if population==2 else 15
     for count in counts:
      order=permutations[block%24 if copy==1 else 23-block%24]
      for ordinal,variant in enumerate(order):expected_orders.append(dict(block=str(block),count=str(count),workers=str(population),mask=str(mask),ordinal=str(ordinal),arm=variants[variant]))
   if table(guest/(fixture+'-orders.csv.gz'))!=expected_orders:raise ValueError('balanced order changed')
   groups=collections.defaultdict(list)
   for key,row in indexed.items():
    group=worker_groups[key];population=key[3];mask=int(row['mask'])
    if len(group)!=population or {int(r['worker'])for r in group}!={i for i in range(4)if mask&(1<<i)}:raise ValueError('wrong worker subset')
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
   timed+=516096;checks+=516096+768;completed+=1
 for entry in record(raw/'calls.json.gz')if(raw/'calls.json.gz').exists()else[]:rows.append(dict(kind='stock_JIT_call',**entry))
 for entry in record(raw/'clock-refusals.json.gz')if(raw/'clock-refusals.json.gz').exists()else[]:rows.append(dict(kind='clock_refusal',**entry))
 for path in sorted(raw.glob('copy-*-command.json.gz')):
  entry=record(path)
  if'image_sha256'in entry:rows.append(dict(kind='image',metric=path.name,value=entry['image_sha256']))
 source_calls=sum(int(r['source_calls'])for r in rows if r['kind']=='stock_JIT_call')
 if state['complete']and(completed!=2*size or admitted!=24*size or source_calls!=24*size):raise ValueError('incomplete admissions or source-call readback')
 if(raw/'host-controls.json.gz').exists():rows.append(dict(kind='host_controls',**record(raw/'host-controls.json.gz')))
 if(raw/'untimed-native-readback.json.gz').exists():rows.extend(dict(kind='native_clock_readback',**r)for r in record(raw/'untimed-native-readback.json.gz'))
 for metric,value in dict(KVM_boots=state['KVM_boots'],completed_function_guests=completed,admitted_loads=admitted,timed_requests=timed,output_checks=checks,source_call_sites=source_calls,controlled_functions=size,new_priced_functions=0).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(key,population,count,scale=1):
  values=[float(r[key])/scale for r in prices if r['arm']!='native'and r['workers']==population and r['count']==count];return f'{min(values):.3f}–{max(values):.3f}'
 if state['complete']:
  outcome=f'With 1,024 calls per request, four-caller batch throughput is {span("paired_throughput_vs_one",4,1024)}x its one-caller value; paired whole-batch cost is {span("paired_batch_ratio_native",4,1024)}x matched native. Per-function prices, zero/one-call controls and both guests are in CSV. '
 else:outcome=''
 text=f'The same {size} controlled witnessed functions run with 1/2/4 persistent private callers on four KVM vCPUs, at counts 0/1/1,024 and 128 requests per worker burst. '+outcome+f'{state["KVM_boots"]} KVM attempts admit {admitted} loads, check {timed:,} timed requests plus boundary outputs, and retain {source_calls} original source-call sites in stock-JIT disassembly. Exact compiled/native objects are reused. Native globals use separate process address spaces; each BPF caller owns a separate instance. All 24 arm orders repeat twice, CPU singleton/pair subsets balance, allocation/function orders reverse. Parent batch time includes coordination, recipes, loop/hash, test API and clock brackets; checks follow timing. '+('HPET mode takes no explicit worker timestamps; low-count prices include its clock floor. 'if plan['clock']=='hpet'else'Eligible TSC also records worker elapsed separately. ')+f'Shared host, selected {plan["clock"]}, parent CPU0; generic verifier extensions/cap 2,048 versus upstream 256. Coverage stays {coverage}/279; U traced 229/279 is separate. No agent credit. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if not state['complete']:
  text='Concurrent witnessed evaluation stopped: '+' '.join(state.get('error',state['phase']).split())+f'. Actual evidence: {state["KVM_boots"]} KVM attempts, {admitted} admissions, {timed} timed requests and {source_calls} audited source-call sites. No completed concurrent price. This preparation failure does not change the prior{coverage}/279 controlled coverage. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
