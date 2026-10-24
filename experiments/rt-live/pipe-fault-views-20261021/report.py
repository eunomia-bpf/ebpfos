#!/usr/bin/env python3
"""Check pipe user-copy faults and kernel-buffer commit boundaries under versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_vector_report',Path(__file__).resolve().parents[1]/'pipe-vector-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-fault.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-vector.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']=='26'and v['errors']=='0'and int(v['value'])==100000*(key[0]+1)+key[1]+530000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['read_fault_errno','read_prefix_fault_errno','prefix_visible','read_partial','write_fault_errno','write_partial']]==['14','14','16','4096','14','4096']
   total+=2*count
   add(kind='faulting vectored pipe transfers',run=run,arm=arm,metric='checked_parent_fault_sequences',value=2*count,detail='first-vector faults preserve queue; fault within one kernel buffer exposes 16-byte user prefix with EFAULT and no consumption; later kernel-buffer faults return committed 4096-byte read/write prefixes; original payload, file and flags survive; private BSS permissions restore and inaccessible bytes stay zero')
   add(kind='faulting vectored pipe transfers',run=run,arm=arm,metric='new_checks',value=52*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','read_fault_errno','read_prefix_fault_errno','prefix_visible','read_partial','write_fault_errno','write_partial','value'])for v in base.table(raw/run,arm,'pipe-fault.csv'))
  assert normalized('native')==normalized('compiled');add(kind='faulting vectored pipe transfers',run=run,metric='native_matching_fault_records',value=2*count)
 for metric,number in [('pipe_fault_native_compiled_parents',total),('pipe_fault_checks',26*total),('pipe_fault_EFAULT_operations',3*total),('pipe_fault_visible_prefix_bytes',16*total),('pipe_fault_partial_read_bytes',4096*total),('pipe_fault_partial_write_bytes',4096*total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipevector-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_vector_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-fault-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
