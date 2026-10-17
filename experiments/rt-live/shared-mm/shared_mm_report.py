#!/usr/bin/env python3
"""Extract shared-mm outcomes and exact observed version calls, without proof inflation."""
import csv,gzip,io,json,math,statistics
from pathlib import Path

def report(root,out,functional=False):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
 def save(name,rows):
  rows=list(rows)
  with(out/(name+'.csv')).open('w')as f:
   writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 arms=[];checks=[];groups=[];admission=[];released=[];costs=[];routing=[];setup=[];images=[]
 expected={};by_arm={};component=False;refusals=[]
 labels=['native-functional','compiled-functional','compiled-observed-functional']if functional else['native-cost','compiled-cost','compiled-observed']
 for arm in labels:
  d=root/arm;summary=read(d/'summary.csv.gz')[0]
  assert gzip.decompress((d/'demo.rc.gz').read_bytes()).strip()==b'0'and summary['errors']=='0',(arm,summary)
  for name in ['clock-before','clock-after']:assert gzip.decompress((d/(name+'.gz')).read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((root/(arm+'-command.json.gz')).read_bytes()))
  images.append(dict(arm=arm,image_sha256=command['image_sha256'],version=gzip.decompress((d/'version.gz').read_bytes()).decode().strip()))
  arms.append(dict(arm=arm,**summary));rows=read(d/'checks.csv.gz');by_arm[arm]=rows
  for r in rows:assert r['pass']=='1',(arm,r);checks.append(dict(arm=arm,**r))
  leaders=read(d/'groups.csv.gz');assert len(leaders)==2
  for r in leaders:assert r['errors']=='0'and r['wait_status']=='0',(arm,r);groups.append(dict(arm=arm,**r))
  # Leaders have independent process-group identities. Their children inherit
  # only that leader's group, while every peer-created alias read succeeds.
  pgids={g:{r['pgid']for r in rows if r['group']==str(g)}for g in range(2)}
  assert all(len(p)==1 for p in pgids.values())and pgids[0]!=pgids[1],pgids
  assert len([r for r in rows if r['kind']=='7'])==12
  assert len([r for r in rows if r['kind']=='8'])==12
  assert len([r for r in rows if r['kind']=='6'])==12
  admitted=read(d/'admission.csv.gz')
  functions={r.get('function','__x64_sys_mmap')for r in admitted};component|=len(functions)>1
  if admitted:
   assert int(summary['exports'])==len(functions)and len(admitted)==4*len(functions)
   assert all({r.get('function','__x64_sys_mmap')for r in admitted if int(r['version'])==v}==functions for v in range(4))
   assert len({(r['version'],r.get('function','__x64_sys_mmap'))for r in admitted})==len(admitted)
  for r in admitted:assert r['load_rc']=='0',(arm,r);admission.append(dict(arm=arm,**r))
  if len(functions)>1:
   controls=read(d/'view-refusals.csv.gz');assert len(controls)==4
   assert all(r['exports']==str(len(functions))and r['invalid_index']=='1'and r['result']=='-91'for r in controls)
   refusals.extend(dict(arm=arm,**r)for r in controls)
  for r in read(d/'released.csv.gz'):assert r['released']=='1',(arm,r);released.append(dict(arm=arm,**r))
  for r in read(d/'setup.csv.gz'):setup.append(dict(arm=arm,**r))
  if 'observed'not in arm and not functional:
   for r in rows:
    if r['kind']=='12':
     assert int(r['result'])>0,(arm,'invalid elapsed time',r)
     costs.append(dict(arm=arm,group=r['group'],phase=r['phase'],version=r['version'],calls=r['input'],total_ns=r['result'],ns_per_call=int(r['result'])/int(r['input'])))
  if 'observed'in arm:
   slots={(int(r['version']),r.get('function','__x64_sys_mmap')):int(r.get('slot',r['version']))for r in admitted}
   def add(r,name,n):
    if not n or int(r['version'])<0 or name not in functions:return
    key=(int(r['pid']),slots[int(r['version']),name]);expected[key]=expected.get(key,0)+n
   for r in rows:
    n=1 if r['kind']in ['4','5','6','10','13','14','15','17','21']else int(r['input'])if r['kind']=='12'else 0
    add(r,'__x64_sys_mmap',n)
    # Each successful temporary map row includes its unmap. Kind3 precedes
    # successful removal of the previous phase's persistent alias. Competing
    # claim winner/loser each remove one common VMA (kind18/kind17).
    n=1 if r['kind']in ['3','4','6','17','18','21']else int(r['input'])if r['kind']=='12'else 0
    add(r,'__x64_sys_munmap',n)
   actual={(int(r['pid']),int(r['slot'])):int(r['calls'])for r in read(d/'observed.csv.gz')}
   assert actual==expected,(actual,expected)
   lookup={slot:(v,n)for(v,n),slot in slots.items()}
   if component:routing=[dict(pid=p,version=lookup[slot][0],function=lookup[slot][1],slot=slot,expected=n,actual=actual[p,slot])for(p,slot),n in sorted(expected.items())]
   else:routing=[dict(pid=p,version=lookup[slot][0],expected=n,actual=actual[p,slot])for(p,slot),n in sorted(expected.items())]
 def normalize(rows):
  # Dynamic process/fd/graph IDs and elapsed cost are not differential values.
  return sorted(tuple(r[k]for k in ['group','phase','version','kind','input','expected','result','pass'])for r in rows if r['kind']not in ['11','12','15','17','18'])
 baseline=normalize(by_arm[labels[0]])
 for arm in labels[1:]:assert normalize(by_arm[arm])==baseline,arm
 # For each identical hint/length fixture, policy addresses must actually differ.
 pair={}
 for r in by_arm[labels[2]]:
  if r['kind']=='4'and r['phase']=='2':pair.setdefault(int(r['version']),[]).append(int(r['result'])%0x80000)
 assert pair[2]!=pair[3],pair
 statistics_rows=[]
 for arm in []if functional else['native-cost','compiled-cost']:
  for v in [-1,0,1,2,3]:
   values=sorted(r['ns_per_call']for r in costs if r['arm']==arm and int(r['version'])==v)
   statistics_rows.append(dict(arm=arm,version=v,batches=len(values),calls=len(values)*16,median_ns=statistics.median(values),max_ns=max(values),scope='16-call mmap+munmap+userspace-loop average;not isolated binding cost'))
 summary=dict(checks=len(checks),failed=0,process_groups=2,shared_mm=1,versions=4,peer_vma_reads=36,peer_vma_split_restore=36,fork_calls=36,transfers=3,expected_compiled_calls=sum(expected.values()),actual_compiled_calls=sum(r['actual']for r in routing),graphs_released=len(released))
 conflicts=[]
 for arm,rows in by_arm.items():
  # Historical shared-mm receipts predate these controls. They retain their
  # original checks, without invented conflict rounds or failing a new shape.
  if not any(r['kind']=='15'for r in rows):continue
  for phase in range(6):
   phase_rows=[r for r in rows if int(r['phase'])==phase]
   claims=[r for r in phase_rows if r['kind']=='15']
   assert len(claims)==2
   address=int(claims[0]['input']);assert all(int(r['input'])==address for r in claims)
   assert sorted(int(r['result'])for r in claims)==[-17,address]
   assert len([r for r in phase_rows if r['kind']=='17'and r['result']=='-12'])==1
   assert len([r for r in phase_rows if r['kind']=='18'and r['result']=='0'])==1
   assert len([r for r in phase_rows if r['kind']=='13'and r['result']=='-22'])==2
   assert len([r for r in phase_rows if r['kind']=='14'and r['result']=='-17'])==2
   conflicts.append(dict(arm=arm,phase=phase,exact_alignment_refusals=2,peer_collision_refusals=2,simultaneous_claims=2,winners=1,losers=1,cross_version_removals=2,remaps=1,passed=1))
 if component:
  summary.update(exports_per_view=len(functions),partial_view_refusals=len(refusals),post_refusal_checks=sum(r['kind']=='21'for r in checks),admitted_bodies=len(admission),new_timing_samples=0 if functional else len(costs))
  for name in sorted(functions):summary['observed_'+name]=sum(r['actual']for r in routing if r['function']==name)
 if conflicts:summary.update(conflict_rounds=len(conflicts),exact_alignment_refusals=len(conflicts)*2,peer_collision_refusals=len(conflicts)*2,simultaneous_claims=len(conflicts)*2,cross_version_removals=len(conflicts)*2,remaps=len(conflicts),new_timing_samples=0 if functional else len(costs))
 for name,rows in [('arms',arms),('checks',checks),('groups',groups),('admission',admission),('released',released),('routing',routing),('setup',setup),('images',images),('cost-samples',costs),('costs',statistics_rows),('conflicts',conflicts),('view-refusals',refusals),('summary',[summary])]:
  if rows:save(name,rows)
 return summary
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('--functional',action='store_true');a=p.parse_args();print(json.dumps(report(a.root,a.out,functional=a.functional)))
