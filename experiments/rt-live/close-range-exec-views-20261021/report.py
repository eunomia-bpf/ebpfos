#!/usr/bin/env python3
"""Check retained versions when close_range separates files but leaves memory shared."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('files_report',Path(__file__).resolve().parents[1]/'shared-files-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=2+extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 phases={'prepare':3,'separated':8,'failed':5,'new-mm':10,'live':7,'drained':3}
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')};children={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-before.csv')}
   records=table('close-range.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in phases}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for key,row in grouped.items():
    sequence,slot,phase=key;wanted=children[sequence,slot]if phase in ['separated','failed','new-mm']else parents[sequence,slot]
    assert row['checks']==str(phases[phase])and row['errors']=='0'and all(row[k]==wanted[k]for k in ['pid','pgrp','uid'])
    prepared=grouped[sequence,slot,'prepare'];assert all(row[k]==prepared[k]for k in ['marked','closed'])and row['marked']!=row['closed']and min(int(row[k])for k in ['marked','closed'])>=3
   transitions+=2*count;checks_total+=72*count
   add(kind='close_range before exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='CLOSE_RANGE_UNSHARE|CLOSE_RANGE_CLOEXEC separates child file table while memory stays shared; child marks one duplicate, closes another, survives failed exec, then exec closes the marked slot; parent retains both original files while child reuses the slot for a character device')
   add(kind='close_range before exec',run=run,arm=arm,metric='new_checks',value=72*count)
 for metric,number in [('close_range_native_compiled_transitions',transitions),('close_range_checks',checks_total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-files-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='shared_files_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-close-range-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
