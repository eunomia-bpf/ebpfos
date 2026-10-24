#!/usr/bin/env python3
"""Check vectored pipe ordering, short reads and guards under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_pressure_report',Path(__file__).resolve().parents[1]/'pipe-pressure-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-vector.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-pressure.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='19'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['read_full','read_prefix','read_tail','write_full','empty_errno']]==['32','17','15','32','11']
   total+=2*count
   add(kind='vectored pipe transfers',run=run,arm=arm,metric='checked_parent_vector_sequences',value=2*count,detail='unaligned vectors include zero-length entry; full scatter and gather preserve bytes; 17-byte prefix and short 15-byte tail preserve guards and unwritten suffix; EAGAIN and two zero-length operations leave original queue and file state unchanged')
   add(kind='vectored pipe transfers',run=run,arm=arm,metric='new_checks',value=38*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','read_full','read_prefix','read_tail','write_full','empty_errno','value'])for v in base.table(raw/run,arm,'pipe-vector.csv'))
  assert normalized('native')==normalized('compiled');add(kind='vectored pipe transfers',run=run,metric='native_matching_vector_records',value=2*count)
 for metric,number in [('pipe_vector_native_compiled_parents',total),('pipe_vector_checks',19*total),('pipe_vector_read_bytes',64*total),('pipe_vector_write_bytes',32*total),('pipe_vector_EAGAIN_operations',total),('pipe_vector_zero_length_operations',2*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipepressure-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_pressure_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-vector-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
