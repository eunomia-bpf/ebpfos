#!/usr/bin/env python3
"""Keep placement, call orientation and whole-window quantiles separate."""
from pathlib import Path
import argparse,csv,gzip,io,collections,statistics
HERE=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def q(a,p):
 a=sorted(a);x=(len(a)-1)*p;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def write(name,data):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--compiled',required=True);p.add_argument('--native',required=True);a=p.parse_args();all_samples=[];admissions=[];clocks=[];reference={};validation_counts=collections.Counter();bindings=[]
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  d=a.raw/label
  for n in ['control','module','unload']:assert gzip.decompress((d/(n+'.rc.gz')).read_bytes()).strip()==b'0',(label,n)
  for r in read(d/'clocks.csv.gz'):assert r['before']==r['after']=='kvm-clock';clocks.append(dict(arm=arm,**r))
  for r in read(d/'admission.csv.gz'):admissions.append(r)
  for r in read(d/'bindings.csv.gz'):assert r['root_refused']=='1';bindings.append(r)
  for r in read(d/'validation.csv.gz'):
   key=(r['id'],r['variant'],r['index']);value=int(r['expected']);assert value==int(r['baseline'])==int(r['candidate'])
   inputs=tuple(r['input'+str(i)] for i in range(4))
   if key in reference:assert reference[key]==(inputs,value)
   else:reference[key]=(inputs,value)
   validation_counts[(arm,r['id'],r['variant'])]+=1
  for r in read(d/'samples.csv.gz'):
   mode=int(r['mode']);ori=int(r['orientation']);role='native' if mode==2 else 'base' if mode==ori else 'opt';all_samples.append(dict(arm=arm,role=role,**r))
 groups=collections.defaultdict(list);windows=collections.defaultdict(dict)
 for r in all_samples:
  key=(r['arm'],r['id'],r['function'],r['variant'],r['copy'],r['orientation'],r['cohort'],r['role'],r['repetitions']);groups[key].append(int(r['elapsed_ns'])/int(r['repetitions']))
  if r['arm']=='compiled' and r['repetitions']=='1024':windows[(r['id'],r['variant'],r['copy'],r['orientation'],r['cohort'],r['trial'])][r['role']]=int(r['elapsed_ns'])/1024
 latency=[]
 for key,values in sorted(groups.items()):
  arm,uid,name,var,copy,ori,cohort,role,reps=key;latency.append(dict(arm=arm,id=uid,function=name,variant=var,copy=copy,orientation=ori,cohort=cohort,role=role,repetitions=reps,count=len(values),median_ns=q(values,.5),p90_ns=q(values,.9),p99_ns=q(values,.99),min_ns=min(values),max_ns=max(values)))
 deltas=collections.defaultdict(list)
 for (uid,var,copy,ori,cohort,round),values in windows.items():
  assert set(values)=={'base','opt','native'}
  for label,left,right in [('opt_minus_base','opt','base'),('base_minus_native','base','native'),('opt_minus_native','opt','native')]:deltas[(uid,var,copy,ori,cohort,label)].append(values[left]-values[right])
 differences=[]
 for key,values in sorted(deltas.items()):
  uid,var,copy,ori,cohort,contrast=key;differences.append(dict(id=uid,variant=var,copy=copy,orientation=ori,cohort=cohort,contrast=contrast,count=len(values),median_ns=q(values,.5),p25_ns=q(values,.25),p75_ns=q(values,.75),p99_ns=q(values,.99),min_ns=min(values),max_ns=max(values)))
 summary=[]
 for var in ['table','shift','factor']:
  for cohort in range(4):
   row=dict(variant=var,cohort=cohort)
   for role in ['base','opt','native']:
    values=[r['median_ns'] for r in latency if r['arm']=='compiled' and r['variant']==var and r['cohort']==str(cohort) and r['role']==role and r['repetitions']=='1024'];row[role+'_median_ns']=statistics.median(values)
   values=[r['median_ns'] for r in differences if r['variant']==var and r['cohort']==str(cohort) and r['contrast']=='opt_minus_base'];row.update(paired_median_of_strata_ns=statistics.median(values),stratum_min_ns=min(values),stratum_max_ns=max(values),strata=len(values));summary.append(row)
 checks=[dict(arm=arm,id=uid,variant=var,matching_cases=n) for (arm,uid,var),n in sorted(validation_counts.items())]
 write('changes-latency.csv',latency);write('changes-differences.csv',differences);write('changes-summary.csv',summary);write('changes-admission.csv',admissions);write('changes-checks.csv',checks);write('changes-clocks.csv',clocks);write('changes-bindings.csv',bindings)
 assert all(p.stat().st_size<=1000000 for p in HERE.glob('*.csv'))
 print('Timing windows',len(all_samples),'compiled loads',len(admissions),'validation records',sum(validation_counts.values()),'unique native cases',len(reference))
 for r in summary:print(r)
if __name__=='__main__':main()
