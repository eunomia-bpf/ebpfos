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


def report(run,out,quiet=False):
 plan=json.loads(gzip.decompress((run/'sample-plan.json.gz').read_bytes()));metadata={r['function']:r for r in plan}
 cells=defaultdict(list);exclusions=[];events=defaultdict(lambda:defaultdict(set));attachments=[];misses=[];entry_counts=[]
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
  for row in rows(root/'call-counts.csv.gz'):entry_counts.append(dict(arm=arm,**row))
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
 write(out/'sampled-costs.csv',summary,['arm','function','version','samples','native_samples','median_ns','p99_ns','maximum_ns','native_median_ns','median_delta_ns','scope']);write(out/'sampled-differentials.csv',diffs,['arm','function','version','scalar_eligible','native_inputs','compiled_inputs','common_inputs','deterministic_native_inputs','mismatching_inputs','scope']);write(out/'sampled-exclusions.csv',exclusions,['arm','function','version','cpu','entries','total','omitted','unpaired','migrated','switched','entry_lost']);write(out/'sampled-attachments.csv',attachments,['arm','function','version','slot','rc']);write(out/'sampled-misses.csv',misses,['arm','program_id','recursion_misses'])
 if entry_counts:write(out/'sampled-entry-counts.csv',entry_counts,['arm','function','version','cpu','calls'])
 # Join actual observations into the per-function report. Unsampled entries
 # keep an explicit unknown; a bounded scalar match is never an effect proof.
 function_file=out/'functions.csv'
 if function_file.exists():
  functions=rows(function_file)
  for part in rows(out/'functions-parts.csv'):
   if part['file']!=function_file.name:functions+=rows(out/part['file'])
  costs={(r['function'],r['version']):r for r in summary if r['arm']=='compiled'and r['samples']};observed=defaultdict(int)
  counted=set()
  for r in entry_counts:
   if r['arm']=='compiled':observed[r['function']]+=int(r['calls']);counted.add(r['function'])
  for r in exclusions:
   if r['arm']=='compiled'and r['function']not in counted:observed[r['function']]+=int(r['entries'])
  for row in functions:
   name=row['function'];checks=[r for r in diffs if r['arm']=='compiled'and r['function']==name]
   matched=sum(r['deterministic_native_inputs']for r in checks);mismatches=sum(r['mismatching_inputs']for r in checks)
   row['per_function_differential']='failed_observed_scalar'if mismatches else'passed_observed_scalar'if matched else'not measured'
   row['observed_scalar_input_comparisons']=matched
   if name in observed:row['execution_hits']=observed[name]
   version=str(row.get('jit_version','1'));cost=costs.get((name,version))
   if cost is None:cost=next((costs[name,v]for v in ['2','1']if(name,v)in costs),None)
   row['per_call_median_ns']=cost['median_ns']if cost else'';row['per_call_tail_ns']=cost['p99_ns']if cost else''
   row['sampled_program_copy']=cost['version']if cost else''
   row['per_call_scope']='instrumented unpaired body/callee span; binding overhead not isolated'if cost else'not measured'
  from ondemand_collect import write as bounded_write
  bounded_write(function_file,functions)
 result=dict(samples=sum(len(v)for v in cells.values()),sampled_functions=sum(bool(cells.get(('compiled',n,'1'),[])or cells.get(('compiled',n,'2'),[]))for n in metadata),mismatching_observed_inputs=sum(r['mismatching_inputs']for r in diffs))
 if entry_counts:result['compiled_entry_count_calls']=sum(int(r['calls'])for r in entry_counts if r['arm']=='compiled')
 if not quiet:print(json.dumps(result),flush=True)
 return result


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.run,a.out)
if __name__=='__main__':main()
