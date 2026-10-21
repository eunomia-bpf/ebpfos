#!/usr/bin/env python3
"""Check process versions while concurrent users share an mm and separate at exec."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('borrowed_report',Path(__file__).resolve().parents[1]/'borrowed-mm-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=mixed_windows=rounds_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   grouped=lambda name:{(int(v['sequence']),int(v['slot'])):v for v in table(name)}
   parents=grouped('concurrent-parents.csv');before=grouped('concurrent-before.csv');after=grouped('concurrent-after.csv');keys={(i,s)for i in range(count)for s in [0,1]}
   assert len(parents)==len(before)==len(after)==2*count and set(parents)==set(before)==set(after)==keys
   assert {v['pid']for v in parents.values()}==set(credentials)and len({v['pid']for v in before.values()})==2*count
   for key,parent in parents.items():
    pre,post=before[key],after[key];credential=credentials[parent['pid']]
    assert parent['checks']=='24'and pre['checks']=='12'and post['checks']=='23'
    assert parent['rounds']==pre['rounds']=='16'and parent['round_checks']==pre['round_checks']=='112'
    assert all(v['errors']=='0'for v in [parent,pre,post])and parent['before_kb']==parent['after_kb']==pre['before_kb']==pre['after_kb']=='8'
    assert post['before_kb']==post['after_kb']=='0'
    assert pre['pid']==post['pid']==pre['pgrp']==post['pgrp']==parent['child']and all(v['parent']==parent['pid']for v in [pre,post])
    assert pre['parent_pgrp']==parent['pgrp']==credential['pgrp']and parent['pgrp']!=pre['pgrp']
    assert all(v['uid']==credential['uid']for v in [parent,pre,post])
   assert table('concurrent-audit.csv')==[dict(windows=str(count),participants='2',stages='10',rounds='16',errors='0')]
   transitions+=2*count;checks_total+=566*count;rounds_total+=64*count
   add(kind='concurrent shared mm exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='CLONE_VM child and parent each map, read and write peer pages for 16 rounds; child creates own process group, then exec replaces its mm; parent checks old sealed aliases while child holds fresh pages at the same addresses; private writes and 8 KiB locks survive only in parent')
   for metric,number in [('parent_checks',48*count),('shared_mm_child_checks',24*count),('new_mm_child_checks',46*count),('peer_page_round_checks',448*count),('participant_mapping_rounds',64*count)]:add(kind='concurrent shared mm exec',run=run,arm=arm,metric=metric,value=number)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((parents[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='concurrent shared mm exec',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uids=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};selected=entries=0
    for key,parent in parents.items():
     logical=policies.get((parent['pgrp'],key[0]),0);wanted={0:0,1:3,2:4}[logical]
     actual=[v for v in counts if v['pid']==parent['child']];uid_actual=[v for v in uids if v['pid']==parent['child']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(v['version'])for v in actual}=={wanted}and all(v['tgid']==parent['child']for v in actual)
     assert {slots[v['slot']]for v in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(v['tgid']==parent['child']and v['uid']==parent['uid']for v in uid_actual)
     for function,expected in [('__x64_sys_mmap',19+extra_child_calls),('__x64_sys_munmap',20+extra_child_calls)]:
      calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls==expected
      assert calls==sum(int(v['calls'])for v in uid_actual if slots[v['slot']]==(function,wanted));entries+=calls
     selected+=1
    assert selected==8 and entries==312+16*extra_child_calls
    add(kind='retained version calls',run=run,arm=arm,metric='concurrent_mm_selected_children',value=selected)
    add(kind='retained version calls',run=run,arm=arm,metric='concurrent_mm_child_entries',value=entries,detail='child leaves parent process group but retains assigned physical version 3/4, TGID and UID through exec; same-PID totals span shared-mm and new-mm phases')
  assert base.table(raw/run,'native','concurrent-audit.csv')==base.table(raw/run,'compiled','concurrent-audit.csv')
 for metric,number in [('concurrent_mm_native_compiled_exec_transitions',transitions),('concurrent_mm_checks',checks_total),('concurrent_mm_mixed_version_windows',mixed_windows),('concurrent_mm_participant_mapping_rounds',rounds_total)]:add(kind='summary',metric=metric,value=number)
 if(raw/'initial-reader-build-refusal.json.gz').exists():
  failed=json.loads(gzip.decompress((raw/'initial-reader-build-refusal.json.gz').read_bytes()));assert failed['rc']==1 and "redefinition of 'result'"in failed['stderr'];add(kind='host build repair',metric='local_variable_collision_repaired',value=1,detail='retained borrowed-reader hook used a local name already present; renamed it before any guest boot')
 retained=json.loads(gzip.decompress((raw/'retained-borrowed-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal'];add(kind='fixture composition',metric='borrowed_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-concurrent-mm-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
