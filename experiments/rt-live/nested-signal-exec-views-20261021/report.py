#!/usr/bin/env python3
"""Check nested alternate-stack calls and retained versions across exec."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('range_report',Path(__file__).resolve().parents[1]/'close-range-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=12+extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=handlers=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 phases={'before':(7,6),'new-mm':(6,4),'live':(4,6),'child-live':(4,6),'drained':(3,6)}
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')};children={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-before.csv')}
   records=table('nested-signals.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in phases}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for key,row in grouped.items():
    sequence,slot,phase=key;wanted=parents[sequence,slot]if phase in ['live','drained']else children[sequence,slot]
    checks,calls=phases[phase];assert row['checks']==str(checks)and row['handler_calls']==str(calls)and row['max_depth']=='2'and row['handler_errors']==row['errors']=='0'
    assert all(row[k]==wanted[k]for k in ['pid','pgrp','uid'])
   transitions+=2*count;checks_total+=48*count;handlers+=24*count
   add(kind='nested signals across exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='caught SIGUSR1 nests SIGUSR2 on alternate stack; each handler maps and removes a page; exec resets dispositions and stack registration; parent protects old stack pages while new image handles another nested pair on its own pages; bounded userspace nesting, no claim of in-kernel interruption')
   add(kind='nested signals across exec',run=run,arm=arm,metric='new_checks',value=48*count)
   add(kind='nested signals across exec',run=run,arm=arm,metric='handler_invocations',value=24*count)
 for metric,number in [('nested_signal_native_compiled_transitions',transitions),('nested_signal_checks',checks_total),('nested_signal_handler_invocations',handlers)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-range-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='close_range_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-nested-signal-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
