#!/usr/bin/env python3
"""Compare eight and sixteen active callers without confusing throughput and latency."""
import argparse,collections,csv,gzip,io,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(values):
 v=sorted(values);return dict(median=statistics.median(v),p05=v[math.ceil(.05*len(v))-1],p95=v[math.ceil(.95*len(v))-1])
def compare(kind,function,copy,arm,indexed,keys,reference=None):
 row=dict(kind=kind,function=function,copy=copy,arm=arm,paired_windows=len(keys),guest_cpus=8,callers_before=8,callers_after=16,oversubscribed_after=True)
 a=[indexed[arm,8,k]for k in keys];b=[indexed[arm,16,k]for k in keys]
 for name,values in [('throughput_vs_eight',[2*x/y for x,y in zip(a,b)]),('batch_growth',[y/x for x,y in zip(a,b)]),('per_caller_throughput_vs_eight',[x/y for x,y in zip(a,b)])]:
  for metric,value in stats(values).items():row[name+'_'+metric]=value
 row['throughput_gain_percent_median']=100*(row['throughput_vs_eight_median']-1)
 row['ratio_of_mean_throughput']=2*sum(a)/sum(b)
 if reference:
  for workers in [8,16]:
   ratios=[indexed[arm,workers,k]/indexed[reference,workers,k]for k in keys]
   for metric,value in stats(ratios).items():row[f'paired_native_ratio_at{workers}_{metric}']=value
  changes=[(indexed[arm,16,k]/indexed[reference,16,k])/(indexed[arm,8,k]/indexed[reference,8,k])for k in keys]
  for metric,value in stats(changes).items():row['relative_native_overhead_change_'+metric]=value
 return row
