#!/usr/bin/env python3
"""Read actual task-code leases separately from producer/probe references."""
import argparse,csv,gzip,io,json
from pathlib import Path

def report(root,out,component=False,exec_mode=False):
 assert not exec_mode or component
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 tables={k:[]for k in ['checks','groups','admission','leases','routing','images','summary']}
 def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
 baseline=None;exports=2 if component else 1
 suffix='exec-component'if exec_mode else'component'if component else'leases'
 for arm in ['native-'+suffix,'compiled-'+suffix,'compiled-observed-'+suffix]:
  d=root/arm
  assert gzip.decompress((d/'demo.rc.gz').read_bytes()).strip()==b'0',arm
  summary=read(d/'summary.csv.gz')[0];assert summary['errors']=='0'and summary['new_timing_samples']=='0',summary
  for n in ['clock-before','clock-after']:assert gzip.decompress((d/(n+'.gz')).read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((root/(arm+'-command.json.gz')).read_bytes()))
  tables['images'].append(dict(arm=arm,image_sha256=command['image_sha256'],version=gzip.decompress((d/'version.gz').read_bytes()).decode().strip()))
  rows=read(d/'checks.csv.gz');assert len(rows)==(17 if exec_mode else 15),(arm,len(rows))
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
  if not arm.startswith('native-'):
   assert len(admitted)==4*exports and all(r['load_rc']=='0'for r in admitted)
   assert len(leases)==(11 if exec_mode else 9)*exports and all(r['pass']=='1'and r['actual_alive']==r['expected_alive']for r in leases)
  else:assert not admitted and not leases
  for r in admitted:tables['admission'].append(dict(arm=arm,**r))
  for r in leases:
   tables['leases'].append(dict(arm=arm,**r,scope='target observer detached before disappearance check;presence without observer is established in '+('compiled-exec-component'if exec_mode else'compiled-component'if component else'compiled-leases')))
  observed=read(d/'observed.csv.gz')
  if 'observed'in arm:
   expected={};slots={(int(r['version']),r.get('function','__x64_sys_mmap')):int(r.get('slot',r['version']))for r in admitted}
   def add(r,name):
    key=(r['pid'],str(slots[int(r['version']),name]));expected[key]=expected.get(key,0)+1
   for r in rows:
    if r['kind']in ['4','6','25']:
     add(r,'__x64_sys_mmap')
    # The fork and later survivor temporary mapping rows include their
    # successful unmap; kind19 records each released persistent alias.
    if component and(r['kind']in ['6','19']or(r['kind']=='4'and r['phase']=='2')):add(r,'__x64_sys_munmap')
   actual={(r['pid'],r['slot']):int(r['calls'])for r in observed}
   assert actual==expected and sum(actual.values())==4*exports+int(exec_mode),(actual,expected)
   lookup={slot:(v,n)for(v,n),slot in slots.items()}
   if component:
    for (pid,slot),n in sorted(expected.items()):
     v,name=lookup[int(slot)];tables['routing'].append(dict(pid=pid,version=v,function=name,slot=slot,expected=n,actual=actual[pid,slot]))
   else:
    for (pid,slot),n in sorted(expected.items()):tables['routing'].append(dict(pid=pid,version=str(lookup[int(slot)][0]),expected=n,actual=actual[pid,slot]))
  else:assert not observed
  if exec_mode:
   executed=read(d/'exec.csv.gz');assert len(executed)==1
   assert executed[0]['pid']==by_role['fork_descendant']and executed[0]['actual']==executed[0]['expected']=='/exec-worker'and executed[0]['pass']=='1'
   assert executed[0]['state']=='S'and executed[0]['syscall']=='0'and executed[0]['descriptor']=='241'and executed[0]['blocked_read']=='1'
   assert len([r for r in rows if r['kind']=='23'and r['result']=='7'and r['pass']=='1'])==1
   assert all(r['version']=='3'for r in rows if r['group']=='0')
   assert all(r['version']=='2'for r in rows if r['group']=='1'and int(r['phase'])<3)
   tables.setdefault('exec',[]).extend(dict(arm=arm,**r)for r in executed)
  item=dict(arm=arm,checks=len(rows),failures=0,process_groups=2,fork_descendants=1,shared_mm=1,producer_views_closed=4 if admitted else 0,admitted_versions=len(admitted),lease_checks=len(leases),peer_vma_after_creator_and_child_exit=1,individual_mmap_observations=sum(int(r['calls'])for r in observed),new_timing_samples=0)
  if component:
   controls=read(d/'view-refusals.csv.gz');assert len(controls)==(4 if admitted else 0)
   assert all(r['exports']=='2'and r['invalid_index']=='1'and r['result']=='-91'for r in controls)
   tables.setdefault('view-refusals',[]).extend(dict(arm=arm,**r)for r in controls)
   item['admitted_versions']=4 if admitted else 0;item['admitted_bodies']=len(admitted);item['exports_per_view']=exports
   functions={r['slot']:r['function']for r in admitted}
   item['individual_mmap_observations']=sum(int(r['calls'])for r in observed if functions[r['slot']]=='__x64_sys_mmap')
   item['individual_munmap_observations']=sum(int(r['calls'])for r in observed if functions[r['slot']]=='__x64_sys_munmap')
   item['partial_view_refusals']=len(controls)
  if exec_mode:item.update(exec_descendants=1,absent_fd_slots_after_exec=3,real_cloexec_descriptors=3 if admitted else 1,after_exec_graph_presence_checks=2*exports if admitted else 0)
  tables['summary'].append(item)
 for n,rows in tables.items():
  with(out/(n+'.csv')).open('w')as f:
   c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(n+'.csv')).stat().st_size<=1000000
 return dict(checks=sum(int(r['checks'])for r in tables['summary']),lease_checks=len(tables['leases']),actual_compiled_calls=4*exports+int(exec_mode),failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('--component',action='store_true');p.add_argument('--exec',dest='exec_mode',action='store_true');a=p.parse_args();print(json.dumps(report(a.root,a.out,a.component,a.exec_mode)))
