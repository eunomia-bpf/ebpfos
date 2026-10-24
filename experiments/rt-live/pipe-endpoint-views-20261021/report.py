#!/usr/bin/env python3
"""Check pipe endpoint lifetime and SIGPIPE under versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_packet_report',Path(__file__).resolve().parents[1]/'pipe-packet-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-endpoint.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-packet.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='38'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['retained_events','buffered_hangup','drained_hangup','broken_events','write_errno','vector_errno','signals','read_bytes']]==['1','17','16','12','32','32','2','32']
   total+=2*count
   add(kind='pipe endpoint lifetime',run=run,arm=arm,metric='checked_parent_endpoint_sequences',value=2*count,detail='writer aliases postpone hangup; buffered bytes drain before EOF; reader aliases postpone EPIPE; scalar and vectored writes generate exactly two blocked and consumed SIGPIPE signals; zero-length write generates none; signal state, original queues, file and descriptor flags restore')
   add(kind='pipe endpoint lifetime',run=run,arm=arm,metric='new_checks',value=76*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','retained_events','buffered_hangup','drained_hangup','broken_events','write_errno','vector_errno','signals','read_bytes','value'])for v in base.table(raw/run,arm,'pipe-endpoint.csv'))
  assert normalized('native')==normalized('compiled');add(kind='pipe endpoint lifetime',run=run,metric='native_matching_endpoint_records',value=2*count)
 for metric,number in [('pipe_endpoint_native_compiled_parents',total),('pipe_endpoint_checks',38*total),('pipe_endpoint_EPIPE_operations',2*total),('pipe_endpoint_consumed_SIGPIPE',2*total),('pipe_endpoint_EOF_read_bytes',32*total),('pipe_endpoint_zero_length_operations',total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipepacket-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_packet_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-endpoint-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
