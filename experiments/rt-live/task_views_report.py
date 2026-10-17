#!/usr/bin/env python3
"""Extract actual task-entry routing, lifetime and sampled syscall observations."""
import argparse,csv,gzip,io,json,statistics
from collections import Counter,defaultdict
from pathlib import Path
NAMES=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_mmap']

def rows(path):
 return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))if path.exists()else[]
def write(path,items,fields=None):
 with path.open('w',newline='')as f:
  c=csv.DictWriter(f,fieldnames=fields or list(items[0]),lineterminator='\n');c.writeheader();c.writerows(items)
 if path.stat().st_size>1000000:raise ValueError('extract exceeds 1 MB')
def version(arm,group,phase):
 if not arm.startswith('compiled')or phase==0:return 'native'
 if phase==1:return str(group)
 if phase==2:return 'native'if group==0 else'1'
 return str(1-group)
def report(run,out):
 out.mkdir(parents=True,exist_ok=True);arms=[];checks=[];selection=[];admission=[];publications=[];release=[];costs=defaultdict(list);routes=[];functional=[];timing=[];route_summary=[]
 for arm in ['original-cost','native-cost','compiled-cost','native-observed','compiled-observed']:
  root=run/arm;summary=rows(root/'summary.csv.gz');assert len(summary)==1 and summary[0]['errors']=='0',arm
  assert gzip.decompress((root/'demo.rc.gz').read_bytes()).strip()==b'0'
  arms.append(dict(arm=arm,**summary[0]));expected=Counter();seenchecks=[];seentimes=[]
  for p in sorted(root.glob('*.checks.csv.gz')):
   for x in rows(p):
    assert x['pass']=='1',(arm,x);group=int(x['group']);phase=int(x['phase']);v=version(arm,group,phase)
    checks.append(dict(arm=arm,version=v,**x));seenchecks.append(x)
    if v!='native':
     slots=[0,1]if x['kind']=='policy'else[2]
     for slot in slots:expected[(int(x['pid']),int(v)*3+slot)]+=1
  for p in sorted(root.glob('*.cost.csv.gz')):
   for x in rows(p):
    assert x['pass']=='1';v=version(arm,int(x['group']),int(x['phase']));f=NAMES[int(x['function'])];costs[(arm,v,f)].append(int(x['total_ns'])/int(x['calls']));seentimes.append(x)
  for group in [0,1]:
   for x in rows(root/f'group{group}.journal.csv.gz'):
    selection.append(dict(arm=arm,**x))
    if arm!='original-cost':assert int(x['result'])==(-9 if x['operation']=='bad-fd'else-22 if x['operation']=='wrong-file'else 0)
  for x in rows(root/'admission.csv.gz'):assert x['load_rc']=='0';admission.append(dict(arm=arm,**x))
  for x in rows(root/'publication.csv.gz'):
   assert int(x['result'])==(-91 if x['operation']=='incomplete'else-76 if x['operation']=='duplicate'else int(x['result']))
   if x['operation']=='open':assert int(x['result'])>=0
   publications.append(dict(arm=arm,**x))
  for x in rows(root/'released.csv.gz'):assert x['released']=='1';release.append(dict(arm=arm,**x))
  if arm.endswith('observed'):
   actual=Counter({(int(x['pid']),int(x['slot'])):int(x['calls'])for x in rows(root/'observed.csv.gz')})
   route_summary.append(dict(arm=arm,expected_calls=sum(expected.values()),actual_calls=sum(actual.values()),pid_slots=len(expected.keys()|actual.keys()),matched=expected==actual))
   for key in sorted(expected.keys()|actual.keys()):
    routes.append(dict(arm=arm,pid=key[0],version=key[1]//3,function=NAMES[key[1]%3],expected_calls=expected[key],actual_calls=actual[key],matched=expected[key]==actual[key]));assert expected[key]==actual[key],(arm,key,expected[key],actual[key])
  for kind in ['policy','mmap']:
   selected=[x for x in seenchecks if x['kind']==kind];functional.append(dict(arm=arm,kind=kind,cases=len(selected),failed=sum(x['pass']!='1'for x in selected)))
  timing.append(dict(arm=arm,batches=len(seentimes),calls=sum(int(x['calls'])for x in seentimes),probes_attached=arm.endswith('observed')))
 distribution=[]
 for (arm,v,f),values in sorted(costs.items()):
  values.sort();native=costs['original-cost','native',f];median=statistics.median(values);baseline=statistics.median(native)
  distribution.append(dict(arm=arm,version=v,function=f,batches=len(values),calls=len(values)*16,median_ns=median,p99_ns=values[min(len(values)-1,int(len(values)*.99))],original_median_ns=baseline,median_delta_ns=median-baseline,scope='16-call real syscall batches; libc/check/loop/entry costs included; no body probe; serial guest boots; shared host'))
 for name,data in [('arms',arms),('functional',functional),('selection',selection),('admission',admission),('publication',publications),('released',release),('routing',routes),('routing-summary',route_summary),('costs',distribution),('timing-scope',timing),('checks',checks)]:
  write(out/(name+'.csv'),data)
 print(json.dumps(dict(guests=len(arms),checks=len(checks),failed=0,routing_comparisons=len(routes),observed_compiled_calls=sum(x['actual_calls']for x in routes),graphs_released=len(release),timing_batches=sum(x['batches']for x in timing))))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.run,a.out)
