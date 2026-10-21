#!/usr/bin/env python3
"""Check queued real-time payloads, masks and retained versions across exec."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('signals_report',Path(__file__).resolve().parents[1]/'nested-signal-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=4+extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=deliveries=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 phases={'before':(8,0),'new-before':(4,0),'new-after':(8,3),'live':(5,0),'child-live':(4,4),'drained':(3,0)}
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')};children={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-before.csv')}
   records=table('pending-signals.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in phases}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for key,row in grouped.items():
    sequence,slot,phase=key;wanted=parents[sequence,slot]if phase in ['live','drained']else children[sequence,slot];checks,calls=phases[phase]
    assert row['checks']==str(checks)and row['handler_calls']==str(calls)and row['errors']=='0'and row['signal']=='34'
    assert all(row[k]==wanted[k]for k in ['pid','pgrp','uid'])
   payloads=table('pending-payloads.csv');seen={(int(v['sequence']),int(v['slot']),int(v['index']))for v in payloads};assert len(payloads)==8*count and seen=={(i,s,n)for i in range(count)for s in [0,1]for n in range(4)}
   for row in payloads:
    sequence,slot,index=int(row['sequence']),int(row['slot']),int(row['index']);child=children[sequence,slot]
    assert all(row[k]==child[k]for k in ['pid','pgrp','uid'])and row['source_pid']==child['pid']and row['source_uid']==child['uid']and row['code']=='-1'
    assert int(row['value'])==100000*(sequence+1)+slot+480000+index
   transitions+=2*count;checks_total+=64*count;deliveries+=8*count
   add(kind='pending real-time signals across exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='three blocked queued payloads and sender identities survive exec while caught disposition resets; new handler unblocks FIFO delivery on fresh alternate stack; fourth payload runs while parent old stack is inaccessible; parent mask and pending set remain unchanged')
   add(kind='pending real-time signals across exec',run=run,arm=arm,metric='new_checks',value=64*count)
   add(kind='pending real-time signals across exec',run=run,arm=arm,metric='payload_deliveries',value=8*count)
 for metric,number in [('pending_signal_native_compiled_transitions',transitions),('pending_signal_checks',checks_total),('pending_signal_payload_deliveries',deliveries)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-signals-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='nested_signal_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pending-signal-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
