#!/usr/bin/env python3
"""Keep request-normalized whole-job cost separate from recipe loop cost."""
import argparse,collections,csv,gzip,io,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stats(values):
 v=sorted(values);return dict(median=statistics.median(v),p05=v[math.ceil(len(v)/20)-1],p95=v[math.ceil(19*len(v)/20)-1],nonpositive=sum(x<=0 for x in v))
def report(raw,dest=None):
 raw=raw.absolute();dest=dest or HERE;rows=[];paired=[];helper=[];groups=collections.defaultdict(list)
 for r in table(raw/'witnessed/signed-blocks.csv.gz'):
  if r['clock']=='task-clock'and r['low']=='1024'and r['high']=='16384':groups[r['function'],int(r['copy']),r['arm'],int(r['workers'])].append(r)
 for (function,copy,arm,workers),group in sorted(groups.items()):
  assert len(group)==48 and sorted(int(r['block'])for r in group)==list(range(48));values=[F(int(r['compiled_difference_ns'])-int(r['native_difference_ns']),int(r['extra_calls']))for r in group];s=stats(values)
  rows.append(dict(kind='recipe_CPU_difference',function=function,copy=copy,arm=arm,workers=workers,blocks=48,unit='ns per additional recipe/loop call',low=1024,high=16384,median_ns=float(s['median']),p05_ns=float(s['p05']),p95_ns=float(s['p95']),nonpositive_pairs=s['nonpositive'],extra_calls_per_batch=int(group[0]['extra_calls']),scope='signed compiled-minus-native sequential interval contrast;recipe,loop,test API and accounting variance remain;not isolated function body or additive binding overhead'))
  for r in group:helper.append(dict(function=function,copy=copy,arm=arm,workers=workers,block=r['block'],compiled_difference_ns=r['compiled_difference_ns'],native_difference_ns=r['native_difference_ns'],extra_calls=r['extra_calls']))
 assert len(groups)==324 and len(helper)==15552
 for workload,selected,native,prefix in [('git','selected','native-candidate','mixed'),('openssl','proposal','native-128','scale')]:
  for copy in [1,2]:
   base=raw/workload/f'{prefix}-{copy}';batches=[r for r in table(base/'batches.csv.gz')if r['stage']=='timed'and r['arm']in [selected,native]];jobs=collections.defaultdict(list)
   for r in table(base/'jobs.csv.gz'):
    if r['stage']=='timed'and r['arm']in [selected,native]:jobs[r.get('size','0'),int(r['workers']),int(r['block']),int(r['replay']),r['arm']].append(r)
   index={(r.get('size','0'),int(r['workers']),int(r['block']),int(r['replay']),r['arm']):r for r in batches};assert len(index)==len(batches);cases=collections.defaultdict(list)
   for size,workers,block,replay,arm in sorted(index):
    if arm!=selected:continue
    a=index[size,workers,block,replay,selected];b=index[size,workers,block,replay,native];aj=jobs[size,workers,block,replay,selected];bj=jobs[size,workers,block,replay,native]
    assert len(aj)==len(bj)==int(a['jobs'])==int(b['jobs'])==workers and {r['worker']for r in aj}=={r['worker']for r in bj}
    for batch,items in [(a,aj),(b,bj)]:assert int(batch['task_clock_ns'])==sum(int(r['task_clock_ns'])for r in items)
    exposure=sum(int(r['commands'])for r in aj);assert exposure>0 and exposure==sum(int(r['commands'])for r in bj)
    am={r['worker']:r for r in aj};bm={r['worker']:r for r in bj}
    for worker,x in am.items():
     y=bm[worker];assert x['compiled']=='1'and y['compiled']=='0'and x['version']=='3'and y['version']==('1'if workload=='git'else'3')
     fields=['pack','hash','index_bytes','index_match','bytes','commands']if workload=='git'else['size','digest','input_bytes','initializations','source_blocks','commands','failures']
     for field in fields:
      if field=='size':continue
      assert x[field]==y[field],(workload,field)
    item=dict(workload=workload,copy=copy,size=int(size),workers=workers,block=block,replay=replay,jobs=workers,compiled_requests=exposure,compiled_CPU_ns=int(a['task_clock_ns']),native_CPU_ns=int(b['task_clock_ns']),compiled_wall_ns=int(a['batch_ns']),native_wall_ns=int(b['batch_ns']))
    paired.append(item);cases[int(size),workers].append(item)
   for (size,workers),v in sorted(cases.items()):
    assert len(v)==(96 if workload=='git'else 40);count=sum(x['jobs']for x in v);requests=sum(x['compiled_requests']for x in v);compiled=sum(x['compiled_CPU_ns']for x in v);reference=sum(x['native_CPU_ns']for x in v);cpu=[F(x['compiled_CPU_ns']-x['native_CPU_ns'],x['jobs'])for x in v];s=stats(cpu)
    rows.append(dict(kind='application_CPU_difference',workload=workload,copy=copy,size=size,workers=workers,arm=selected,native=native,blocks=len(v),jobs=count,compiled_requests=requests,unit='ns per whole application job',median_ns=float(s['median']),p05_ns=float(s['p05']),p95_ns=float(s['p95']),nonpositive_pairs=s['nonpositive'],compiled_CPU_total_ns=compiled,native_CPU_total_ns=reference,CPU_difference_total_ns=compiled-reference,CPU_difference_mean_ns_per_job=float(F(compiled-reference,count)),compiled_CPU_mean_ns_per_job=float(F(compiled,count)),native_CPU_mean_ns_per_job=float(F(reference,count)),provider_requests_per_job=float(F(requests,count)),whole_job_CPU_difference_ns_per_provider_request=float(F(compiled-reference,requests)),scope='signed paired whole-process cost difference normalized by observed provider request volume;includes application,provider,test API and process work;not isolated export/body/binding cost'))
 assert len(paired)==1760 and sum(r['kind']=='application_CPU_difference'for r in rows)==30
 for key,value in dict(controlled_functions=27,controlled_denominator=279,recipe_cells=324,recipe_block_pairs=15552,application_cells=30,application_block_pairs=1760,source_KVM_guests=6,recipe_nonpositive_medians=sum(r['median_ns']<=0 for r in rows if r['kind']=='recipe_CPU_difference'),recipe_nonpositive_pairs=sum(r['nonpositive_pairs']for r in rows if r['kind']=='recipe_CPU_difference'),application_nonpositive_pairs=sum(r['nonpositive_pairs']for r in rows if r['kind']=='application_CPU_difference'),new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():rows.append(dict(kind='count',metric=key,value=value))
 report_counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 apps=[r for r in rows if r['kind']=='application_CPU_difference'and r['workers']in [8,16]]
 def span(workload,column,scale=1):
  v=[r[column]/scale for r in apps if r['workload']==workload and(workload=='git'or r['size']==67108864)];return f'{min(v):.3f}–{max(v):.3f}'
 text=f'At eight/sixteen callers,matched-candidate Git adds {span("git","CPU_difference_mean_ns_per_job",1e6)}ms guest CPU per job; 64MiB OpenSSL SHA adds {span("openssl","CPU_difference_mean_ns_per_job",1e6)}ms. Dividing the whole-job difference by observed provider request counts gives {span("git","whole_job_CPU_difference_ns_per_provider_request")}ns/request for Git and {span("openssl","whole_job_CPU_difference_ns_per_provider_request")}ns/request for SHA; these include application/provider/process work and do not isolate exported-function cost. Separate CSV rows retain324 high-interval signed recipe differences for27/279 witnessed names across six instances and two caller populations. Signed recipe differences span negative and positive values;{report_counts["recipe_nonpositive_medians"]}/324 medians and {report_counts["recipe_nonpositive_pairs"]:,}/15,552 paired differences are nonpositive,alongside {report_counts["application_nonpositive_pairs"]}/1,760 application differences. Six existing KVM guests supply all data; this extraction adds no execution,agent decision or savings credit. Guest task-clock can include host descheduling; sixteen callers share eight guest CPUs. Generic verifier extensions/cap2,048 versus upstream256; whole compiled-kernel overhead remains unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,population in [('application-pairs.csv.gz',paired),('recipe-pairs.csv.gz',helper)]:
  s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(population[0]),lineterminator='\n');w.writeheader();w.writerows(population);(raw/name).write_bytes(gzip.compress(s.getvalue().encode()))
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw,a.report_dir)
