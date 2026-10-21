#!/usr/bin/env python3
"""Check refused fixed replacements under retained process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('lazyfork_report',Path(__file__).resolve().parents[1]/'lazy-locked-fork-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);participants_total=checks_total=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   earlier={(int(v['sequence']),int(v['slot'])):v for v in table('lazyfork-parents.csv')}
   participants=table('fixedperm-participants.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in participants}
   assert len(participants)==2*count and set(grouped)==keys and {v['pid']for v in participants}==set(credentials)
   for key,v in grouped.items():
    assert v['checks']=='45'and v['errors']=='0'and v['before_kb']==v['after_kb']=='8'
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
   assert table('fixedperm-audit.csv')==[dict(windows=str(count),participants='2',stages='6',errors='0')]
   participants_total+=2*count;checks_total+=90*count
   add(kind='fixed permissions',run=run,arm=arm,metric='participants',value=2*count,
       detail='failed fixed replacements preserve shared/private contents and locks; permitted private replacement drops old lock and private copies; shared aliases and original component state remain intact')
   for metric,value in [('checks',90*count),('read_only_shared_replacement_EACCES',4*count),('strict_synchronous_replacement_EOPNOTSUPP',2*count),('locked_invalidation_EBUSY',4*count),('permitted_private_fixed_replacements',2*count),('legacy_and_strict_shared_aliases',4*count)]:add(kind='fixed permissions',run=run,arm=arm,metric=metric,value=value)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='fixed permissions',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};uid_counts=table('uid-counts.csv');selected=0
    for key,v in grouped.items():
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']];uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==v['pid']and c['uid']==v['uid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     assert all(int(c['calls'])>0 and c['pid']==v['pid']for c in uid_actual);selected+=1
    assert selected==8
    entries=sum(int(v['calls'])for v in uid_counts if v['pid']==v['tgid']and v['tgid']in credentials and credentials[v['tgid']]['uid']==v['uid'])
    add(kind='retained version calls',run=run,arm=arm,metric='fixed_permission_observed_reader_uid_entries',value=entries,detail='only recorded reader PIDs under their assigned UID; excludes earlier root credentials and descendant PIDs')
    add(kind='retained version calls',run=run,arm=arm,metric='fixed_permission_selected_participants',value=selected,detail='nine extra mmap requests (including three refusals) and five munmap requests per participant; only assigned physical version3/4 and recorded UID')
  assert base.table(raw/run,'native','fixedperm-audit.csv')==base.table(raw/run,'compiled','fixedperm-audit.csv')
 for metric,value in [('fixed_permission_participants',participants_total),('fixed_permission_checks',checks_total),('fixed_permission_EACCES',2*participants_total),('fixed_permission_EOPNOTSUPP',participants_total),('fixed_permission_EBUSY',2*participants_total),('fixed_permission_successful_replacements',participants_total),('fixed_permission_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-lazyfork-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='lazy_locked_fork_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-fixed-permission-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
