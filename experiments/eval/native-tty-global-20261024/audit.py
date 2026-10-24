#!/usr/bin/env python3
"""Read raw global-version evidence independently of the report generator."""
import argparse,csv,gzip,io,json,math,random,statistics
from pathlib import Path

def obj(p):return json.loads(gzip.decompress(p.read_bytes()))
def data(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def audit(report):
 rows=list(csv.DictReader(report.open()));totals=dict(KVM_attempts=0,ioctl_pairs=0,case_rows=0,worker_jobs=0,native_switches=0,livepatch_switches=0);images=[]
 for row in rows:
  kind=row['kind'];path=Path(row['source'])
  if kind=='fix':assert row['value']==obj(path)[row['metric']]
  elif kind=='build':assert row['value']==str(obj(path/'build-exit.json.gz')['returncode'])and row['elapsed_ns']==str(obj(path/'build-exit.json.gz')['elapsed_ns'])
  elif kind=='runner':assert row['value']==str(obj(path/'runner-exit.json.gz')['returncode'])and row['elapsed_ns']==str(obj(path/'runner-exit.json.gz')['elapsed_ns'])
  elif kind=='guest':
   raw=obj(path);assert '-enable-kvm'in raw['argv']and row['value']==raw['image_sha256'];images.append(row['value']);totals['KVM_attempts']+=1
  elif kind in ['case','job','switch']:
   actual=data(path)
   if kind=='case':actual=[x for x in actual if x['pid']==row['pid']and x['requested_output']==row['requested_output']and x['input_flag']==row['input_flag']]
   elif kind=='switch'and row['backend']=='native':actual=[x for x in actual if x['operation']==row['operation']]
   assert len(actual)==1
   for name,value in actual[0].items():assert row[name]==value,(kind,name)
   if kind=='case':
    assert row['syscall_errors']=='0'and row['pid']==row['pgrp'];totals['case_rows']+=1;totals['ioctl_pairs']+=int(row['repeats'])
    if not row['phase'].startswith('before-'):assert row['mismatches']=='0'
   elif kind=='job':assert row['wait_status']=='0';totals['worker_jobs']+=1
   else:
    totals[row['backend']+'_switches']+=1
    assert row['result']=='0'if row['backend']=='native'else row['errno']=='0'
  elif kind=='paired_cycle':
   field='cpu_ns'if row['metric'].startswith('child_CPU')else'wall_ns';other='linked'if row['backend']=='native'else'livepatch';phase=row['phase'];native=sum(int(data(path/(phase+'-native-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);changed=sum(int(data(path/(phase+'-'+other+'-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);assert row['original']==str(native)and row['changed']==str(changed)and math.isclose(float(row['value']),changed/native,rel_tol=1e-10)
 assert len(set(images))==1
 for row in [x for x in rows if x['kind']=='summary']:
  metric=row['metric'].removesuffix('_median').removesuffix('_low').removesuffix('_high');values=[float(x['value'])for x in rows if x['kind']=='paired_cycle'and x['backend']==row['backend']and x['run']==row['run']and x['metric']==metric];assert len(values)==8
  rng=random.Random(0x574B474C4F42);samples=[]
  for _ in range(20000):
   ordered=sorted(values[int(rng.random()*8)]for _ in range(8));samples.append((ordered[3]+ordered[4])/2)
  samples.sort();wanted=statistics.median(values)if row['metric'].endswith('_median')else samples[499 if row['metric'].endswith('_low')else 19499];assert math.isclose(float(row['value']),wanted,rel_tol=1e-10)
 for metric,value in totals.items():assert [x['value']for x in rows if x['kind']=='scope'and x['metric']==metric]==[str(value)]
 for metric in ['per_process_versions_installed','new_function_prices','new_agent_decisions','new_credit_ns']:assert [x['value']for x in rows if x['kind']=='scope'and x['metric']==metric]==['0']
 assert report.stat().st_size<=1_000_000
 print(totals)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();audit(a.report)
