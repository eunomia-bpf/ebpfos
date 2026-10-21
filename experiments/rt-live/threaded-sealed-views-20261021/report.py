#!/usr/bin/env python3
"""Check thread ownership, shared address spaces and retained component versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('sealexec_report',Path(__file__).resolve().parents[1]/'exec-sealed-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);pairs=parent_checks=worker_checks=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')};earlier={(int(v['sequence']),int(v['slot'])):v for v in table('sealexec-parents.csv')}
   parents=table('threadseal-parents.csv');workers=table('threadseal-workers.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in parents};worker_grouped={(int(v['sequence']),int(v['slot'])):v for v in workers}
   assert len(parents)==len(workers)==2*count and set(grouped)==set(worker_grouped)==keys
   assert {v['pid']for v in parents}==set(credentials)and len({v['tid']for v in workers})==2*count
   for key,v in grouped.items():
    worker=worker_grouped[key];assert v['checks']=='20'and worker['checks']=='17'
    assert all(person['errors']=='0'and person['before_kb']==person['after_kb']=='8'for person in [v,worker])
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
    assert (worker['tid'],worker['tgid'],worker['pgrp'],worker['uid'])==(v['tid'],v['pid'],v['pgrp'],v['uid'])and worker['tid']!=worker['tgid']
   assert table('threadseal-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   pairs+=2*count;parent_checks+=40*count;worker_checks+=34*count
   add(kind='threads sharing component views',run=run,arm=arm,metric='parent_worker_pairs',value=2*count,detail='workers share parent mm and lock accounting; parent sees worker private writes but other process does not; shared writes cross both groups; workers cannot change/remove seals; both groups restore all values and drain workers')
   for metric,value in [('parent_checks',40*count),('worker_checks',34*count),('worker_metadata_changes_EPERM',4*count),('parent_seal_changes_EPERM',2*count),('parent_locked_invalidation_EBUSY',2*count)]:add(kind='threads sharing component views',run=run,arm=arm,metric=metric,value=value)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='threads sharing component views',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uid_counts=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};selected=entries=0
    for key,worker in worker_grouped.items():
     parent=grouped[key];logical=policies.get((parent['pgrp'],int(parent['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==worker['tid']];uid_actual=[c for c in uid_counts if c['pid']==worker['tid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}and all(c['tgid']==parent['pid']for c in actual)
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(c['tgid']==parent['pid']and c['uid']==parent['uid']and int(c['calls'])>0 for c in uid_actual)
     for function,minimum in [('__x64_sys_mmap',1),('__x64_sys_munmap',2)]:assert sum(int(c['calls'])for c in actual if c['function']==function)>=minimum
     for c in actual:assert int(c['calls'])==sum(int(u['calls'])for u in uid_actual if slots[u['slot']]==(c['function'],int(c['version'])))
     selected+=1;entries+=sum(int(c['calls'])for c in actual)
    reader_entries=sum(int(v['calls'])for v in uid_counts if v['pid']==v['tgid']and v['tgid']in credentials and credentials[v['tgid']]['uid']==v['uid'])
    all_reader_tgids=sum(int(v['calls'])for v in uid_counts if v['tgid']in credentials and credentials[v['tgid']]['uid']==v['uid'])
    assert selected==8 and reader_entries==5600 and entries==48 and all_reader_tgids==reader_entries+entries
    add(kind='retained version calls',run=run,arm=arm,metric='threadseal_reader_leader_entries',value=reader_entries,detail='reader TID equals TGID; worker calls excluded from this aggregate')
    add(kind='retained version calls',run=run,arm=arm,metric='threadseal_selected_workers',value=selected,detail='distinct TID with recorded parent TGID, group and UID; only assigned physical version3/4')
    add(kind='retained version calls',run=run,arm=arm,metric='threadseal_worker_entries',value=entries,detail='scratch mmap/munmap and refused sealed munmap plus libc allocations; all actual entries counted separately by TID')
  assert base.table(raw/run,'native','threadseal-audit.csv')==base.table(raw/run,'compiled','threadseal-audit.csv')
 for metric,value in [('threadseal_parent_worker_pairs',pairs),('threadseal_parent_checks',parent_checks),('threadseal_worker_checks',worker_checks),('threadseal_checks',parent_checks+worker_checks),('threadseal_worker_metadata_refusals',2*pairs),('threadseal_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 receipts=list(raw.glob('retained-*-report-command.json.gz'));assert len(receipts)==28
 for path in receipts:
  retained=json.loads(gzip.decompress(path.read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='unchanged_predecessor_reports',value=len(receipts),detail='reader-TID scope correction leaves all 28 prior default CSVs byte-for-byte unchanged')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-threaded-sealed-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
