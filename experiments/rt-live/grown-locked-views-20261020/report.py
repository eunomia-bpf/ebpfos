#!/usr/bin/env python3
"""Check locked mapping growth, refusal and shrink under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('locksplit_report',Path(__file__).resolve().parents[1]/'split-locked-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);participants=checks=moves=refusals=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('locksplit-participants.csv')}
   values=table('lockgrow-participants.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in values};assert len(values)==2*count and set(grouped)==keys
   assert {v['pid']for v in values}==set(credentials)
   for key,v in grouped.items():
    assert v['checks']=='66'and v['errors']=='0'and v['before_kb']==v['after_kb']=='8'
    assert v['limit_bytes']=='65536'and int(v['inherited_limit_bytes'])>=65536
    assert all(v[k]==parents[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
   assert table('lockgrow-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   participants+=2*count;checks+=132*count;moves+=8*count;refusals+=4*count
   add(kind='grown page locks',run=run,arm=arm,metric='participants',value=2*count,
       detail='lower only the process soft lock limit to64KiB; failed growth leaves locked mappings and values intact; guarded shared/private pages move while growing to three pages, then shrink to one; accounting follows 8/16/24/32/24/16/12/8KiB; new shared pages cross groups and private copies stay separate')
   add(kind='grown page locks',run=run,arm=arm,metric='checks',value=132*count)
   add(kind='grown page locks',run=run,arm=arm,metric='successful_mremap_operations',value=8*count)
   add(kind='grown page locks',run=run,arm=arm,metric='growth_refused_at_lock_limit',value=4*count)
   add(kind='grown page locks',run=run,arm=arm,metric='inherited_memory_lock_soft_bytes',value=';'.join(sorted({v['inherited_limit_bytes']for v in values})),detail='fixture lowers soft limit to65536; hard limit unchanged; no limit raised')
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='grown page locks',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=0
    slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};uid_counts=table('uid-counts.csv')
    for v in values:
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==v['pid']and c['uid']==v['uid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(int(c['calls'])>0 and c['pid']==v['pid']for c in uid_actual);selected+=1
    assert selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='grown_locked_selected_participants',value=selected,
        detail='eight selected readers use only physical version3/4 under their recorded UID; seven additional mmap and five munmap calls each; mremap and locking remain L1 operations')
  assert base.table(raw/run,'native','lockgrow-audit.csv')==base.table(raw/run,'compiled','lockgrow-audit.csv')
 for metric,value in [('grown_locked_participants',participants),('grown_locked_checks',checks),('successful_locked_mremap_operations',moves),('growth_limit_refusals',refusals),('grown_locked_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-locksplit-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='split_locked_report_bytes_equal',value=1)
 failure=raw/'inherited-limit-receipt-observed-command.json.gz'
 if failure.exists():
  failed=json.loads(gzip.decompress(failure.read_bytes()));assert failed['rc']==1 and 'workload_not_ready'in failed['stderr']
  add(kind='fixture repair',metric='initial_inherited_limit_failure_pair',value=1,detail=str(failure)+'; native eightMiB, compiled unbounded; lower workload soft limits, leave runtime unchanged')
 failure=raw/'failure-directory-report-command.json.gz'
 if failure.exists():
  failed=json.loads(gzip.decompress(failure.read_bytes()));assert failed['rc']==1 and 'detached-views-20261020/report.py'in failed['stderr']
  add(kind='fixture repair',metric='failure_directory_report_collision',value=1,detail=str(failure)+'; scoped inherited-limit failure name avoids prior session-ID history')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-grown-locked-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
