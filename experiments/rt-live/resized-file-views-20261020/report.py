#!/usr/bin/env python3
"""Check mapping invalidation, regrowth, retained controls and paired prices."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('seal_report',Path(__file__).resolve().parents[1]/'sealed-file-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
base=previous.base
def report(raw,destination):
 previous.report(raw,destination,initial_build_failure=False)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);participants=checks=faults=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   files=table('resize-files.csv');assert len(files)==count
   assert {int(v['sequence'])for v in files}==set(range(count))
   assert len({(v['device'],v['inode'])for v in files})==count
   by_file={int(v['sequence']):v for v in files}
   for v in files:
    assert (v['bytes'],v['errors'])==('8192','0')
    sequence=int(v['sequence'])
    assert [int(v['first0']),int(v['first1'])]==[100000*(sequence+1)+i for i in range(2)]
    assert [int(v['tail0']),int(v['tail1'])]==[100000*(sequence+1)+i+2000 for i in range(2)]
   writes=table('resize-writes.csv');assert len(writes)==2*count
   assert {(int(v['sequence']),int(v['slot']))for v in writes}=={(i,s)for i in range(count)for s in range(2)}
   assert {v['pid']for v in writes}==set(credentials)
   by_window={}
   for v in writes:
    sequence,slot=int(v['sequence']),int(v['slot'])
    assert (v['errors'],v['faults'],int(v['checks']))==('0','3',28 if slot==0 else 26)
    assert (v['uid'],v['pgrp'])==(credentials[v['pid']]['uid'],credentials[v['pid']]['pgrp'])
    assert (v['device'],v['inode'])==(by_file[sequence]['device'],by_file[sequence]['inode'])
    by_window.setdefault(sequence,[]).append(v)
   assert table('resize-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   assert table('resize-file-audit.csv')==[dict(windows=str(count),bytes='8192',errors='0')]
   participants+=2*count;checks+=54*count;faults+=6*count
   add(kind='shared shrink and grow',run=run,arm=arm,metric='participant_cases',value=2*count,
       detail='same memfd shrinks while both groups retain shared, readonly and private COW aliases; tail reads SIGBUS; regrowth discards old bytes and private COW pages; both groups then publish checked new bytes')
   add(kind='shared shrink and grow',run=run,arm=arm,metric='expected_SIGBUS_children_drained',value=6*count)
   add(kind='shared shrink and grow',run=run,arm=arm,metric='resize_checks',value=54*count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies[(v['pgrp'],i)]for v in pair}=={1,2}for i,pair in by_window.items()if i)
    assert mixed==(2 if run=='receipt-observed'else 64)
    add(kind='shared shrink and grow',run=run,arm=arm,metric='mixed_view_windows',value=mixed,
        detail='different already-linked mmap/munmap views3/4; fixed layouts; all fault-probe children waited before regrowth')
  for name in ('resize-audit.csv','resize-file-audit.csv'):
   assert base.table(raw/run,'native',name)==base.table(raw/run,'compiled',name)
 for metric,value in [('resize_participants',participants),('resize_checks',checks),('SIGBUS_children_drained',faults)]:
  add(kind='summary',metric=metric,value=value)
 name='retained-application-build-command.json.gz'
 assert json.loads(gzip.decompress((raw/name).read_bytes()))['rc']==0
 add(kind='fixture composition',metric='retained_seal_application_build_rc',value=0)
 retained=json.loads(gzip.decompress((raw/'retained-seal-report-command.json.gz').read_bytes()))
 assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_seal_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,default=Path('results/rt-resized-file-views-20261020-01'))
 p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
