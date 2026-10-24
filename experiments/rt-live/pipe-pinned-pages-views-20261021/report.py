#!/usr/bin/env python3
"""Check pinned page identity across source mapping replacement and process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('fifo_rebind_report',Path(__file__).resolve().parents[1]/'fifo-rebind-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def shared_buffers(raw,add):
 parents=pairs=checks=0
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
def pinned_pages(raw,add):
 # The earlier shared-buffer protocol is checked above on these same executions.
 pinned_checks=pinned_pairs=mixed_windows=0;selected=entries=0
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   records=base.table(raw/run,arm,'pipe-pinned-pages.csv');grouped={(int(v['sequence']),int(v['slot'])):v for v in records}
   old={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'pipe-shared-buffers.csv')}
   assert len(records)==len(grouped)==2*count and set(grouped)==set(old)
   for key,v in grouped.items():
    assert v['errors']=='0'and v['checks']==str(23 if key[1]==0 else 25)
    assert all(v[k]==old[key][k]for k in ['pid','parent','pgrp','uid','child'])
    assert int(v['value'])==100000*(key[0]+1)+1930000
    assert [v[k]for k in ['pinned_bytes','duplicated_bytes','read_bytes','spliced_bytes','empty_errno','missing_errno']]==['4096','4096','17','4079','11','2']
   checked=sum(int(v['checks'])for v in records);pinned_checks+=checked;pinned_pairs+=count
   add(kind='pinned pipe pages',run=run,arm=arm,metric='shared_fifo_pairs',value=count,detail='source page pinned by vmsplice; supplying address unmapped and replaced with inaccessible different bytes; peer tee retains original page, reads 17-byte prefix and splices remaining 4079 bytes; destination offset/zero prefix, replacement/adjacent page guards, EOF, pathname removal and original queues survive')
   add(kind='pinned pipe pages',run=run,arm=arm,metric='new_checks',value=checked)
   if arm=='compiled':
    ancestors={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'concurrent-parents.csv')}
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in base.table(raw/run,arm,f'applications-{g}.csv')}
    mixed=sum({policies.get((ancestors[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='pinned pipe pages',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=base.table(raw/run,arm,'session-0/call-counts-pid.csv');uids=base.table(raw/run,arm,'uid-counts.csv')
    slots={v['slot']:(v['function'],int(v['version']))for v in base.table(raw/run,arm,'session-0/sample-attachments.csv')if v['rc']=='0'}
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in base.table(raw/run,arm,f'applications-{g}.csv')}
    ancestors={(int(v['sequence']),int(v['slot'])):v for v in base.table(raw/run,arm,'concurrent-parents.csv')}
    for key,v in grouped.items():
     wanted={0:0,1:3,2:4}[policies.get((ancestors[key]['pgrp'],key[0]),0)]
     actual=[c for c in counts if c['pid']==v['pid']];uid_actual=[c for c in uids if c['pid']==c['tgid']==v['pid']and c['uid']==v['uid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:
      total=sum(int(c['calls'])for c in actual if c['function']==function)
      assert total==(6 if key[1]==0 else 4) and total==sum(int(c['calls'])for c in uid_actual if slots[c['slot']]==(function,wanted))
     selected+=1;entries+=sum(int(c['calls'])for c in actual)
    assert selected==8 and entries==80
  def normalized(arm):return sorted(tuple(v[k]for k in ['sequence','slot','checks','errors','pinned_bytes','duplicated_bytes','read_bytes','spliced_bytes','empty_errno','missing_errno','value'])for v in base.table(raw/run,arm,'pipe-pinned-pages.csv'))
  assert normalized('native')==normalized('compiled')
  add(kind='pinned pipe pages',run=run,metric='native_matching_pinned_page_records',value=2*count)
 for metric,number in [('pinned_page_pairs',pinned_pairs),('pinned_page_mixed_version_windows',mixed_windows),('pinned_page_checks',pinned_checks),('pinned_page_source_bytes',4096*pinned_pairs),('pinned_page_selected_parents',selected),('pinned_page_observed_parent_entries',entries)]:add(kind='summary',metric=metric,value=number)
def report(raw,destination):
 previous.report(raw,destination,parent_extra_by_slot=((2,2),(0,0)))
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0])
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 shared_buffers(raw,add);pinned_pages(raw,add)
 for label in ['fiforebind','sharedpipe']:
  receipt=json.loads(gzip.decompress((raw/('retained-'+label+'-report-command.json.gz')).read_bytes()))
  assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric=label+'_default_report_bytes_equal',value=1)
 diagnostic=json.loads(gzip.decompress((raw/'shared-default-composition-check.json.gz').read_bytes()))
 assert diagnostic['kvm']is False and len(diagnostic['checks'])==2 and all(v['equal']for v in diagnostic['checks'])
 add(kind='fixture composition',metric='default_shared_pipe_text_and_rodata_unchanged',value=1,detail='host compilation diagnostic; unused composition hook preserves earlier executable sections')
 prepared=json.loads(gzip.decompress((raw/'initializers/functions.json.gz').read_bytes()))
 assert {(v['function'],v['reason'])for v in prepared}=={('inode_init_owner','image-link: 7'),('shmem_init_inode','native-entry: emitted_native_contract_argument_0')}
 for v in prepared:add(kind='initializer probe',metric=v['function'],value=0,detail=v['reason']+';host_preparation_only;not_published;'+str(raw/'initializers/functions.json.gz'))
 deferred=json.loads(gzip.decompress((raw/'initializers/deferred-iterator-closure.json.gz').read_bytes()))
 assert len(deferred)==5 and all(v['rc']==-13 for v in deferred)
 assert next(v for v in deferred if v['function']=='iov_iter_advance')['own_body_verdict']=='admitted'
 add(kind='deferred closure',metric='iterator_complete_component_admitted',value=0,detail='retained WK own-body success is not closure admission;pointer-provenance failures keep all five offers unpublished;no new KVM claim;'+str(raw/'initializers/deferred-iterator-closure.json.gz'))
 if (raw/'initial-host-space-failure.json.gz').exists():
  initial=json.loads(gzip.decompress((raw/'initial-host-space-failure.json.gz').read_bytes()))
  assert initial['kvm_boots_completed']==initial['guest_output_exports']==0 and initial['exit_status_available']is False
  assert(raw/'initial-incomplete-host-command.json.gz').stat().st_size==0
  add(kind='host preparation',metric='initial_incomplete_host_staging',value=1,detail='shared disk exhausted;command receipt empty;no exit status or completed guest output;regenerable guest staging moved to host scratch filesystem')
 if (raw/'initial-exact-counter-report-command.json.gz').exists():
  mismatch=json.loads(gzip.decompress((raw/'initial-exact-counter-report-command.json.gz').read_bytes()))
  assert mismatch['rc']==1 and 'shared-sighand-views'in mismatch['stderr']
  add(kind='report correction',metric='initial_counter_expectation_failure',value=1,detail='source producers add two mmap and two munmap calls;report now checks exact producer/consumer counts and original version/UID per participant')
 rechecks=list(raw.glob('retained-recheck-*-report-command.json.gz'))
 if not rechecks:rechecks=[p for p in raw.glob('retained-*-report-command.json.gz')if not p.name.startswith('retained-recheck-')]
 assert len(rechecks)==55
 for receipt in rechecks:
  checked=json.loads(gzip.decompress(receipt.read_bytes()));assert checked['rc']==0 and checked['equal']
 add(kind='fixture composition',metric='historical_default_reports_unchanged',value=len(rechecks),detail='earlier exact counters retain their defaults;new producer call counts are supplied explicitly by this report')
 add(kind='summary',metric='all_recorded_kvm_boots',value=6,detail='three separate native and compiled pairs')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
