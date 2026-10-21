#!/usr/bin/env python3
"""Check surviving-thread versions after a thread-group leader exits."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('threadseal_report',Path(__file__).resolve().parents[1]/'threaded-sealed-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);pairs=parent_checks=worker_checks=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')};earlier={(int(v['sequence']),int(v['slot'])):v for v in table('threadseal-parents.csv')}
   parents=table('lastthread-parents.csv');workers=table('lastthread-workers.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in parents};worker_grouped={(int(v['sequence']),int(v['slot'])):v for v in workers}
   assert len(parents)==len(workers)==2*count and set(grouped)==set(worker_grouped)==keys
   assert {v['pid']for v in parents}==set(credentials)and len({v['tid']for v in workers})==len({v['tgid']for v in workers})==2*count
   for key,v in grouped.items():
    worker=worker_grouped[key];assert v['checks']=='16'and v['errors']=='0'and v['before_kb']==v['after_kb']=='8'
    assert worker['checks']=='24'and worker['errors']=='0'and worker['before_kb']==worker['after_kb']=='0'and worker['leader_state']=='Z'
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
    assert (worker['tgid'],worker['ppid'],worker['pgrp'],worker['uid'])==(v['child'],v['pid'],v['pgrp'],v['uid'])and worker['tid']!=worker['tgid']
   assert table('lastthread-audit.csv')==[dict(windows=str(count),participants='2',stages='6',errors='0')]
   pairs+=2*count;parent_checks+=32*count;worker_checks+=48*count
   add(kind='last surviving threads',run=run,arm=arm,metric='parent_worker_pairs',value=2*count,detail='child leader exits and is joined; worker confirms zombie leader before scratch/state operations; workers keep group versions, inherited seals and no parent locks; shared writes reach both parent groups while child private writes stay separate; parents drain child groups and preserve original values and locks')
   for metric,value in [('parent_checks',32*count),('worker_checks',48*count),('joined_zombie_leaders',2*count),('worker_metadata_changes_EPERM',4*count),('parent_locked_invalidation_EBUSY',2*count)]:add(kind='last surviving threads',run=run,arm=arm,metric=metric,value=value)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='last surviving threads',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uid_counts=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};selected=entries=0
    for key,worker in worker_grouped.items():
     parent=grouped[key];logical=policies.get((parent['pgrp'],int(parent['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==worker['tid']];uid_actual=[c for c in uid_counts if c['pid']==worker['tid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}and all(c['tgid']==worker['tgid']for c in actual)
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(c['tgid']==worker['tgid']and c['uid']==parent['uid']and int(c['calls'])>0 for c in uid_actual)
     for function,expected in [('__x64_sys_mmap',1),('__x64_sys_munmap',2)]:
      assert sum(int(c['calls'])for c in actual if c['function']==function)==expected
      assert sum(int(c['calls'])for c in uid_actual if slots[c['slot']]==(function,wanted))==expected
     selected+=1;entries+=sum(int(c['calls'])for c in actual)
    reader_entries=sum(int(v['calls'])for v in uid_counts if v['pid']==v['tgid']and v['tgid']in credentials and credentials[v['tgid']]['uid']==v['uid'])
    assert selected==8 and entries==24 and reader_entries>0
    add(kind='retained version calls',run=run,arm=arm,metric='lastthread_reader_entries',value=reader_entries,detail='reader TID equals TGID; both sets of worker calls excluded')
    add(kind='retained version calls',run=run,arm=arm,metric='lastthread_selected_workers',value=selected,detail='only assigned physical version3/4, recorded child TGID, parent, group and UID after leader exit')
    add(kind='retained version calls',run=run,arm=arm,metric='lastthread_worker_entries',value=entries,detail='one scratch mmap and two munmap requests per worker, including the inherited-seal EPERM refusal')
  assert base.table(raw/run,'native','lastthread-audit.csv')==base.table(raw/run,'compiled','lastthread-audit.csv')
 for metric,value in [('lastthread_parent_worker_pairs',pairs),('lastthread_parent_checks',parent_checks),('lastthread_worker_checks',worker_checks),('lastthread_checks',parent_checks+worker_checks),('lastthread_zombie_leaders',pairs),('lastthread_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 failure=raw/'leader-status-refusal'
 if failure.exists():
  for arm in ['native','compiled']:
   failed=base.table(failure,arm,'lastthread-workers.csv');assert len(failed)==2 and all(v['leader_state']=='Z'and v['checks']=='24'and v['errors']=='1'and v['before_kb']==v['after_kb']=='-1'for v in failed)
   add(kind='fixture oracle failure',run='leader-status-refusal',arm=arm,metric='failed_worker_accounting_queries',value=2,detail='dead leader has no mm: /proc/self/status omits VmLck; active /proc/thread-self/status repairs the oracle; raw failure retained')
  for row in rows:
   if row['kind']=='summary'and row['metric']=='total_kvm_boots':row['value']=str(int(row['value'])+2)
 add(kind='summary',metric='lastthread_failed_pair_kvm_boots',value=2 if failure.exists()else 0)
 retained=json.loads(gzip.decompress((raw/'retained-threadseal-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='threadseal_default_report_bytes_equal',value=1)
 diagnostic=raw/'undeclared-clock-reader-build-command.json.gz'
 if diagnostic.exists():
  original=json.loads(gzip.decompress(diagnostic.read_bytes()));assert original['rc']!=0 and "undeclared function 'now_ns'"in original['stderr']
  add(kind='host diagnostic',metric='reader_clock_name_build_failure',value=1,detail='reuse existing now() helper; no guest ran from the failed build')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-last-thread-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
