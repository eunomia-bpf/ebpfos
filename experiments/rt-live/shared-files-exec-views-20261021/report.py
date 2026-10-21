#!/usr/bin/env python3
"""Check shared file tables, exec separation and retained process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('failed_report',Path(__file__).resolve().parents[1]/'failed-shared-mm-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=3+extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 phases={'prepare':6,'before':8,'failed':7,'new-mm':15,'live':7,'drained':5}
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')}
   children={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-before.csv')}
   records=table('shared-files.csv');keys={(i,s,p)for i in range(count)for s in [0,1]for p in phases};grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for key,row in grouped.items():
    sequence,slot,phase=key;parent=parents[sequence,slot];child=children[sequence,slot];wanted=child if phase in ['before','failed','new-mm']else parent
    assert row['checks']==str(phases[phase])and row['errors']=='0'
    assert all(row[k]==wanted[k]for k in ['pid','pgrp','uid'])and int(row['offset'])==(sequence*2+slot)*32
    prepared=grouped[sequence,slot,'prepare'];assert all(row[k]==prepared[k]for k in ['keep','clo','alias','closed'])
    assert len({int(row[k])for k in ['keep','clo','alias','closed']})==4 and min(int(row[k])for k in ['keep','clo','alias','closed'])>=3
   assert table('shared-files-audit.csv')==[dict(windows=str(count),participants='2',records=str(2*count),errors='0')]
   transitions+=2*count;checks_total+=96*count
   add(kind='shared file table exec',run=run,arm=arm,metric='parent_child_transitions',value=2*count,detail='CLONE_VM|CLONE_FILES; pre-exec close reaches parent; failed exec preserves table; successful exec closes flagged descriptor and privately replaces its slot; parent retains original regular file while child holds character device; file position and mapped writes remain shared')
   add(kind='shared file table exec',run=run,arm=arm,metric='new_checks',value=96*count)
  assert base.table(raw/run,'native','shared-files-audit.csv')==base.table(raw/run,'compiled','shared-files-audit.csv')
 for metric,number in [('shared_files_native_compiled_transitions',transitions),('shared_files_checks',checks_total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-failed-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='failed_exec_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-shared-files-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
