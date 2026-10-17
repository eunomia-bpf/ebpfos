#!/usr/bin/env python3
"""Check abrupt task death separately from component calls and VMA ownership."""
import argparse,csv,gzip,io,json
from pathlib import Path

def report(root,out):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 tables={k:[]for k in ['checks','groups','admission','leases','routing','images','summary','death','view-refusals']}
 def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
 for family,versions in [('specialization',(0,1)),('policy',(3,2))]:
  baseline=None
  for mode in ['native','compiled','compiled-observed']:
   arm=mode+'-kill-'+family;d=root/arm
   assert gzip.decompress((d/'demo.rc.gz').read_bytes()).strip()==b'0',arm
   summary=read(d/'summary.csv.gz')[0]
   assert summary==dict(errors='0',groups='2',fork_descendants='0',clone_vm='1',new_timing_samples='0'),summary
   for n in ['clock-before','clock-after']:assert gzip.decompress((d/(n+'.gz')).read_bytes()).strip()==b'tsc'
   command=json.loads(gzip.decompress((root/(arm+'-command.json.gz')).read_bytes()))
   tables['images'].append(dict(arm=arm,image_sha256=command['image_sha256'],version=gzip.decompress((d/'version.gz').read_bytes()).decode().strip()))
   rows=read(d/'checks.csv.gz');assert len(rows)==14 and all(r['pass']=='1'for r in rows),(arm,rows)
   groups=read(d/'groups.csv.gz');roles={r['role']:r for r in groups}
   assert len(groups)==2 and roles['creator']['wait_status']=='9'and roles['survivor']['wait_status']=='0',groups
   pgids=[]
   for g,v in enumerate(versions):
    own=[r for r in rows if r['group']==str(g)];ids={r['pgid']for r in own};assert len(ids)==1
    assert ids=={roles['creator'if g==0 else'survivor']['pid']}
    assert all(r['version']==str(v)for r in own if r['phase']!='3');pgids.append(ids)
   assert pgids[0]!=pgids[1]
   # Native and compiled runs differ only in identities and code selection.
   norm=sorted(tuple(r[k]for k in ['group','phase','version','kind','input','expected','result','pass'])for r in rows)
   if baseline is None:baseline=norm
   else:assert norm==baseline,arm
   death=read(d/'death.csv.gz');assert len(death)==1
   killed=death[0];assert killed['pid']==roles['creator']['pid']and killed['state']=='S'and killed['syscall']=='0'and killed['blocked_read']=='1'and killed['kill_rc']=='0'and killed['wait_status']=='9'and killed['signal']=='9'and killed['pass']=='1',death
   admitted=read(d/'admission.csv.gz');leases=read(d/'leases.csv.gz');controls=read(d/'view-refusals.csv.gz');observed=read(d/'observed.csv.gz')
   if mode=='native':assert not admitted and not leases and not controls and not observed
   else:
    assert len(admitted)==8 and all(r['load_rc']=='0'and int(r['target'])!=0 for r in admitted)
    assert len(leases)==18 and all(r['pass']=='1'and r['actual_alive']==r['expected_alive']for r in leases)
    expected_stages={'unused_versions_retired':4,'selected_tasks_only':4,'blocked_task_only_without_observers':2,'other_group_before_kill':2,'killed_task_released':2,'surviving_group_only':2,'survivor_restored_native':2}
    assert {s:sum(r['stage']==s for r in leases)for s in expected_stages}==expected_stages
    assert len(controls)==4 and all(r['exports']=='2'and r['invalid_index']=='1'and r['result']=='-91'for r in controls)
   actual={}
   if mode=='compiled-observed':
    slots={(int(r['version']),r['function']):r['slot']for r in admitted};expected={}
    def add(r,name):
     key=r['pid'],slots[int(r['version']),name];expected[key]=expected.get(key,0)+1
    for r in rows:
     if r['kind']=='4':add(r,'__x64_sys_mmap')
     if r['kind']=='19'or(r['kind']=='4'and r['phase']=='2'):add(r,'__x64_sys_munmap')
    actual={(r['pid'],r['slot']):int(r['calls'])for r in observed}
    assert actual==expected and sum(actual.values())==6,(actual,expected)
    names={r['slot']:r['function']for r in admitted}
    for(pid,slot),n in sorted(expected.items()):tables['routing'].append(dict(arm=arm,pid=pid,slot=slot,function=names[slot],expected=n,actual=actual[pid,slot]))
   else:assert not observed
   for key,data in [('checks',rows),('groups',groups),('admission',admitted),('leases',leases),('death',death),('view-refusals',controls)]:tables[key].extend(dict(arm=arm,**r)for r in data)
   tables['summary'].append(dict(arm=arm,functional_checks=len(rows),lease_checks=len(leases),failures=0,process_groups=2,creator_signal=9,admitted_bodies=len(admitted),actual_compiled_calls=sum(actual.values()),per_call_instructions_added=0,new_timing_samples=0))
 for name,rows in tables.items():
  with(out/(name+'.csv')).open('w')as f:
   c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 return dict(guests=6,functional_checks=len(tables['checks']),lease_checks=len(tables['leases']),actual_compiled_calls=sum(r['actual']for r in tables['routing']),failures=0)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(report(a.root,a.out)))
