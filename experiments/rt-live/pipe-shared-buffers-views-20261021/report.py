#!/usr/bin/env python3
"""Check shared pipe buffers between groups running retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('fifo_rebind_report',Path(__file__).resolve().parents[1]/'fifo-rebind-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);parents=0;pairs=0;checks=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-shared-buffers.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'fifo-rebind.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['checks']==str(30 if key[1]==0 else 26)and v['errors']=='0'
    assert int(v['value'])==100000*(key[0]+1)+1830000
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert [v[k]for k in ['source_bytes','duplicated_bytes','spliced_bytes','empty_errno','missing_errno']]==['32','48','32','11','2']
   parents+=2*count;pairs+=count;checks+=56*count
   add(kind='cross-group pipe buffers',run=run,arm=arm,metric='shared_fifo_pairs',value=count,detail='two process groups share one FIFO; tee duplicates page references without consuming source; splice drains source into a private pipe and a distinct file; partial duplicate reads retain both suffix references; guards, positions, sizes and original queues survive; endpoints close and source path disappears')
   add(kind='cross-group pipe buffers',run=run,arm=arm,metric='new_checks',value=56*count)
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','source_bytes','duplicated_bytes','spliced_bytes','empty_errno','missing_errno','value'])for v in base.table(raw/run,arm,'pipe-shared-buffers.csv'))
  assert normalized('native')==normalized('compiled')
  add(kind='cross-group pipe buffers',run=run,metric='native_matching_shared_fifo_records',value=2*count)
 for metric,number in [('shared_pipe_native_compiled_parents',parents),('shared_pipe_native_compiled_pairs',pairs),('shared_pipe_checks',checks),('shared_pipe_source_bytes',32*pairs),('shared_pipe_duplicate_reference_bytes',48*pairs),('shared_pipe_spliced_bytes',32*pairs)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-fiforebind-report-command.json.gz').read_bytes()))
 assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='fifo_rebind_default_report_bytes_equal',value=1)
 default=json.loads(gzip.decompress((raw/'fifo-default-composition-check.json.gz').read_bytes()))
 assert default['kvm']is False and len(default['checks'])==2 and all(v['equal']for v in default['checks'])
 add(kind='fixture composition',metric='default_fifo_text_and_rodata_unchanged',value=1,detail='host compilation diagnostic; unused composition hook leaves original text and constant data byte-identical')
 for arm in ('native','compiled'):
  records=base.table(raw/'initial-group-mismatch',arm,'pipe-shared-buffers.csv');assert not records
  text=gzip.decompress((raw/'initial-group-mismatch'/arm/'sqlite-errors.log.gz').read_bytes()).decode()
  assert 'shared FIFO retains type permissions and group'in text
  assert (raw/'initial-group-mismatch'/(arm+'-command.json.gz')).exists()
  add(kind='initial group counterexample',arm=arm,metric='kvm_boot',value=1,detail='FIFO inherited primary group; source now assigns the common group explicitly before either process transfers data; permission check retained')
 add(kind='summary',metric='all_recorded_kvm_boots',value=8,detail='two initial group-mismatch boots plus six final native/compiled boots')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-shared-buffers-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
