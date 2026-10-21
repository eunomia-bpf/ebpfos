#!/usr/bin/env python3
"""Check component versions across exec by a surviving non-leader thread."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('lastthread_report',Path(__file__).resolve().parents[1]/'last-thread-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,leader_state="Z",leader_mmap_entries=0):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')};earlier={(int(v['sequence']),int(v['slot'])):v for v in table('lastthread-parents.csv')}
   parents=table('surviving-parents.csv');before=table('surviving-before.csv');after=table('surviving-after.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in parents};pre={(int(v['sequence']),int(v['slot'])):v for v in before};post={(int(v['sequence']),int(v['slot'])):v for v in after}
   assert len(parents)==len(before)==len(after)==2*count and set(grouped)==set(pre)==set(post)==keys
   assert {v['pid']for v in parents}==set(credentials)and len({v['tid']for v in before})==len({v['tid']for v in after})==2*count
   for key,v in grouped.items():
    a,b=pre[key],post[key];assert v['checks']=='14'and a['checks']=='15'and b['checks']=='22'
    assert all(p['errors']=='0'for p in [v,a,b])and v['before_kb']==v['after_kb']=='8'
    assert all(p['before_kb']==p['after_kb']=='0'for p in [a,b])and a['leader_state']==leader_state
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])and (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
    assert a['tid']!=a['tgid']and b['tid']==b['tgid']==a['tgid']==v['child']
    assert all((p['ppid'],p['pgrp'],p['uid'])==(v['pid'],v['pgrp'],v['uid'])for p in [a,b])
   assert table('surviving-audit.csv')==[dict(windows=str(count),participants='2',stages='7',errors='0')]
   transitions+=2*count;checks_total+=102*count
   add(kind='surviving worker exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail=('worker joins zombie leader'if leader_state=='Z'else'worker observes sleeping live leader')+', then exec takes former leader PID; both images check shared values before either publishes next phase; fresh pages replace child sealed aliases; parents retain original shared/private views, seals and locks')
   for metric,value in [('parent_checks',28*count),('before_exec_checks',30*count),('after_exec_checks',44*count),('thread_ID_changes',2*count),('former_sealed_pages_replaced',4*count)]:add(kind='surviving worker exec',run=run,arm=arm,metric=metric,value=value)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='surviving worker exec',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uid_counts=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};selected=pre_entries=post_entries=0
    for key,parent in grouped.items():
     logical=policies.get((parent['pgrp'],int(parent['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     for phase,worker,expected in [('before',pre[key],{'__x64_sys_mmap':1,'__x64_sys_munmap':2}),('after',post[key],{'__x64_sys_mmap':3+leader_mmap_entries,'__x64_sys_munmap':3})]:
      actual=[c for c in counts if c['pid']==worker['tid']];uid_actual=[c for c in uid_counts if c['pid']==worker['tid']]
      if not wanted:assert not actual and not uid_actual;continue
      assert {int(c['version'])for c in actual}=={wanted}and all(c['tgid']==worker['tgid']for c in actual)
      assert {slots[c['slot']]for c in uid_actual}=={(name,wanted)for name in expected}
      assert all(c['tgid']==worker['tgid']and c['uid']==parent['uid']for c in uid_actual)
      for function,n in expected.items():
       assert sum(int(c['calls'])for c in actual if c['function']==function)==n
       assert sum(int(c['calls'])for c in uid_actual if slots[c['slot']]==(function,wanted))==n
      entries=sum(int(c['calls'])for c in actual)
      if phase=='before':pre_entries+=entries;selected+=1
      else:post_entries+=entries
    reader_entries=sum(int(v['calls'])for v in uid_counts if v['pid']==v['tgid']and v['tgid']in credentials and credentials[v['tgid']]['uid']==v['uid'])
    assert selected==8 and pre_entries==24 and post_entries==48+8*leader_mmap_entries and reader_entries>0
    for metric,value in [('surviving_exec_selected_children',selected),('surviving_exec_reader_entries',reader_entries),('surviving_exec_before_entries',pre_entries),('surviving_exec_former_leader_ID_entries'if leader_mmap_entries else'surviving_exec_after_entries',post_entries)]:add(kind='retained version calls',run=run,arm=arm,metric=metric,value=value,detail=('worker uses its TID; former leader ID also includes one pthread stack mmap before exec and new-image calls after exec; aggregate keeps TGID, group, UID and physical version3/4'if leader_mmap_entries else'before exec uses worker TID; after exec uses former leader PID; both keep child TGID, parent group, UID and assigned physical version3/4'))
  assert base.table(raw/run,'native','surviving-audit.csv')==base.table(raw/run,'compiled','surviving-audit.csv')
 for metric,value in [('surviving_exec_native_compiled_transitions',transitions),('surviving_exec_checks',checks_total),('surviving_exec_thread_ID_changes',transitions),('surviving_exec_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 failure=raw/'pre-epoch-race'
 if failure.exists():
  for arm in ['native','compiled']:
   failed=base.table(failure,arm,'surviving-after.csv');errors=sum(int(v['errors'])for v in failed);assert errors>0
   log=gzip.decompress((failure/arm/'sqlite-errors.log.gz').read_bytes());assert b'new image sees both pre-exec shared writes'in log
   add(kind='fixture phase race',run='pre-epoch-race',arm=arm,metric='failed_post_exec_checks',value=errors,detail='first new image could publish before the other read old shared values; added opened barrier before either writes next phase; raw failed pair retained')
  for row in rows:
   if row['kind']=='summary'and row['metric']=='total_kvm_boots':row['value']=str(int(row['value'])+2)
 add(kind='summary',metric='surviving_exec_failed_pair_kvm_boots',value=2 if failure.exists()else 0)
 retained=json.loads(gzip.decompress((raw/'retained-lastthread-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal'];add(kind='fixture composition',metric='lastthread_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-surviving-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
