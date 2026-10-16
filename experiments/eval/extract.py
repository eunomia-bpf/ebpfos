#!/usr/bin/env python3
"""Extract bounded evaluation tables from retained KVM output; no simulated results."""
import argparse,csv,gzip,json,math,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
ARMS=['native-plain','compiled-plain','native-observed','compiled-observed']
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(path):return list(csv.DictReader(read(path).splitlines()))
def quantile(xs,p):return sorted(xs)[max(0,math.ceil(len(xs)*p)-1)] if xs else ''
def med(xs):return statistics.median(xs)if xs else ''
def write(directory,name,rows,fields=None):
 directory.mkdir(parents=True,exist_ok=True)
 with (directory/name).open('w',newline='') as out:
  w=csv.DictWriter(out,fieldnames=fields or list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
 if (directory/name).stat().st_size>1000000:raise ValueError('extract exceeds 1MB')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();raw=a.raw;out=a.out
 functions=defaultdict(dict);costs=defaultdict(list);observations=[];work=defaultdict(list);switches=[];safety=[];disruption=[];identities=[];outputs=defaultdict(list)
 for arm in ARMS:
  root=raw/arm
  summary=json.loads(read(root/'summary.json.gz'));assert summary['errors']==0,(arm,summary)
  assert int(read(root/'controller.rc.gz'))==0
  assert read(root/'clock-before.gz').strip()==read(root/'clock-after.gz').strip()=='tsc'
  for row in table(root/'coverage.csv.gz'):functions[row['function']][arm]=row
  for row in table(root/'spans.csv.gz'):
   key=(arm,row['function'],row['version']);
   if row['ns']:costs[key].append(int(row['ns']))
   if row['sample']in ['0','']:
    observations.append(dict(arm=arm,**{k:row[k]for k in ['function','version','cpu','entries','total','omitted','unpaired','migrated','switched','entry_lost']}))
  for row in table(root/'workloads.csv.gz'):
   assert row['rc']=='0';work[(arm,row['version'],row['workload'])].append(int(row['duration_ns']))
   outputs[row['workload']].append((arm,read(root/('work-'+row['sequence']+'-'+row['workload']+'.log.gz'))))
  request_rows=table(root/'switch.csv.gz')
  for row in request_rows:switches.append(dict(arm=arm,**row))
  for row in table(root/'checks.csv.gz'):
   assert row['passed']=='1',(arm,row)
   if not row['check'].startswith(('observer-','read-native')):safety.append(dict(arm=arm,**row))
  patch_rows=table(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in patch_rows)
  safety.append(dict(arm=arm,check='entry-byte-observations',result=sum(r['matched']=='1'for r in patch_rows),expected=len(patch_rows),passed=1))
  for row in table(root/'observer-misses.csv.gz'):
   safety.append(dict(arm=arm,check='observer-recursion-misses-'+row['program_id'],result=row['recursion_misses'],expected='reported',passed=''))
  windows=[(int(r['begin_ns']),int(r['end_ns']))for r in request_rows if r['step'].startswith('loaded-switch-')]
  hb=table(root/'heartbeat.csv.gz');groups=defaultdict(list)
  for row in hb:
   begin=int(row['actual_ns'])-int(row['gap_ns']);end=int(row['actual_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows)
   groups['overlaps-switch'if overlap else'outside-switch'].append(row)
  for category,rows in groups.items():
   gaps=[int(r['gap_ns'])for r in rows];late=[int(r['lateness_ns'])for r in rows]
   disruption.append(dict(arm=arm,window=category,samples=len(rows),gap_median_ns=med(gaps),gap_p99_ns=quantile(gaps,.99),gap_max_ns=max(gaps),lateness_p99_ns=quantile(late,.99)))
  completed=read(root/'concurrent-workload.log.gz').count('EV_BLOCK_OK ')
  safety.append(dict(arm=arm,check='complete-concurrent-busybox-blocks',result=completed,expected='reported',passed=''))
  command=json.loads(read(raw/(arm+'-command.json.gz')))
  identities.append(dict(arm=arm,image_sha256=command['image_sha256'],guest_version=read(root/'version.gz').strip(),clock='tsc',vcpus=4,memory_mib=2048,subprogram_cap_from_prior_RT=2048,upstream_subprogram_cap=256))
 for job,cases in outputs.items():
  baseline=next(body for arm,body in cases if arm=='native-plain')
  assert all(body==baseline for arm,body in cases),(job,'output differs')
  safety.append(dict(arm='all-four',check='fixed-output-'+job,result=len(cases),expected=len(cases),passed=1))
 write(out/'coverage','identity.csv',identities)
 coverage=[]
 for name,rows in sorted(functions.items()):
  row=rows['compiled-plain'];obs=[r for r in observations if r['function']==name and r['arm']=='compiled-observed']
  coverage.append(dict(module=row['module'],function=name,installed=int(row['installed']),observed_selection=rows['compiled-observed']['observed_selection'],compiled_entries=sum(int(r['entries'])for r in obs),compiled_completed_spans=sum(int(r['total'])for r in obs),observed_any=int(any(int(r['entries'])for r in obs))))
 write(out/'coverage','functions.csv',coverage)
 modules=[]
 for module in sorted({r['module']for r in coverage}):
  rows=[r for r in coverage if r['module']==module];modules.append(dict(module=module,source_functions=827 if module=='kernel/sched'else'',installed=sum(r['installed']for r in rows),observation_selected=sum(r['observed_selection']=='1'for r in rows),observed_any=sum(r['observed_any']for r in rows)))
 write(out/'coverage','modules.csv',modules)
 costrows=[]
 for (arm,name,version),xs in sorted(costs.items()):
  baseline=costs.get(('native-observed',name,'0'),[])
  costrows.append(dict(arm=arm,function=name,version=version,samples=len(xs),median_ns=med(xs),p99_ns=quantile(xs,.99),max_ns=max(xs),native_samples=len(baseline),native_median_ns=med(baseline),median_minus_native_ns=med(xs)-med(baseline)if baseline else''))
 write(out/'overhead','per-call.csv',costrows)
 write(out/'overhead','sampling.csv',observations)
 workrows=[]
 for (arm,v,job),xs in sorted(work.items()):
  baseline=work.get(('native-plain'if arm.endswith('plain')else'native-observed','0',job),[])
  workrows.append(dict(arm=arm,version=v,workload=job,samples=len(xs),median_ns=med(xs),minimum_ns=min(xs),maximum_ns=max(xs),native_median_ns=med(baseline),ratio_to_native=med(xs)/med(baseline)if baseline else''))
 write(out/'overhead','workloads.csv',workrows)
 write(out/'switching','requests.csv',switches)
 write(out/'switching','disruption.csv',disruption)
 loadrows=[]
 for arm in ['compiled-plain','compiled-observed']:
  groups=defaultdict(list)
  for r in table(raw/arm/'loads.csv.gz'):assert r['rc']=='0';groups[r['version']].append(int(r['duration_ns']))
  for version,xs in groups.items():loadrows.append(dict(arm=arm,version=version,loads=len(xs),median_ns=med(xs),p99_ns=quantile(xs,.99),total_ns=sum(xs)))
 write(out/'switching','loads.csv',loadrows)
 write(out/'safety','checks.csv',safety)
 changed=json.loads(read(raw/'changed-versions.json.gz'));use=[];code=[]
 for row in changed:
  name=row['function'];one=costs.get(('compiled-observed',name,'1'),[]);two=costs.get(('compiled-observed',name,'2'),[])
  use.append(dict(function=name,old_object=row['object'],new_object=row['next_object'],live_versions_switched=2,old_samples=len(one),new_samples=len(two),old_median_ns=med(one),new_median_ns=med(two),new_minus_old_ns=med(two)-med(one)if one and two else'',causal_speedup_established=0))
  for arm in ['compiled-plain','compiled-observed']:
   old=next(r for r in table(raw/arm/(name+'-first.exports.csv.gz'))if r['function']==name)
   new=next(r for r in table(raw/arm/(name+'-second.exports.csv.gz'))if r['function']==name)
   code.append(dict(arm=arm,function=name,old_root_jit_bytes=old['jit_bytes'],new_root_jit_bytes=new['jit_bytes'],change_bytes=int(new['jit_bytes'])-int(old['jit_bytes'])))
 write(out/'usefulness','versions.csv',use)
 write(out/'usefulness','code.csv',code)
 print(json.dumps(dict(functions=len(coverage),scheduler_installed=next(r['installed']for r in modules if r['module']=='kernel/sched'),observed=sum(r['observed_any']for r in coverage),call_samples=sum(map(len,costs.values())),workload_samples=sum(map(len,work.values())),distinct_versions=len(use))),flush=True)
if __name__=='__main__':main()
