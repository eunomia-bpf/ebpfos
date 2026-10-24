#!/usr/bin/env python3
"""Check asynchronous pipe notifications under versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_endpoint_report',Path(__file__).resolve().parents[1]/'pipe-endpoint-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-async.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-endpoint.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='35'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert int(v['original_fd'])>=0 and int(v['alias_fd'])>=0 and v['original_fd']!=v['alias_fd']
    assert [v[k]for k in ['signal','band','notifications','read_bytes','signal_errno','owner_errno','quiet_errno']]==['40','65','4','96','22','22','11']
   total+=2*count
   add(kind='asynchronous pipe notifications',run=run,arm=arm,metric='checked_parent_async_sequences',value=2*count,detail='queued real-time notifications retain correct descriptor and band; aliases share asynchronous flag; notification follows surviving alias and owner changes; disabled or ownerless writes stay silent; invalid settings preserve owner/signal; all payloads and original signal, queue, file and descriptor state restore')
   add(kind='asynchronous pipe notifications',run=run,arm=arm,metric='new_checks',value=70*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','signal','band','notifications','read_bytes','signal_errno','owner_errno','quiet_errno','value'])for v in base.table(raw/run,arm,'pipe-async.csv'))
  assert normalized('native')==normalized('compiled');add(kind='asynchronous pipe notifications',run=run,metric='native_matching_async_records',value=2*count)
 for metric,number in [('pipe_async_native_compiled_parents',total),('pipe_async_checks',35*total),('pipe_async_consumed_notifications',4*total),('pipe_async_read_bytes',96*total),('pipe_async_invalid_settings',2*total),('pipe_async_silent_writes',2*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipeendpoint-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_endpoint_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-async-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
