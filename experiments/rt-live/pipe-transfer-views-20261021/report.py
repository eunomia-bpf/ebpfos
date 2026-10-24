#!/usr/bin/env python3
"""Check pipe duplication and explicit-offset transfers under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_exec_report',Path(__file__).resolve().parents[1]/'pipe-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-transfer.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-exec.csv')if v['phase']=='parent'}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='33'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
   total+=2*count
   add(kind='pipe duplication and explicit-offset transfer',run=run,arm=arm,metric='checked_parent_transfers',value=2*count,detail='tee preserves source bytes while duplicate drains independently; two half splices consume source into explicit file offsets; guards, file position and size survive; file-to-pipe restores original stream and temporary descriptors close')
   add(kind='pipe duplication and explicit-offset transfer',run=run,arm=arm,metric='new_checks',value=66*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','value'])for v in base.table(raw/run,arm,'pipe-transfer.csv'))
  assert normalized('native')==normalized('compiled');add(kind='pipe duplication and explicit-offset transfer',run=run,metric='native_matching_transfer_records',value=2*count)
 for metric,number in [('pipe_transfer_native_compiled_parents',total),('pipe_transfer_checks',33*total),('pipe_transfer_duplicated_words',4*total),('pipe_transfer_moved_words',8*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipeexec-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_exec_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-transfer-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
