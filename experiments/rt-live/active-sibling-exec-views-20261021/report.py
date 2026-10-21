#!/usr/bin/env python3
"""Check component versions when exec terminates a sibling issuing mapping calls."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('liveleader_report',Path(__file__).resolve().parents[1]/'live-leader-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination,leader_mmap_entries=1)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=rounds_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('surviving-parents.csv')}
   before={(int(v['sequence']),int(v['slot'])):v for v in table('surviving-before.csv')}
   actors=table('active-siblings.csv');assert len(actors)==2*count
   grouped={(int(v['sequence']),int(v['slot'])):v for v in actors};assert set(grouped)==set(parents)
   for key,actor in grouped.items():
    parent=parents[key];worker=before[key]
    assert all(actor[k]==parent[k]for k in ['child','pgrp','uid'])and actor['parent']==parent['pid']
    assert actor['tid']not in [parent['child'],worker['tid']]and int(actor['rounds'])>=16
    assert actor['errors']=='0'and actor['ready']==actor['exec_started']=='1'and actor['phase']in ['1','2','3']
   assert table('active-audit.csv')==[dict(windows=str(count),participants='2',minimum_rounds='16',errors='0')]
   rounds=sum(int(v['rounds'])for v in actors);transitions+=len(actors);rounds_total+=rounds
   add(kind='exec with active sibling',run=run,arm=arm,metric='siblings_drained_by_exec',value=len(actors),detail='each has a separate TID and child TGID; sibling loops through mmap, checked writes and munmap after at least16 completed rounds; exec terminates it; final phase is a userspace marker, not proof of an in-kernel call at cancellation')
   add(kind='exec with active sibling',run=run,arm=arm,metric='completed_mapping_rounds',value=rounds,detail='counter increments only after successful mmap, verified first/last words and successful munmap; an incomplete round may be terminated by exec')
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uid_counts=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'}
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')};selected=entries=0
    for key,actor in grouped.items():
     logical=policies.get((actor['pgrp'],key[0]),0);wanted={0:0,1:3,2:4}[logical]
     actual=[v for v in counts if v['pid']==actor['tid']];uids=[v for v in uid_counts if v['pid']==actor['tid']]
     if not wanted:assert not actual and not uids;continue
     assert {int(v['version'])for v in actual}=={wanted}and all(v['tgid']==actor['child']for v in actual)
     assert {slots[v['slot']]for v in uids}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(v['tgid']==actor['child']and v['uid']==actor['uid']for v in uids)
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:
      calls=sum(int(v['calls'])for v in actual if v['function']==function)
      assert calls>=int(actor['rounds'])and calls==sum(int(v['calls'])for v in uids if slots[v['slot']]==(function,wanted))
      entries+=calls
     selected+=1
    assert selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='active_sibling_selected_threads',value=selected)
    add(kind='retained version calls',run=run,arm=arm,metric='active_sibling_compiled_entries',value=entries,detail='all observed mmap/munmap entries use assigned physical version3/4 and original child TGID and UID; observed cancellations may leave one incomplete round')
  assert base.table(raw/run,'native','active-audit.csv')==base.table(raw/run,'compiled','active-audit.csv')
 if(raw/'report-extraction-refusal.log.gz').exists():
  failure=gzip.decompress((raw/'report-extraction-refusal.log.gz').read_bytes());assert b"status=replies[-1]"in failure and b'AssertionError'in failure
  add(kind='host extraction',metric='trailing_audit_scope_repaired',value=1,detail='old collector assumed last reply was status; select final status by operation so an appended audit exec does not hide retirement evidence; all historical CSVs regenerated unchanged; no guest rerun for this repair')
 diagnostic=raw/'overlapped-pricing'
 if diagnostic.exists():
  values=json.loads(gzip.decompress((diagnostic/'differential.json.gz').read_bytes()));assert len(values)==44 and all(v['equal']for v in values)
  add(kind='excluded timing',run='overlapped-pricing',metric='kvm_boots_excluded_from_pricing',value=2,detail='first pricing pair overlapped startup of own independent batch VM; paused batch and replaced this entire pair after batch completed; retained raw is diagnostic only')
  for row in rows:
   if row['kind']=='summary'and row['metric']=='total_kvm_boots':row['value']=str(int(row['value'])+2)
 add(kind='summary',metric='active_sibling_native_compiled_exec_transitions',value=transitions)
 add(kind='summary',metric='active_sibling_completed_mapping_rounds',value=rounds_total)
 retained=json.loads(gzip.decompress((raw/'retained-liveleader-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='liveleader_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-active-sibling-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
