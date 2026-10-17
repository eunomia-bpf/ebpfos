#!/usr/bin/env python3
"""Read actual task-code leases separately from producer/probe references."""
import argparse,csv,gzip,io,json
from pathlib import Path

def report(root,out):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 tables={k:[]for k in ['checks','groups','admission','leases','routing','images','summary']}
 def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
 baseline=None
 for arm in ['native-leases','compiled-leases','compiled-observed-leases']:
  d=root/arm
  assert gzip.decompress((d/'demo.rc.gz').read_bytes()).strip()==b'0',arm
  summary=read(d/'summary.csv.gz')[0];assert summary['errors']=='0'and summary['new_timing_samples']=='0',summary
  for n in ['clock-before','clock-after']:assert gzip.decompress((d/(n+'.gz')).read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((root/(arm+'-command.json.gz')).read_bytes()))
  tables['images'].append(dict(arm=arm,image_sha256=command['image_sha256'],version=gzip.decompress((d/'version.gz').read_bytes()).decode().strip()))
  rows=read(d/'checks.csv.gz');assert len(rows)==15,(arm,len(rows))
  assert all(r['pass']=='1'for r in rows),rows
  groups=read(d/'groups.csv.gz');assert len(groups)==3 and all(r['wait_status']=='0'for r in groups),groups
  by_role={r['role']:r['pid']for r in groups};pgids={g:{r['pgid']for r in rows if r['group']==str(g)}for g in range(2)}
  assert all(len(v)==1 for v in pgids.values())and pgids[0]!=pgids[1]
  assert [r['pid']for r in rows if r['kind']=='6']==[by_role['fork_descendant']]
  assert len([r for r in rows if r['kind']=='20'])==2
  norm=sorted(tuple(r[k]for k in ['group','phase','version','kind','input','expected','result','pass'])for r in rows)
  if baseline is None:baseline=norm
  else:assert norm==baseline,arm
  for r in rows:tables['checks'].append(dict(arm=arm,**r))
  for r in groups:tables['groups'].append(dict(arm=arm,**r))
  admitted=read(d/'admission.csv.gz');leases=read(d/'leases.csv.gz')
  if arm!='native-leases':
   assert len(admitted)==4 and all(r['load_rc']=='0'for r in admitted)
   assert len(leases)==9 and all(r['pass']=='1'and r['actual_alive']==r['expected_alive']for r in leases)
  else:assert not admitted and not leases
  for r in admitted:tables['admission'].append(dict(arm=arm,**r))
  for r in leases:
   tables['leases'].append(dict(arm=arm,**r,scope='target observer detached before disappearance check;presence without observer is established in compiled-leases'))
  observed=read(d/'observed.csv.gz')
  if 'observed'in arm:
   expected={}
   for r in rows:
    if r['kind']in ['4','6']:
     key=(r['pid'],r['version']);expected[key]=expected.get(key,0)+1
   actual={(r['pid'],r['slot']):int(r['calls'])for r in observed}
   assert actual==expected and sum(actual.values())==4,(actual,expected)
   for (pid,v),n in sorted(expected.items()):tables['routing'].append(dict(pid=pid,version=v,expected=n,actual=actual[pid,v]))
  else:assert not observed
  tables['summary'].append(dict(arm=arm,checks=len(rows),failures=0,process_groups=2,fork_descendants=1,shared_mm=1,producer_views_closed=4 if admitted else 0,admitted_versions=len(admitted),lease_checks=len(leases),peer_vma_after_creator_and_child_exit=1,individual_mmap_observations=sum(int(r['calls'])for r in observed),new_timing_samples=0))
 for n,rows in tables.items():
  with(out/(n+'.csv')).open('w')as f:
   c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(n+'.csv')).stat().st_size<=1000000
 return dict(checks=sum(int(r['checks'])for r in tables['summary']),lease_checks=len(tables['leases']),actual_compiled_calls=4,failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(report(a.root,a.out)))
