#!/usr/bin/env python3
"""Check copied live journals, rollback leases and the separate-native SQLite pair."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import rows,write
from runtime.process.task_cohort import collect

def read(path):return gzip.decompress(path.read_bytes()).decode()
def obj(path):return json.loads(read(path))
def table(path):return list(csv.DictReader(read(path).splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);aliases=[];boots=[];lifetimes=[];host=[]
 for phase in ['before','after']:
  assert obj(a.raw/(phase+'-result.json.gz'))['rc']==(1 if phase=='before'else 0)
  for arm in ['native','compiled']:
   command=obj(a.raw/phase/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   boots.append(dict(phase=phase,arm=arm,scope='failed diagnostic pair'if phase=='before'else'accepted differential pair',QEMU_rc=command.get('rc',''),launch_rc=int(read(a.raw/phase/arm/'launch.rc.gz'))))
   local=[]
   for group in range(2):
    file=a.raw/phase/arm/f'owner-alias-{group}.csv.gz'
    if file.exists():local.extend(table(file))
   if arm=='native':assert not local
   elif phase=='before':
    assert len(local)==2 and local[0]['check']=='copy-commit'and local[0]['rc']=='0'and local[0]['previous_live']=='0'
    assert local[1]['check']=='original-rollback-after-reuse'and local[1]['rc']=='-22'and local[1]['previous_live']==local[1]['current_live']=='1'
    assert all(r['errors']=='1'for r in local)
   else:
    assert len(local)==28 and all(r['errors']=='0'and r['rc']==r['expected']for r in local)
    for group in ['0','1']:
     for policy in ['1','2']:
      controls={r['check']:r for r in local if r['group']==group and r['policy']==policy}
      assert len(controls)==7 and controls['original-rollback']['rc']=='0'and controls['original-rollback']['current_live']=='0'
      assert all(r['previous_live']=='1'for r in controls.values())
      assert all(r['rc']=='-18'and r['current_live']=='1'for label,r in controls.items()if label!='original-rollback')
   aliases.extend(dict(phase=phase,arm=arm,**r)for r in local)
  replies=[json.loads(line)for line in read(a.raw/phase/'compiled/session-0/commands.jsonl.gz').splitlines()];assert len(replies)==14
  if phase=='before':assert replies[6]['errno']==-32 and replies[10]['errno']==-107 and replies[11]['errno']==-10 and replies[11]['wait_status']==99<<8 and replies[11]['released_offer_leases']==1
  assert replies[11]['children_drained']and replies[11]['retained_offer_leases']==0
  final=replies[-1];assert not final['active']and len(final['programs'])==8 and all(not r['resident']and r['lookup_errno']==-2 for r in final['programs'])
  lifetimes.extend(dict(phase=phase,**r)for r in final['programs'])
  result=obj(a.raw/(phase+'-host.json.gz'));assert result['rc']==(1 if phase=='before'else 0)
  rs=list(csv.DictReader(result['stdout'].splitlines()));assert len(rs)==1
  assert rs[0]['copied_commit']==('0'if phase=='before'else'-18')and rs[0]['rollback_pin_live']==('0'if phase=='before'else'1')and rs[0]['original_active']=='1'
  host.extend(dict(phase=phase,**r)for r in rs)
 host_log=(a.raw/'host-tests.log').read_text();assert 'Ran 54 tests'in host_log and 'OK (skipped=1)'in host_log
 _,metrics=collect(a.raw/'after',a.out/'live')
 applications=[];checks=[];pairs=[];offers=[];objects=[]
 for arm in ['native','compiled']:
  ids=set()
  for group in range(2):
   rs=table(a.raw/'after'/arm/f'applications-{group}.csv.gz');assert len(rs)==5 and len({r['pid']for r in rs})==1 and all(r['pid']==r['pgrp']and r['errors']=='0'and r['queries']==r['units']==('100'if group else'8')for r in rs);applications.extend(dict(arm=arm,**r)for r in rs)
   for category,count in [('checks',16),('unmap',9),('open',16)]:
    rs=table(a.raw/'after'/arm/f'{category}-{group}.csv.gz');assert len(rs)==count and all(r['errors']=='0'for r in rs);checks.extend(dict(arm=arm,category=category,**r)for r in rs)
   rs=table(a.raw/'after'/arm/f'object-{group}.csv.gz');assert len(rs)==1 and rs[0]['bytes']=='67268608'and rs[0]['access']=='0';ids.add((rs[0]['device'],rs[0]['inode']));objects.extend(dict(arm=arm,**r)for r in rs)
   rs=table(a.raw/'after'/arm/f'offers-{group}.csv.gz');assert len(rs)==2 and all(r['errors']=='0'for r in rs);offers.extend(dict(arm=arm,**r)for r in rs)
  assert len(ids)==1
  rs=table(a.raw/'after'/arm/'pairs.csv.gz');assert len(rs)==5 and all(int(r['overlap_ns'])>0 and r['errors']=='0'for r in rs);pairs.extend(dict(arm=arm,**r)for r in rs)
 assert len(obj(a.raw/'after/differential.json.gz'))==4
 workers={r['pid']:r['group']for r in applications if r['arm']=='compiled'};parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')};calls=[]
 for r in rows(a.out/'live/task-counts.csv'):
  group=workers.get(parents.get(r['tgid'],''));calls.append(dict(group=group if group is not None else workers.get(r['tgid'],''),kind='CLI including loader'if group is not None else'worker/root diagnostics',**r))
 cli=[r for r in calls if r['kind'].startswith('CLI')];assert {(r['group'],r['version'],r['function'])for r in cli}=={(g,v,f)for g in ['0','1']for v in ['3','4']for f in ['__x64_sys_mmap','__x64_sys_munmap']}and all(int(r['calls'])>0 for r in cli)
 for name,data in [('aliases',aliases),('boots',boots),('lifetimes',lifetimes),('applications',applications),('checks',checks),('pairs',pairs),('offers',offers),('objects',objects),('entry-attribution',calls),('host-aliases',host)]:write(a.out/(name+'.csv'),data)
 summary=dict(KVM_boots=4,diagnostic_boots=2,accepted_boots=2,old_alias_failures=2,actual_active_journals=4,journal_alias_checks=28,host_tests_run=54,host_passed=53,host_skipped=1,CLI_batches=20,query_results=1080,compatibility_checks=64,unmap_checks=36,open_checks=64,overlapping_pairs=10,compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),final_candidate_IDs_absent_per_compiled_guest=8,existing_runtime_exports=2,new_linked_names=0,per_call_cost='unmeasured',new_price=False,full_PoCs_5_6='unaccepted')
 write(a.out/'summary.csv',[summary]);assert all(p.stat().st_size<=1000000 for p in a.out.rglob('*.csv'));print(json.dumps(summary))
if __name__=='__main__':main()
