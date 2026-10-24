#!/usr/bin/env python3
"""Check duplicate descriptor lifetime across descendant exec under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipe_flags_report',Path(__file__).resolve().parents[1]/'pipe-flags-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,child_extra_calls=(1,1),parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=words_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   old={(int(v['sequence']),int(v['slot']),v['phase']):v for v in table('pipe-flags.csv')}
   records=table('pipe-exec.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in ['before','after','parent']}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for sequence in range(count):
    for slot in [0,1]:
     before=grouped[sequence,slot,'before'];after=grouped[sequence,slot,'after'];parent=grouped[sequence,slot,'parent'];child_old=old[sequence,slot,'child'];parent_old=old[sequence,slot,'parent']
     assert before['checks']=='6'and after['checks']=='14'and parent['checks']=='9'and before['errors']==after['errors']==parent['errors']=='0'
     assert all(before[k]==after[k]==child_old[k]for k in ['pid','parent','pgrp','uid'])and before['child']==after['child']=='0'
     assert all(parent[k]==parent_old[k]for k in ['pid','parent','pgrp','uid','child'])and parent['child']==before['pid']
     assert all(before[k]==after[k]for k in ['read_fd','write_fd','read_copy','write_copy'])and len({int(before[k])for k in ['read_fd','write_fd','read_copy','write_copy']})==4
     assert int(before['read_copy'])>=0 and int(before['write_copy'])>=0 and all(parent[k]==before[k]for k in ['read_fd','write_fd'])and parent['read_copy']==parent['write_copy']=='-1'
     assert int(before['value'])==int(after['value'])==int(parent['value'])==100000*(sequence+1)+slot+530000
   transitions+=2*count;checks_total+=58*count;words_total+=8*count
   add(kind='pipe duplicates across descendant exec',run=run,arm=arm,metric='descendant_exec_transitions',value=2*count,detail='marked read duplicate closes on exec and unmarked writer survives; new image maps a private page and sends four ordered words through retained writer; parent keeps its descriptors, restored status and old shared value, then consumes tail message')
   add(kind='pipe duplicates across descendant exec',run=run,arm=arm,metric='new_checks',value=58*count)
   if arm=='compiled'and run=='receipt-observed':
    entries=[v for v in rows if v['metric']=='pipe_flags_child_entries'];assert len(entries)==1 and entries[0]['value']=='32'
    add(kind='retained version calls',run=run,arm=arm,metric='pipe_exec_child_entries',value=32,detail='eight selected descendants retain versions 3/4 and original UIDs across exec; two mmap and two munmap entries per PID span both images')
  def normalized(arm):return sorted(tuple(v[k]for k in ['phase','sequence','slot','checks','errors','value'])for v in base.table(raw/run,arm,'pipe-exec.csv'))
  assert normalized('native')==normalized('compiled');add(kind='pipe duplicates across descendant exec',run=run,metric='native_matching_descriptor_exec_phase_records',value=6*count)
 for metric,number in [('pipe_exec_native_compiled_transitions',transitions),('pipe_exec_checks',checks_total),('pipe_exec_tail_words',words_total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-pipeflags-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='pipe_flags_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
