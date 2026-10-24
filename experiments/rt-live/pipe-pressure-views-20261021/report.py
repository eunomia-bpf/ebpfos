#!/usr/bin/env python3
"""Check backpressure and short pipe transfers under retained process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_refusal_report',Path(__file__).resolve().parents[1]/'pipe-refusal-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=checks=filled=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-pressure.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-refusal.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    capacity=int(v['capacity']);assert capacity>=4096 and capacity%4096==0
    assert int(v['checks'])==2*(capacity//4096)+27 and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['write_errno','tee_errno','splice_errno']]==['11']*3 and v['short_tee_bytes']==v['short_splice_bytes']=='32'
    checks+=int(v['checks']);filled+=capacity
   total+=2*count
   add(kind='pipe backpressure and short transfers',run=run,arm=arm,metric='checked_parent_pressure_sequences',value=2*count,detail='full destination rejects write/tee/splice with EAGAIN and preserves both queues; draining a slot permits a partial tee at the tail; two 64-byte requests return 32; bytes, file guards, current offset, size and descriptor flags survive; original stream remains available')
   add(kind='pipe backpressure and short transfers',run=run,arm=arm,metric='new_checks',value=sum(int(v['checks'])for v in records))
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','capacity','write_errno','tee_errno','splice_errno','short_tee_bytes','short_splice_bytes','value'])for v in base.table(raw/run,arm,'pipe-pressure.csv'))
  assert normalized('native')==normalized('compiled');add(kind='pipe backpressure and short transfers',run=run,metric='native_matching_pressure_records',value=2*count)
 for metric,number in [('pipe_pressure_native_compiled_parents',total),('pipe_pressure_checks',checks),('pipe_pressure_filled_bytes',filled),('pipe_pressure_EAGAIN_operations',3*total),('pipe_pressure_short_operations',2*total),('pipe_pressure_short_bytes',64*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-piperefusal-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_refusal_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-pressure-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
