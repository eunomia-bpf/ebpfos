#!/usr/bin/env python3
"""Check pending-signal isolation and inherited versions in fork children."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pending_report',Path(__file__).resolve().parents[1]/'pending-signal-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);forks=checks_total=deliveries=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-before.csv')};records=table('fork-pending.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in ['parent','child']}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for sequence,slot in parents:
    original=parents[sequence,slot];parent=grouped[sequence,slot,'parent'];child=grouped[sequence,slot,'child'];marker=100000*(sequence+1)+slot
    assert parent['checks']=='11'and child['checks']=='16'and parent['errors']==child['errors']=='0'
    assert parent['pid']==parent['parent']==child['parent']==original['pid']and parent['pgrp']==original['pgrp']and parent['child']==child['pid']==child['pgrp']and child['pid']!=parent['pid']and child['child']=='0'
    assert parent['uid']==child['uid']==original['uid']and parent['handler_calls']=='0'and child['handler_calls']=='1'
    assert int(parent['marker'])==marker+490000 and int(child['marker'])==marker+491000
   forks+=2*count;checks_total+=54*count;deliveries+=2*count
   add(kind='pending signals across fork',run=run,arm=arm,metric='fork_children_drained',value=2*count,detail='fork inherits blocked mask, caught disposition and alternate stack but no pending signal; child delivers its own payload and creates its own process group; parent retains three queued payloads for later exec and its private marker')
   add(kind='pending signals across fork',run=run,arm=arm,metric='new_checks',value=54*count)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uids=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'}
    credentials={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')};policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')};selected=entries=0
    for sequence,slot in parents:
     parent=credentials[sequence,slot];child=grouped[sequence,slot,'child'];wanted={0:0,1:3,2:4}[policies.get((parent['pgrp'],sequence),0)];actual=[v for v in counts if v['pid']==child['pid']];uid_actual=[v for v in uids if v['pid']==child['pid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(v['version'])for v in actual}=={wanted}and all(v['tgid']==child['pid']for v in actual)
     assert {slots[v['slot']]for v in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}and all(v['tgid']==child['pid']and v['uid']==child['uid']for v in uid_actual)
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:
      calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls==1 and calls==sum(int(v['calls'])for v in uid_actual if slots[v['slot']]==(function,wanted));entries+=calls
     selected+=1
    assert selected==8 and entries==16
    add(kind='retained version calls',run=run,arm=arm,metric='fork_pending_selected_grandchildren',value=selected)
    add(kind='retained version calls',run=run,arm=arm,metric='fork_pending_grandchild_entries',value=entries,detail='independent process groups retain versions 3/4 and original UIDs; exactly one mmap and one munmap in inherited alternate-stack handler per selected grandchild')
  def normalized(arm):
   return sorted(tuple(v[k]for k in ['phase','sequence','slot','checks','errors','handler_calls','marker'])for v in base.table(raw/run,arm,'fork-pending.csv'))
  assert normalized('native')==normalized('compiled')
  add(kind='pending signals across fork',run=run,metric='native_matching_phase_records',value=4*count)
 for metric,number in [('fork_pending_native_compiled_forks',forks),('fork_pending_checks',checks_total),('fork_pending_payload_deliveries',deliveries)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pending-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pending_signal_default_report_bytes_equal',value=1)
 if(raw/'fork-initial-reader-build-refusal.json.gz').exists():
  receipt=json.loads(gzip.decompress((raw/'fork-initial-reader-build-refusal.json.gz').read_bytes()));assert receipt['rc']==1 and receipt['reason']=='-Werror,-Wsign-compare';add(kind='host build repair',metric='expected_payload_integer_comparison_repaired',value=1,detail='explicit int comparison before any guest boot; no change to payload value')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-fork-pending-signal-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