def report(raw,destination=None):
 dest=destination or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];functions=[];native=[];application=[]
 for key,value in plan.items():rows.append(dict(kind='method',metric=key,value=value))
 fp=record(raw/'functions/plan.json.gz');function_summary=table(raw/'functions/report.csv.gz');old={(r['function'],r['copy'],r['arm'],r['workers']):r for r in function_summary if r['kind']=='batch_quantile'}
 for copy in [1,2]:
  for fixture,function in fp['functions'].items():
   cases=[r for r in table(raw/'functions'/f'copy-{copy}'/(fixture+'-cases.csv.gz'))if r['count']=='1024'and r['workers']in ['8','16']];indexed={(r['arm'],int(r['workers']),int(r['block'])):int(r['batch_ns'])for r in cases};assert len(indexed)==384
   for arm in fp['arms']:
    row=compare('function_native'if arm=='native'else'function_instance',function,copy,arm,indexed,list(range(48)),None if arm=='native'else'native');row.update(calls_per_request=1024,requests_per_caller=128)
    if arm=='native':native.append(row)
    else:
     prior=old[function,str(copy),arm,'16'];assert math.isclose(row['throughput_vs_eight_median'],float(prior['paired_throughput_vs_eight']),rel_tol=1e-12)
     for workers in [8,16]:
      prior=old[function,str(copy),arm,str(workers)];assert math.isclose(row[f'paired_native_ratio_at{workers}_median'],float(prior['paired_batch_ratio_native']),rel_tol=1e-12)
     functions.append(row)
    rows.append(row)
 for function in fp['functions'].values():
  group=[r for r in functions if r['function']==function];baseline=[r for r in native if r['function']==function];assert len(group)==6 and len(baseline)==2
  row=dict(kind='function_summary',function=function,loaded_instances=6)
  for field in ['throughput_vs_eight_median','throughput_vs_eight_p05','paired_native_ratio_at8_median','paired_native_ratio_at16_median','paired_native_ratio_at8_p95','paired_native_ratio_at16_p95']:
   row[field+'_min']=min(r[field]for r in group);row[field+'_max']=max(r[field]for r in group)
  for field in ['throughput_vs_eight_median','throughput_vs_eight_p05']:
   row['native_'+field+'_min']=min(r[field]for r in baseline);row['native_'+field+'_max']=max(r[field]for r in baseline)
  rows.append(row)
 for population,source,size in [('compiled',functions,6),('native',native,2)]:
  for statistic in ['median','p05']:
   for percent in [0,5,10,25]:
    passed=sum(all(r['throughput_vs_eight_'+statistic]>=1+percent/100 for r in source if r['function']==function)for function in fp['functions'].values());rows.append(dict(kind='function_gain_count',population=population,statistic=statistic,threshold_percent=percent,value=passed,functions=len(fp['functions']),instances_per_function=size))
 ap=record(raw/'application/plan.json.gz');app_summary=table(raw/'application/report.csv.gz')
 for copy in [1,2]:
  cases=[r for r in table(raw/'application'/f'copy-{copy}.csv.gz')if r['stage']=='timed'and r['workers']in ['8','16']];indexed={(r['arm'],int(r['workers']),(int(r['block']),int(r['replay']))):int(r['batch_ns'])for r in cases};assert len(indexed)==768;keys=[(b,r)for b in range(24)for r in range(4)]
  for arm in ap['arms']:
   row=compare('application','git-index-pack-mixed',copy,arm,indexed,keys,'native-source'if arm in ['original','selected']else None);row.update(jobs_per_caller=1,mix='50% uniform/25% source/25% delta')
   prior=next(r for r in app_summary if r['kind']=='scaling'and r['copy']==str(copy)and r['workers']=='16'and r['arm']==arm);assert math.isclose(row['ratio_of_mean_throughput'],float(prior['throughput_vs_eight_workers']),rel_tol=1e-12)
   if arm in ['original','selected']:
    for workers in [8,16]:
     prior=next(r for r in app_summary if r['kind']=='native_comparison'and r['copy']==str(copy)and r['workers']==str(workers)and r['arm']==arm and r['native']=='native-source')
     for field,old_field in [('median','paired_batch_ratio_median'),('p95','paired_batch_ratio_p95')]:assert math.isclose(row[f'paired_native_ratio_at{workers}_{field}'],float(prior[old_field]),rel_tol=1e-12)
   application.append(row);rows.append(row)
 def gain_count(statistic,percent):return next(r['value']for r in rows if r['kind']=='function_gain_count'and r['population']=='compiled'and r['statistic']==statistic and r['threshold_percent']==percent)
 def span(field,scale=1):
  v=[r[field]*scale for r in application if r['arm']=='selected'];return f'{min(v):.3f}–{max(v):.3f}'
 source_counts={r['metric']:int(r['value'])for r in function_summary if r['kind']=='count'};app_counts={r['metric']:r['value']for r in app_summary if r['kind']=='count'}
 counts=dict(functions=len(fp['functions']),function_instances=len(functions),native_function_instances=len(native),application_cells=len(application),source_KVM_guests=record(raw/'functions/state.json.gz')['KVM_boots']+record(raw/'application/state.json.gz')['KVM_boots'],source_function_admissions=source_counts['admitted_loads'],source_function_timed_requests=source_counts['timed_requests'],source_Git_outputs=int(app_counts['exact_Git_jobs']),new_KVM_boots=0,new_agent_credit_ns=0)
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 text=f'Adding active callers from eight to sixteen on the same eight KVM CPUs yields at least5% median throughput gain in every loaded instance for {gain_count("median",5)}/{len(fp["functions"])} witnessed functions; at10% the count is {gain_count("median",10)}, and {gain_count("p05",0)} functions have a nonnegative5th-percentile gain across all six instances. For mixed Git index-pack, selected CRC gives {span("throughput_vs_eight_median")}x median paired throughput and {span("throughput_vs_eight_p05")}x at the5th percentile; paired native-source batch-ratio medians change from {span("paired_native_ratio_at8_median")}x to {span("paired_native_ratio_at16_median")}x. CSV retains signed gains, native controls and all instances:48 paired function windows versus96 paired Git batches per cell. Percentiles describe observed windows,not confidence bounds. These are aggregate throughput and makespan comparisons,not individual call latency; resident instances were already loaded,so allocation cost is unmeasured. Derivation reuses four KVM guests,2,592 function admissions/123,420,672 requests and23,936 matching Git outputs; no new execution,coverage,selector change or credit. Shared host,HPET,generic verifier extensions/cap2,048 versus upstream256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/` (compressed snapshots in `{plan["raw_backing"]}`).\n'
 for old_text,new_text in [('least5%','least 5%'),('at10%','at 10%'),('nonnegative5th','nonnegative 5th'),('the5th','the 5th'),('instances:48','instances: 48'),('versus96','versus 96'),('windows,not','windows, not'),('comparisons,not','comparisons, not'),('loaded,so','loaded, so'),('guests,2,592','guests, 2,592'),('and23,936','and 23,936'),('execution,coverage,selector','execution, coverage, selector'),('host,HPET,generic','host, HPET, generic'),('cap2,048 versus upstream256','cap 2,048 versus upstream 256')]:text=text.replace(old_text,new_text)
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
