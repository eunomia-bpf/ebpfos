#!/usr/bin/env python3
"""Report full request curves and inclusive marginal call prices separately."""
import argparse,csv,gzip,io,itertools,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');clock=plan.get('clock','hpet');rows=[];completed=timed=boundaries=admissions=0;prices={};marginals={};permutations=list(itertools.permutations(range(4)));arms=plan['arms'];counts=plan['counts'];bulk=len(plan['functions'])>2
 for metric,value in plan.items():rows.append(dict(kind='protocol',metric=metric,value=value))
 for item in record(raw/'input-readback.json.gz')if(raw/'input-readback.json.gz').exists()else[]:
  if not item['compiled_bytes_equal']or not item['native_bytes_equal']:raise ValueError('borrowed bytes differ')
  rows.append(dict(kind='reused_inputs',**item))
 for fixture,function in plan['functions'].items():
  path=raw/(fixture+'-context.json.gz')
  if path.exists():rows.append(dict(kind='compiler',fixture=fixture,function=function,metric='source_key',value=record(path)['compiler_identity']['source_key']))
  for copy in [1,2]:
   overrides=record(raw/'copy-overrides.json.gz')if(raw/'copy-overrides.json.gz').exists()else{}
   guest=raw/overrides.get(str(copy),f'copy-{copy}');prefix=fixture+'-';rc_path=guest/(prefix+'control.rc.gz')
   if not rc_path.exists():continue
   rc=int(gzip.decompress(rc_path.read_bytes()));rows.append(dict(kind='guest',fixture=fixture,copy=copy,value=rc))
   selection=guest/(prefix+'clock-selection.csv.gz')
   if selection.exists():rows.extend(dict(kind='clock_selection',fixture=fixture,copy=copy,**r)for r in table(selection))
   if rc:continue
   admitted=table(guest/(prefix+'admission.csv.gz'));checks=table(guest/(prefix+'checks.csv.gz'));cases=table(guest/(prefix+'cases.csv.gz'));orders=table(guest/(prefix+'orders.csv.gz'));summary=table(guest/(prefix+'results.csv.gz'))
   if len(admitted)!=3 or any(r['status']!='admitted'or r['result']!='0'for r in admitted):raise ValueError('missing independent admission')
   if {r['arm']for r in admitted}!={prefix+a for a in arms[1:]}:raise ValueError('loaded arms differ')
   if len(checks)!=512 or any(r['result']!=r['expected']for r in checks):raise ValueError('boundary output differs')
   expected_checks=[(prefix+arm,str(count),str(i if i<8 else(~(i-8)&0xffffffff)))for count in counts for i in range(16)for arm in arms]
   if[tuple(r[k]for k in ['arm','count','seed'])for r in checks]!=expected_checks:raise ValueError('boundary cases differ')
   expected_cases=[];expected_orders=[]
   for block in range(48):
    order=permutations[block%24 if copy==1 else 23-block%24]
    for count in counts[::1 if not(block&1)else-1]:
     expected_cases.extend((prefix+arm,str(block),str(count))for arm in arms)
     for chunk in range(16):expected_orders.extend((str(block),str(count),str(chunk),str(i),prefix+arms[order[(i+chunk)%4]])for i in range(4))
   if[tuple(r[k]for k in ['arm','block','count'])for r in cases]!=expected_cases or[tuple(r[k]for k in ['block','count','chunk','ordinal','arm'])for r in orders]!=expected_orders:raise ValueError('request scheduling differs')
   if summary!=[dict(requests='24576',blocks='48',replays='16',checked_boundaries='512')]:raise ValueError('request counts differ')
   if table(guest/(prefix+'clock.csv.gz'))!=[dict(start=clock,end=clock)]:raise ValueError('clock changed')
   lookup={}
   for r in cases:
    if r['replays']!='16'or int(r['job_ns'])<=0 or int(r['seed'])!=((int(r['block'])+1)*2654435761&0xffffffff):raise ValueError('sample timing or input differs')
    lookup[r['arm'].removeprefix(prefix),int(r['block']),int(r['count'])]=int(r['job_ns'])/16
   for block in range(48):
    for count in counts:
     group=[r for r in cases if int(r['block'])==block and int(r['count'])==count]
     if len({r['result']for r in group})!=1:raise ValueError('timed outputs differ between arms')
   rows.extend(dict(kind='admission',fixture=fixture,function=function,copy=copy,**r)for r in admitted)
   for arm in arms:
    for count in counts:
     values=[lookup[arm,b,count]for b in range(48)];q=statistics.quantiles(values,n=4,method='inclusive');mean=sum(values)/48;prices[fixture,copy,arm,count]=statistics.median(values);rows.append(dict(kind='request_curve',fixture=fixture,function=function,copy=copy,arm=arm,count=count,mean_request_ns=mean,median_request_ns=statistics.median(values),q25_ns=q[0],q75_ns=q[2],blocks=48,replays=16,scope='complete outer invocation bracket; native direct driver or stock BPF test API; input recipe,loop,hash included'))
     if count and not bulk:
      deltas=[(lookup[arm,b,count]-lookup[arm,b,0])/count for b in range(48)];rows.append(dict(kind='zero_subtracted_curve',fixture=fixture,function=function,copy=copy,arm=arm,count=count,median_ns_per_call=statistics.median(deltas),positive_blocks=sum(v>0 for v in deltas),blocks=48,scope='paired same-block request minus zero-count bracket; inclusive recipe/loop/hash and API variance; negative windows retained'))
    values=[(lookup[arm,b,16384]-lookup[arm,b,4096])/12288 for b in range(48)];median=statistics.median(values);marginals[fixture,copy,arm]=median;q=statistics.quantiles(values,n=4,method='inclusive');rows.append(dict(kind='incremental_price',fixture=fixture,function=function,copy=copy,arm=arm,median_ns_per_call=median,q25_ns=q[0],q75_ns=q[2],positive_blocks=sum(v>0 for v in values),blocks=48,scope='paired16384-minus4096-call windows; recipe/loop/hash and API variance included; unchanged bytes'))
    if not bulk:
     for block,value in enumerate(values):rows.append(dict(kind='incremental_block',fixture=fixture,function=function,copy=copy,arm=arm,block=block,ns_per_call=value))
   for arm in arms[1:]:
    rows.append(dict(kind='incremental_native_comparison',fixture=fixture,function=function,copy=copy,arm=arm,ratio=marginals[fixture,copy,arm]/marginals[fixture,copy,'native']))
    for count in counts:rows.append(dict(kind='request_native_comparison',fixture=fixture,function=function,copy=copy,arm=arm,count=count,ratio=prices[fixture,copy,arm,count]/prices[fixture,copy,'native',count],scope='full request medians; zero count still incurs the API/driver and clock bracket'))
   completed+=1;timed+=24576;boundaries+=512;admissions+=3
 for path in sorted(raw.glob('copy-*-command.json.gz')):
  data=record(path)
  if'image_sha256'in data:rows.append(dict(kind='image',source=path.name,metric='sha256',value=data['image_sha256']))
 if(raw/'calls.json.gz').exists():
  calls=record(raw/'calls.json.gz')
  if len(calls)!=admissions or any(not r['copied_bytes_equal']or r['source_calls']<1 for r in calls):raise ValueError('actual source calls absent')
  rows.extend(dict(kind='stock_JIT_call',**r)for r in calls)
 if(raw/'clock-refusals.json.gz').exists():
  for refusal in record(raw/'clock-refusals.json.gz'):
   rows.append(dict(kind='clock_refusal',**refusal))
   for path in sorted((raw/refusal['source']).glob('*-clock-selection.csv.gz')):
    rows.extend(dict(kind='prior_clock_selection',source=str(path.relative_to(raw)),**r)for r in table(path))
 if(raw/'report-repair.json.gz').exists():rows.append(dict(record(raw/'report-repair.json.gz'),kind='report_repair'))
 if(raw/'scratch-relocation.json.gz').exists():rows.extend(dict(r,kind='scratch_relocation',artifact_kind=r['kind'])for r in record(raw/'scratch-relocation.json.gz')['relocations'])
 for metric,value in [('attempted_KVM_boots',state['KVM_boots']),('completed_fixture_copies',completed),('timed_requests',timed),('boundary_checks',boundaries),('admitted_loads',admissions),('controlled_names',plan.get('controlled_names',22)),('new_priced_names',0),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 def span(fixture,count):
  values=[r['ratio']for r in rows if r['kind']=='request_native_comparison'and r['fixture']==fixture and r['count']==count]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 def marginal_span(fixture):
  values=[r['median_ns_per_call']for r in rows if r['kind']=='incremental_price'and r['fixture']==fixture and r['arm']!='native'];ratios=[r['ratio']for r in rows if r['kind']=='incremental_native_comparison'and r['fixture']==fixture]
  return f'{min(values):.3f}–{max(values):.3f}ns/call ({min(ratios):.3f}–{max(ratios):.3f}x native)'if values else'unmeasured'
 outcomes='; '.join(f'{name}: {marginal_span(fixture)}'for fixture,name in plan['functions'].items());zero=[r['median_request_ns']/1000 for r in rows if r['kind']=='request_curve'and r['arm']=='native'and r['count']==0];floor=f'{min(zero):.2f}–{max(zero):.2f}us'if zero else'unmeasured'
 text=f'Witnessed request scale on unchanged complete fixtures: {outcomes}. Marginal prices use paired16,384-minus4,096-call windows, including recipe,loop,hash and API variance. The0/1/16/64/256/1,024/4,096/16,384-call curves reuse exact compiled/native objects; zero-call native requests already cost {floor} with this clock. Full request costs include native invocation or the stock BPF test API and clock bracket. Actual KVM attempts {state["KVM_boots"]}, {admissions} admitted loads, {timed:,} timed requests/{boundaries:,} boundaries; stock-JIT readback retains real source calls. Three independently loaded copies, all24 orders twice and reversed allocation/fixture orders expose copy variance. Coverage stays{plan.get("controlled_names",22)}/279; prior U229/279 is a separate traced method. No new agent decision or optimization credit. Shared host, {clock.upper()}/CPU0; generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if bulk:
  for row in rows:row.pop('scope',None)
  values=[r['median_ns_per_call']for r in rows if r['kind']=='incremental_price'and r['arm']!='native'];ratios=[r['ratio']for r in rows if r['kind']=='incremental_native_comparison']
  summary=f'{min(values):.3f}–{max(values):.3f} ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'if values else'no completed prices'
  text=f'All {len(plan["functions"])} previously controlled witnessed functions share an explicitly selected {clock.upper()} clock and the same 0–16,384-call request protocol. Paired large-window prices span {summary}; per-function native comparisons and full request curves are in CSV. Exact compiled/native objects are reused. Actual KVM attempts {state["KVM_boots"]}, {admissions} independent admissions, {timed:,} timed requests/{boundaries:,} output checks; stock-JIT disassembly retains each original source call. Three loaded copies, all 24 arm orders twice and reversed allocation/function orders expose copy variance. Prices include input preparation, looping, hashing and API variance; full requests include fixture entry and clock brackets. Controlled coverage remains {plan.get("controlled_names",22)}/279; U traced 229/279 is a separate method. No new agent decision or credit. Shared host, CPU0; generic verifier extensions/subprogram cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if not(raw/'calls.json.gz').exists():
  text=text.replace('stock-JIT readback retains real source calls','source-call readback remains incomplete').replace('stock-JIT disassembly retains each original source call','source-call readback remains incomplete')
 if not state['complete']:
  failed_clock=sum(r['kind']=='clock_selection'and r.get('selectable')=='0'for r in rows)
  text=f'Incomplete: {completed}/{len(plan["functions"])*2} fixture/guest sessions completed; {failed_clock} sessions could not select {clock.upper()}. '+text
  text=text.replace('Three loaded copies, all 24 arm orders twice and reversed allocation/function orders expose copy variance.','Each completed session uses three loaded copies and all 24 arm orders twice; independent second-guest variance is unmeasured.')
 if(raw/'clock-refusals.json.gz').exists():
  text=text.rstrip()+f' An earlier guest could not select TSC and admitted no programs; its raw outputs and clock refusal remain recorded.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
