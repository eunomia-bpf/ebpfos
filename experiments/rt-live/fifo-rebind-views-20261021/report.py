#!/usr/bin/env python3
"""Check FIFO inode and pathname lifetime under versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_async_report',Path(__file__).resolve().parents[1]/'pipe-async-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 if any(map(any,parent_extra_by_slot)):previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 else:previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'fifo-rebind.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-async.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='36'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert int(v['old_inode'])>0 and int(v['new_inode'])>0 and v['old_inode']!=v['new_inode']
    assert [v[k]for k in ['old_bytes','new_bytes','open_errno','missing_errno','empty_errno']]==['48','32','6','2','11']
   total+=2*count
   add(kind='FIFO inode and pathname lifetime',run=run,arm=arm,metric='checked_parent_fifo_sequences',value=2*count,detail='private FIFO ownership; held descriptors retain original inode across unlink and recreation; disjoint old/new queues preserve guarded bytes; writer alias and EOF remain independent; ENXIO/ENOENT/EAGAIN preserve state; both paths removed and original queues, file and flags survive')
   add(kind='FIFO inode and pathname lifetime',run=run,arm=arm,metric='new_checks',value=72*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','old_bytes','new_bytes','open_errno','missing_errno','empty_errno','value'])for v in base.table(raw/run,arm,'fifo-rebind.csv'))
  assert normalized('native')==normalized('compiled');add(kind='FIFO inode and pathname lifetime',run=run,metric='native_matching_fifo_records',value=2*count)
 for metric,number in [('fifo_rebind_native_compiled_parents',total),('fifo_rebind_checks',36*total),('fifo_rebind_inode_instances',2*total),('fifo_rebind_read_bytes',80*total),('fifo_rebind_ENXIO_operations',total),('fifo_rebind_EAGAIN_operations',3*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipeasync-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_async_default_report_bytes_equal',value=1)
 if (raw/'initial-host-start.json.gz').exists():
  initial=json.loads(gzip.decompress((raw/'initial-host-start.json.gz').read_bytes()));assert initial['shell_exit']==120 and initial['guest_launches']==0;add(kind='host preparation',metric='initial_host_start_failure',value=120,detail='shared disk exhausted before work directory or guest launch; retry after retiring archived generated build files')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-fifo-rebind-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
