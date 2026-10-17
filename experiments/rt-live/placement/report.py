#!/usr/bin/env python3
"""Extract bounded real-entry execution evidence; no claims for unobserved paths."""
import csv,gzip,io,json,math,statistics
from pathlib import Path

def report(root,out):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
 def save(name,rows,fields=None):
  rows=list(rows);fields=fields or list(rows[0])
  with(out/(name+'.csv')).open('w')as f:
   c=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 arms=[];checks=[];journals=[];cost=[];released=[];admissions=[];expected={};routing=[]
 for label in ['native-cost','compiled-cost','compiled-observed']:
  d=root/label;s=read(d/'summary.csv.gz')[0];rc=gzip.decompress((d/'demo.rc.gz').read_bytes()).strip()
  assert rc==b'0'and s['errors']=='0',(label,rc,s)
  assert all(gzip.decompress((d/(n+'.gz')).read_bytes()).strip()==b'tsc'for n in ['clock-before','clock-after'])
  arms.append(dict(arm=label,**s))
  for p in sorted(d.glob('*.checks.csv.gz')):
   for r in read(p):
    assert r['pass']=='1',(label,r);checks.append(dict(arm=label,**r))
    if label=='compiled-observed'and r['version']!='-1'and r['case']!='retained':
     k=(int(r['pid']),int(r['version']));expected[k]=expected.get(k,0)+1
  for p in sorted(d.glob('*.journal.csv.gz')):
   for r in read(p):assert int(r['result'])==(-9 if r['operation']=='bad-fd'else 0),(label,r);journals.append(dict(arm=label,**r))
  for p in sorted(d.glob('*.cost.csv.gz')):
   for r in read(p):assert r['pass']=='1',(label,r);cost.append(dict(arm=label,**r))
  for r in read(d/'released.csv.gz'):assert r['released']=='1',(label,r);released.append(dict(arm=label,**r))
  for r in read(d/'admission.csv.gz'):assert r['load_rc']=='0',(label,r);admissions.append(dict(arm=label,**r))
  if label=='compiled-observed':
   actual={(int(r['pid']),int(r['slot'])):int(r['calls'])for r in read(d/'observed.csv.gz')}
   assert actual==expected,(actual,expected)
   routing=[dict(pid=p,version=v,expected=n,actual=actual[p,v])for(p,v),n in sorted(expected.items())]
 # The native oracle applies each proposed policy in userspace before entering
 # original Linux. Native phases retain the original page-down behavior.
 def functional(r):return tuple(r[k]for k in ['group','phase','version','case','length','input','expected','result','errno','pass'])
 native=sorted(functional(r)for r in checks if r['arm']=='native-cost'and r['case']!='retained')
 for label in ['compiled-cost','compiled-observed']:
  assert sorted(functional(r)for r in checks if r['arm']==label and r['case']!='retained')==native,label
 # Compare placement offsets at matching hint offsets and lengths. Distinct
 # group/phase high bits keep ranges separate; all alignments divide 4 MiB.
 behavior={}
 for r in checks:
  if r['arm']=='compiled-observed'and r['case']=='placement':behavior.setdefault(int(r['version']),set()).add(int(r['result'])%0x400000)
 assert behavior[0]!=behavior[1],behavior
 save('arms',arms);save('checks',checks);save('selection',journals);save('admission',admissions);save('released',released);save('routing',routing)
 save('cost-samples',cost)
 groups={}
 for r in cost:groups.setdefault((r['arm'],r['version']),[]).append(int(r['total_ns'])/int(r['calls']))
 stats=[]
 for(arm,v),values in sorted(groups.items()):
  values.sort();stats.append(dict(arm=arm,version=v,batches=len(values),calls=len(values)*4,median_ns=statistics.median(values),p99_ns=values[math.ceil(len(values)*.99)-1],scope='mmap plus munmap plus userspace loop;4-call batch averages'))
 save('costs',stats)
 summary=dict(functional_checks=len(checks),failed=0,expected_compiled_calls=sum(expected.values()),actual_compiled_calls=sum(r['actual']for r in routing),released=len(released),placement_algorithms=2,scope='mmap hint policy;native allocator/state mutations retained')
 save('summary',[summary]);return summary

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(report(a.root,a.out)))
