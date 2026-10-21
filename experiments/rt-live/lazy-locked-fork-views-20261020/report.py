#!/usr/bin/env python3
"""Check lazy locking, fork inheritance and component versions with native Linux."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('lockgrow_report',Path(__file__).resolve().parents[1]/'grown-locked-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);parents_total=children_total=parent_checks=child_checks=refusals=invalidation=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   earlier={(int(v['sequence']),int(v['slot'])):v for v in table('lockgrow-participants.csv')}
   parents=table('lazyfork-parents.csv');children=table('lazyfork-children.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in parents};child_grouped={(int(v['sequence']),int(v['slot'])):v for v in children}
   assert len(parents)==len(children)==2*count and set(grouped)==set(child_grouped)==keys
   assert {v['pid']for v in parents}==set(credentials)and len({v['pid']for v in children})==2*count
   for key,v in grouped.items():
    child=child_grouped[key];assert v['checks']=='47'and v['errors']=='0'and v['before_kb']==v['after_kb']=='8'
    assert child['checks']=='13'and child['errors']=='0'and child['before_kb']==child['after_kb']=='0'
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
    assert (child['pid'],child['ppid'],child['pgrp'],child['uid'])==(v['child'],v['pid'],v['pgrp'],v['uid'])
    for region in ['shared','private']:assert 0<=int(v[region+'_before'])<=3 and v[region+'_before']==v[region+'_locked']
   assert table('lazyfork-audit.csv')==[dict(windows=str(count),participants='2',stages='7',errors='0')]
   parents_total+=2*count;children_total+=2*count;parent_checks+=94*count;child_checks+=26*count;refusals+=2*count;invalidation+=12*count
   add(kind='lazy locked fork',run=run,arm=arm,metric='parent_child_pairs',value=2*count,
       detail='lazy shared/private locks charge six pages without increasing resident-page counts; child inherits no locks, shared writes cross groups and private copies stay separate; partial unlock and unmap restore original eightKiB accounting; prior component state remains intact')
   for metric,value in [('parent_checks',94*count),('child_checks',26*count),('unknown_lock_flag_refusals',2*count),('locked_invalidation_refusals',12*count)]:add(kind='lazy locked fork',run=run,arm=arm,metric=metric,value=value)
   for region in ['shared','private']:
    add(kind='lazy locked fork',run=run,arm=arm,metric=region+'_resident_pages_before_and_after_lock',value=';'.join(sorted({v[region+'_before']for v in parents})),detail='counts unchanged within each reader; no cross-version residency equality requirement')
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='lazy locked fork',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};uid_counts=table('uid-counts.csv')
    selected=child_selected=child_entries=0
    for key,v in grouped.items():
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     for label,person in [('parent',v),('child',child_grouped[key])]:
      actual=[c for c in counts if c['pid']==person['pid']];uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==person['pid']and c['uid']==person['uid']]
      if not wanted:assert not actual and not uid_actual;continue
      assert {int(c['version'])for c in actual}=={wanted}
      assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
      assert all(int(c['calls'])>0 and c['pid']==person['pid']for c in uid_actual)
      if label=='parent':selected+=1
      else:
       child_selected+=1;child_entries+=sum(int(c['calls'])for c in actual)
       for function in ['__x64_sys_mmap','__x64_sys_munmap']:assert sum(int(c['calls'])for c in actual if c['function']==function)>=1
    assert selected==child_selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='lazy_locked_selected_parents',value=selected,detail='three additional mmap and three munmap requests per parent; only assigned physical version3/4 under recorded UID')
    add(kind='retained version calls',run=run,arm=arm,metric='lazy_locked_selected_children',value=child_selected,detail='forked child uses assigned physical version3/4 and UID; scratch mapping verifies zero initialization while child lock accounting stays zero')
    add(kind='retained version calls',run=run,arm=arm,metric='lazy_locked_child_observed_entries',value=child_entries,detail='counted separately from the earlier reader-only aggregate')
  assert base.table(raw/run,'native','lazyfork-audit.csv')==base.table(raw/run,'compiled','lazyfork-audit.csv')
 for metric,value in [('lazy_locked_parent_child_pairs',parents_total),('lazy_locked_children',children_total),('lazy_locked_parent_checks',parent_checks),('lazy_locked_child_checks',child_checks),('lazy_locked_checks',parent_checks+child_checks),('lazy_locked_unknown_flag_refusals',refusals),('lazy_locked_invalidation_refusals',invalidation),('lazy_locked_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-lockgrow-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='grown_locked_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-lazy-locked-fork-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
