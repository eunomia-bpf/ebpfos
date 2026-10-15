#!/usr/bin/env python3
"""Extract paired per-trial differences; retain native controls and tails."""
from pathlib import Path
import argparse,collections,csv,gzip,io,math,re,statistics
from report import write,read,HERE
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.out.resolve();runs=sorted(root.glob('*-paired'));assert len(runs)==1;path=runs[0]/'paired';assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0'
 for n in ['clock-before','clock-after']:assert gzip.decompress((path/(n+'.gz')).read_bytes()).strip()==b'tsc'
 ads=read(path/'admissions.csv.gz');assert len(ads)==6 and all(r['writer_rows']=='842' and r['verified']=='15517' and r['result']=='0' for r in ads)
 originals={r['function'] for r in csv.DictReader((HERE.parent/'sched-linked-body-cost/inventory.csv').open())}
 for copy in range(3):
  for form in range(2):
   log=gzip.decompress((path/(str(copy)+'-'+str(form)+'.verifier.gz')).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));assert originals<=safe
 rows=read(path/'samples.csv.gz');assert len(rows)==18048;data={};groups=collections.defaultdict(list);oracle={}
 for r in rows:
  assert r['byte_match']=='1';key=(r['copy'],r['function'],r['input'],r['repetitions'],r['trial'],r['direct']);assert (key,r['form']) not in data;ns=int(r['ticks'])*1e6/int(r['tsc_khz'])/int(r['repetitions']);data[key,r['form']]=ns;groups[r['copy'],r['form'],r['function'],r['input'],r['repetitions'],r['direct']].append(ns)
  okey=(r['function'],r['input'],r['repetitions']);value=int(r['result']);assert okey not in oracle or oracle[okey]==value;oracle[okey]=value
 latency=[]
 for key,v in sorted(groups.items()):
  copy,form,name,input,reps,direct=key;v=sorted(v);latency.append(dict(copy=copy,form=form,function=name,input=input,repetitions=reps,direct=direct,windows=len(v),median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],minimum_ns=v[0],maximum_ns=v[-1]))
 differences=collections.defaultdict(list)
 for key in {key[0] for key in data}:differences[key[0],key[1],key[2],key[3],key[5]].append(data[key,'0']-data[key,'1'])
 paired=[]
 for key,v in sorted(differences.items()):
  copy,name,input,reps,direct=key;v=sorted(v);paired.append(dict(copy=copy,function=name,input=input,repetitions=reps,direct=direct,pairs=len(v),median_saved_ns=statistics.median(v),minimum_saved_ns=v[0],maximum_saved_ns=v[-1]))
 lookup={(r['copy'],r['form'],r['function'],r['input'],r['repetitions'],r['direct']):r for r in latency};summary=[]
 for name in sorted({r['function'] for r in rows}):
  for input in map(str,range(4)):
   for reps in ['1','32']:
    r=dict(function=name,input=input,repetitions=reps,changed=int(name in ['housekeeping_enabled','sched_clock_stable']))
    for form,label in [('0','baseline'),('1','views')]:
     copies=[lookup[str(c),form,name,input,reps,'0'] for c in range(3)];native=[lookup[str(c),form,name,input,reps,'1'] for c in range(3)];r[label+'_median_ns']=statistics.median(c['median_ns'] for c in copies);r[label+'_p99_ns']=statistics.median(c['p99_ns'] for c in copies);r[label+'_native_median_ns']=statistics.median(c['median_ns'] for c in native)
    copies=[r for r in paired if r['function']==name and r['input']==input and r['repetitions']==reps and r['direct']=='0'];r['paired_median_saved_ns']=statistics.median(c['median_saved_ns'] for c in copies);r['copy_saved_min_ns']=min(c['median_saved_ns'] for c in copies);r['copy_saved_max_ns']=max(c['median_saved_ns'] for c in copies);summary.append(r)
 for name,rs in [('paired-admissions.csv',ads),('paired-latency.csv',latency),('paired-differences.csv',paired),('paired-summary.csv',summary),('paired-counts.csv',[dict(measure=k,value=v) for k,v in dict(full_object_admissions=6,originals_checked_per_load=135,matching_windows=len(rows),timed_source_calls=sum(int(r['repetitions']) for r in rows),original_entries_switched=0,clock='tsc').items()])]:write(name,rs)
 print('Paired windows',len(rows),'source calls',sum(int(r['repetitions']) for r in rows))
 for r in summary:
  if r['repetitions']=='32' and r['input']=='0':print(r)
if __name__=='__main__':main()
