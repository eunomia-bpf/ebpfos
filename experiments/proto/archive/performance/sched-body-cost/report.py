#!/usr/bin/env python3
"""Compare checked scalar bodies; never infer timings for missing contracts."""
from pathlib import Path
import argparse,csv,gzip,io,collections,statistics,json
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def q(a,p):
 a=sorted(a);x=(len(a)-1)*p;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def write(name,data):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--compiled',required=True);p.add_argument('--native',required=True);a=p.parse_args();samples=[];admissions=[];differentials=[];seen={}
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  d=a.raw/label
  for n in ['control','module','unload']:assert gzip.decompress((d/(n+'.rc.gz')).read_bytes()).strip()==b'0',(arm,n)
  clock=gzip.decompress((d/'clocksource.gz').read_bytes()).decode().strip();assert clock=='kvm-clock',(arm,clock)
  for r in read(d/'samples.csv.gz'):samples.append(dict(arm=arm,**r))
  for r in read(d/'admission.csv.gz'):admissions.append(dict(arm=arm,**r))
  for r in read(d/'checks.csv.gz'):
   key=(r['id'],r['cohort']);result=int(r['result'])
   if key in seen:assert seen[key]==result,(key,seen[key],result)
   else:seen[key]=result
   differentials.append(dict(arm=arm,**r))
 groups=collections.defaultdict(list)
 for r in samples:groups[(r['arm'],r['id'],r['function'],r['copy'],r['cohort'],r['mode'],r['repetitions'])].append(int(r['elapsed_ns'])/int(r['repetitions']))
 latency=[]
 for key,values in sorted(groups.items()):
  arm,uid,name,copy,cohort,mode,reps=key;latency.append(dict(arm=arm,id=uid,function=name,copy=copy,cohort=cohort,mode=mode,repetitions=reps,count=len(values),median_ns=q(values,.5),p90_ns=q(values,.9),p99_ns=q(values,.99),min_ns=min(values),max_ns=max(values)))
 # Paired contrasts use rotating windows from the same loaded body, not
 # medians subtracted across unlike inputs or load addresses.
 windows=collections.defaultdict(dict)
 for r in samples:
  if r['arm']=='compiled' and r['repetitions']=='1024':windows[(r['id'],r['function'],r['copy'],r['cohort'],r['trial'])][r['mode']]=int(r['elapsed_ns'])/1024
 deltas=collections.defaultdict(list)
 for (uid,name,copy,cohort,round),m in windows.items():
  assert set(m)=={'0','1','2'}
  for label,left,right in [('switchable_minus_fixed','1','0'),('compiled_minus_native_same_guest','1','2')]:deltas[(uid,name,copy,cohort,label)].append(m[left]-m[right])
 differences=[]
 for key,values in sorted(deltas.items()):
  uid,name,copy,cohort,label=key;differences.append(dict(id=uid,function=name,copy=copy,cohort=cohort,contrast=label,count=len(values),median_ns=q(values,.5),p25_ns=q(values,.25),p75_ns=q(values,.75),p99_ns=q(values,.99),min_ns=min(values),max_ns=max(values)))
 inv=list(csv.DictReader((HERE/'inventory.csv').open()));coverage=[];comparison=[]
 for row in inv:
  uid=row['id'];c=[r for r in latency if r['id']==uid and r['arm']=='compiled' and r['mode']=='1' and r['repetitions']=='1024'];native=[r for r in latency if r['id']==uid and r['arm']=='native' and r['repetitions']=='1024']
  reason='measured' if c else 'object_argument_contract' if int(row['used_pointer_args']) else 'globals_or_execution_context'
  if all(row[k]=='0' for k in ['used_pointer_args','loads','stores','nonintrinsic_calls']) and not c:reason='benchmark_load_refused'
  coverage.append(dict(id=uid,function=row['function'],status=reason,kind='trivial' if int(row['instructions'])<=2 else 'nontrivial',copies=len({r['copy'] for r in c}),cohorts=len({r['cohort'] for r in c})))
  for cohort in range(4):
   cc=[r['median_ns'] for r in c if r['cohort']==str(cohort)];nn=[r['median_ns'] for r in native if r['cohort']==str(cohort)]
   if cc and nn:
    cm=statistics.median(cc);nm=statistics.median(nn);comparison.append(dict(id=uid,function=row['function'],kind=coverage[-1]['kind'],cohort=cohort,compiled_copies=len(cc),compiled_median_ns=cm,native_separate_median_ns=nm,difference_ns=cm-nm,ratio=cm/nm))
 write('latency.csv',latency);write('differences.csv',differences);write('comparison.csv',comparison);write('coverage.csv',coverage);write('admission.csv',admissions);write('differential.csv',differentials)
 attempts=[dict(attempt=p.name,failed=(p/'failure.log.gz').exists(),final=p.name in [a.compiled,a.native]) for p in sorted((a.raw/'attempts').iterdir())];write('attempts.csv',attempts)
 assert all(p.stat().st_size<=1000000 for p in HERE.glob('*.csv'))
 print(json.dumps(dict(timing_windows=len(samples),admitted_loads=sum(int(r['load_result'])==0 for r in admissions),refused_loads=sum(int(r['load_result'])!=0 for r in admissions),measured_functions=sum(r['status']=='measured' for r in coverage),whole_cohort=len(coverage),matching_reference_records=len(differentials))))
 for r in sorted((r for r in comparison if r['kind']=='nontrivial'),key=lambda r:r['difference_ns'],reverse=True):print(r)
if __name__=='__main__':main()
