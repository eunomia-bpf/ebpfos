#!/usr/bin/env python3
"""Check retained process versions across exec from a shared parent address space."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('active_report',Path(__file__).resolve().parents[1]/'active-sibling-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   grouped=lambda name:{(int(v['sequence']),int(v['slot'])):v for v in table(name)}
   parents=grouped('borrowed-parents.csv');before=grouped('borrowed-before.csv');after=grouped('borrowed-after.csv');keys={(i,s)for i in range(count)for s in [0,1]}
   assert len(parents)==len(before)==len(after)==2*count and set(parents)==set(before)==set(after)==keys
   assert {v['pid']for v in parents.values()}==set(credentials)and len({v['pid']for v in before.values()})==2*count
   for key,parent in parents.items():
    pre,post=before[key],after[key];credential=credentials[parent['pid']]
    assert parent['checks']=='18'and pre['checks']=='14'and post['checks']=='21'
    assert all(v['errors']=='0'for v in [parent,pre,post])and parent['before_kb']==parent['after_kb']==pre['before_kb']==pre['after_kb']=='8'
    assert post['before_kb']==post['after_kb']=='0'and pre['parent_state']=='D'
    assert pre['pid']==post['pid']==parent['child']and all(v['parent']==parent['pid']for v in [pre,post])
    assert all((v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])for v in [parent,pre,post])
   assert table('borrowed-audit.csv')==[dict(windows=str(count),participants='2',stages='7',errors='0')]
   transitions+=2*count;checks_total+=106*count
   add(kind='shared parent mm exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='CLONE_VM|CLONE_VFORK child has separate process ID while sharing parent mm; child confirms parent D wait, locked8KiB and parent aliases; private-page writes reach parent; exec creates unlocked mm and fresh unsealed alias pages; parent retains original values, seals and locks')
   for metric,number in [('parent_checks',36*count),('shared_mm_child_checks',28*count),('new_mm_child_checks',42*count),('fresh_child_pages',4*count)]:add(kind='shared parent mm exec',run=run,arm=arm,metric=metric,value=number)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((parents[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='shared parent mm exec',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uids=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};selected=entries=0
    for key,parent in parents.items():
     logical=policies.get((parent['pgrp'],key[0]),0);wanted={0:0,1:3,2:4}[logical]
     actual=[v for v in counts if v['pid']==parent['child']];uid_actual=[v for v in uids if v['pid']==parent['child']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(v['version'])for v in actual}=={wanted}and all(v['tgid']==parent['child']for v in actual)
     assert {slots[v['slot']]for v in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(v['tgid']==parent['child']and v['uid']==parent['uid']for v in uid_actual)
     for function,expected in [('__x64_sys_mmap',4),('__x64_sys_munmap',5)]:
      calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls==expected
      assert calls==sum(int(v['calls'])for v in uid_actual if slots[v['slot']]==(function,wanted));entries+=calls
     selected+=1
    assert selected==8 and entries==72
    add(kind='retained version calls',run=run,arm=arm,metric='borrowed_mm_selected_children',value=selected)
    add(kind='retained version calls',run=run,arm=arm,metric='borrowed_mm_child_entries',value=entries,detail='same child PID across exec; aggregate4mmap/5munmap per child spans shared-mm and new-mm phases; assigned physical version3/4, TGID and UID throughout; counters do not distinguish individual phase timestamps')
  assert base.table(raw/run,'native','borrowed-audit.csv')==base.table(raw/run,'compiled','borrowed-audit.csv')
 for metric,number in [('borrowed_mm_native_compiled_exec_transitions',transitions),('borrowed_mm_checks',checks_total),('borrowed_mm_mixed_version_windows',mixed_windows)]:add(kind='summary',metric=metric,value=number)
 retained=json.loads(gzip.decompress((raw/'retained-active-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal'];add(kind='fixture composition',metric='active_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-borrowed-mm-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
