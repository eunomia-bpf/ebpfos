#!/usr/bin/env python3
"""Extract removable call-span samples and bounded scalar input comparisons."""
import argparse,csv,gzip,io,json,statistics
from collections import defaultdict
from pathlib import Path


def rows(path):
 if not path.exists():return []
 data=path.read_bytes();return list(csv.DictReader(io.StringIO((gzip.decompress(data) if path.suffix=='.gz' else data).decode())))


def write(path,items,fields):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(items)
 if path.stat().st_size>1000000:raise ValueError('extract exceeds 1 MB')


def report(run,out):
 plan=json.loads(gzip.decompress((run/'sample-plan.json.gz').read_bytes()));metadata={r['function']:r for r in plan}
 cells=defaultdict(list);exclusions=[];events=defaultdict(lambda:defaultdict(set));attachments=[];misses=[]
 for arm in ['native','compiled','failure']:
  root=run/arm
  seen=set()
  for row in rows(root/'sampled-spans.csv.gz'):
   key=(arm,row['function'],row['version']);cpu=(*key,row['cpu'])
   if row['ns']:cells[key].append(int(row['ns']))
   if cpu not in seen:
    seen.add(cpu);exclusions.append(dict(arm=arm,**{k:row[k]for k in ['function','version','cpu','entries','total','omitted','unpaired','migrated','switched','entry_lost']}))
  for row in rows(root/'sample-attachments.csv.gz'):attachments.append(dict(arm=arm,**row))
  for row in rows(root/'sample-misses.csv.gz'):misses.append(dict(arm=arm,**row))
  for row in rows(root/'scalar-observations.csv.gz'):
   if row['argument_status']!='0' or row['result_status']!='0':continue
   name=row['function'];args=tuple(int(row['arg'+str(i)])for i in range(min(5,int(row['argc']))));bits=metadata[name]['result_bits'];result=int(row['result'])&((1<<bits)-1) if bits else 0
   events[(arm,name,row['version'])][args].add(result)
 summary=[];diffs=[]
 for name in metadata:
  baseline=cells.get(('native',name,'0'),[])
  for arm in ['native','compiled','failure']:
   for version in (['0'] if arm=='native' else ['1','2']):
    values=sorted(cells.get((arm,name,version),[]));median=statistics.median(values)if values else'';native_median=statistics.median(baseline)if baseline else''
    summary.append(dict(arm=arm,function=name,version=version,samples=len(values),native_samples=len(baseline),median_ns=median,p99_ns=values[min(len(values)-1,int(.99*len(values)))]if values else'',maximum_ns=max(values)if values else'',native_median_ns=native_median,median_delta_ns=median-native_median if values and baseline else'',scope='instrumented unpaired body/callee spans; binding overhead not isolated'))
    if arm!='native':
     native=events.get(('native',name,'0'),{});actual=events.get((arm,name,version),{});common=set(native)&set(actual);comparable=[k for k in common if len(native[k])==1];different=[k for k in comparable if actual[k]!=native[k]]
     diffs.append(dict(arm=arm,function=name,version=version,scalar_eligible=metadata[name]['scalar_differential'],native_inputs=len(native),compiled_inputs=len(actual),common_inputs=len(common),deterministic_native_inputs=len(comparable),mismatching_inputs=len(different),scope='observed equal scalar inputs only; no state/effect proof'))
 write(out/'sampled-costs.csv',summary,list(summary[0]));write(out/'sampled-differentials.csv',diffs,list(diffs[0]));write(out/'sampled-exclusions.csv',exclusions,['arm','function','version','cpu','entries','total','omitted','unpaired','migrated','switched','entry_lost']);write(out/'sampled-attachments.csv',attachments,['arm','function','version','slot','rc']);write(out/'sampled-misses.csv',misses,['arm','program_id','recursion_misses'])
 print(json.dumps(dict(samples=sum(len(v)for v in cells.values()),sampled_functions=sum(bool(cells.get(('compiled',n,'1'),[])or cells.get(('compiled',n,'2'),[]))for n in metadata),mismatching_observed_inputs=sum(r['mismatching_inputs']for r in diffs))),flush=True)


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.run,a.out)
if __name__=='__main__':main()
