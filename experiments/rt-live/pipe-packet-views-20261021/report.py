#!/usr/bin/env python3
"""Check packet boundaries and pipe mode changes under versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_fault_report',Path(__file__).resolve().parents[1]/'pipe-fault-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-packet.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-fault.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='28'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['packet_prefix','packet_next','stream_prefix','stream_tail','large_prefix','large_tail','discarded_bytes','empty_errno']]==['8','24','8','16','17','32','4095','11']
   total+=2*count
   add(kind='packet and stream pipe transitions',run=run,arm=arm,metric='checked_parent_packet_sequences',value=2*count,detail='shared writer aliases retain O_DIRECT; short packet reads discard only packet tails; queued packet boundaries survive switch to stream mode; large writes split into 4096/32-byte packets; byte guards, original queue, file and restored descriptor flags survive')
   add(kind='packet and stream pipe transitions',run=run,arm=arm,metric='new_checks',value=56*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','packet_prefix','packet_next','stream_prefix','stream_tail','large_prefix','large_tail','discarded_bytes','empty_errno','value'])for v in base.table(raw/run,arm,'pipe-packet.csv'))
  assert normalized('native')==normalized('compiled');add(kind='packet and stream pipe transitions',run=run,metric='native_matching_packet_records',value=2*count)
 for metric,number in [('pipe_packet_native_compiled_parents',total),('pipe_packet_checks',28*total),('pipe_packet_discarded_bytes',4095*total),('pipe_packet_read_bytes',113*total),('pipe_packet_write_bytes',4208*total),('pipe_packet_EAGAIN_operations',total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipefault-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_fault_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-packet-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
