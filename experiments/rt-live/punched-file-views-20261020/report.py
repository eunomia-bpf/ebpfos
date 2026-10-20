#!/usr/bin/env python3
"""Check punched shared pages, retained private copies and paired prices."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('resize_report',Path(__file__).resolve().parents[1]/'resized-file-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 for row in rows:
  if row['metric']=='retained_seal_application_build_rc':row['metric']='retained_resize_application_build_rc'
 columns=list(rows[0]);participants=checks=whole=partial=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   files=table('punch-files.csv');assert len(files)==count
   assert {int(v['sequence'])for v in files}==set(range(count))
   assert len({(v['device'],v['inode'])for v in files})==count
   by_file={int(v['sequence']):v for v in files}
   for v in files:
    assert (v['bytes'],v['errors'])==('12288','0')
    sequence=int(v['sequence'])
    for field,delta in [('first',0),('middle',5000),('last',3000)]:
     assert [int(v[field+'0']),int(v[field+'1'])]==[100000*(sequence+1)+i+delta for i in range(2)]
   writes=table('punch-writes.csv');assert len(writes)==2*count
   assert {(int(v['sequence']),int(v['slot']))for v in writes}=={(i,s)for i in range(count)for s in range(2)}
   assert {v['pid']for v in writes}==set(credentials)
   by_window={}
   for v in writes:
    sequence,slot=int(v['sequence']),int(v['slot'])
    assert (v['errors'],int(v['partial']),int(v['checks']))==('0',sequence%2,35 if slot==0 else 31)
    assert (v['uid'],v['pgrp'])==(credentials[v['pid']]['uid'],credentials[v['pid']]['pgrp'])
    assert (v['device'],v['inode'])==(by_file[sequence]['device'],by_file[sequence]['inode'])
    by_window.setdefault(sequence,[]).append(v)
   assert table('punch-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   assert table('punch-file-audit.csv')==[dict(windows=str(count),bytes='12288',errors='0')]
   participants+=2*count;checks+=66*count;whole+=(count+1)//2;partial+=count//2
   add(kind='shared hole punch',run=run,arm=arm,metric='participant_cases',value=2*count,
       detail='same memfd and unchanged three-page size; alternate whole middle-page/eight-byte punches; shared/readonly aliases follow zeroed bytes; both private COW copies retain old contents through shared refill; first/last pages retained')
   add(kind='shared hole punch',run=run,arm=arm,metric='punch_checks',value=66*count)
   add(kind='shared hole punch',run=run,arm=arm,metric='whole_page_windows',value=(count+1)//2)
   add(kind='shared hole punch',run=run,arm=arm,metric='partial_page_windows',value=count//2)
   add(kind='shared hole punch',run=run,arm=arm,metric='missing_KEEP_SIZE_EOPNOTSUPP',value=count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies[(v['pgrp'],i)]for v in pair}=={1,2}for i,pair in by_window.items()if i)
    assert mixed==(2 if run=='receipt-observed'else 64)
    add(kind='shared hole punch',run=run,arm=arm,metric='mixed_view_windows',value=mixed,
        detail='different already-linked mmap/munmap views3/4; fixed layouts and inherited file authority')
  for name in ('punch-audit.csv','punch-file-audit.csv'):
   assert base.table(raw/run,'native',name)==base.table(raw/run,'compiled',name)
 for metric,value in [('punch_participants',participants),('punch_checks',checks),('whole_page_windows',whole),('partial_page_windows',partial)]:
  add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-resize-report-command.json.gz').read_bytes()))
 assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_resize_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,default=Path('results/rt-punched-file-views-20261020-01'))
 p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
