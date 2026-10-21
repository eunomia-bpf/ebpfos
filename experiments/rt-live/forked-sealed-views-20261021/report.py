#!/usr/bin/env python3
"""Check inherited seals, child private copies and retained process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('sealmap_report',Path(__file__).resolve().parents[1]/'sealed-mapping-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);pairs=parent_checks=child_checks=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')};earlier={(int(v['sequence']),int(v['slot'])):v for v in table('sealmap-participants.csv')}
   parents=table('sealchild-parents.csv');children=table('sealchild-children.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in parents};child_grouped={(int(v['sequence']),int(v['slot'])):v for v in children}
   assert len(parents)==len(children)==2*count and set(grouped)==set(child_grouped)==keys
   assert {v['pid']for v in parents}==set(credentials)and len({v['pid']for v in children})==2*count
   for key,v in grouped.items():
    child=child_grouped[key];assert v['checks']=='18'and v['errors']=='0'and v['before_kb']==v['after_kb']=='8'
    assert child['checks']=='19'and child['errors']=='0'and child['before_kb']==child['after_kb']=='0'
    assert all(v[k]==earlier[key][k]for k in ['pid','pgrp','uid'])
    assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
    assert (child['pid'],child['ppid'],child['pgrp'],child['uid'])==(v['child'],v['pid'],v['pgrp'],v['uid'])
   assert table('sealchild-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   pairs+=2*count;parent_checks+=36*count;child_checks+=38*count
   add(kind='forked sealed aliases',run=run,arm=arm,metric='parent_child_pairs',value=2*count,detail='child inherits seals and no locks; protection/removal/fixed replacement/move fail EPERM; child private writes stay separate while shared writes cross both parent groups; parents drain children and restore original state and locks')
   for metric,value in [('parent_checks',36*count),('child_checks',38*count),('child_metadata_changes_EPERM',8*count),('parent_locked_invalidation_EBUSY',2*count)]:add(kind='forked sealed aliases',run=run,arm=arm,metric=metric,value=value)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count));assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='forked sealed aliases',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};uid_counts=table('uid-counts.csv');selected=child_selected=child_entries=0
    for key,v in grouped.items():
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     for label,person in [('parent',v),('child',child_grouped[key])]:
      actual=[c for c in counts if c['pid']==person['pid']];uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==person['pid']and c['uid']==person['uid']]
      if not wanted:assert not actual and not uid_actual;continue
      assert {int(c['version'])for c in actual}=={wanted}
      assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
      assert all(int(c['calls'])>0 and c['pid']==person['pid']for c in uid_actual)
      if label=='parent':selected+=1
      else:
       child_selected+=1;child_entries+=sum(int(c['calls'])for c in actual)
       for function in ['__x64_sys_mmap','__x64_sys_munmap']:assert sum(int(c['calls'])for c in actual if c['function']==function)>=2
    assert selected==child_selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='sealed_fork_selected_parents',value=selected,detail='one extra control mmap and munmap per reader; only assigned physical version3/4 under recorded UID')
    add(kind='retained version calls',run=run,arm=arm,metric='sealed_fork_selected_children',value=child_selected,detail='two mmap and two munmap requests per child, including EPERM refusals; assigned physical version3/4 and UID inherited across fork')
    add(kind='retained version calls',run=run,arm=arm,metric='sealed_fork_child_observed_entries',value=child_entries,detail='counted separately from the earlier reader-only aggregate')
  assert base.table(raw/run,'native','sealchild-audit.csv')==base.table(raw/run,'compiled','sealchild-audit.csv')
 for metric,value in [('sealed_fork_parent_child_pairs',pairs),('sealed_fork_parent_checks',parent_checks),('sealed_fork_child_checks',child_checks),('sealed_fork_checks',parent_checks+child_checks),('sealed_fork_child_metadata_refusals',4*pairs),('sealed_fork_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-sealmap-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal'];add(kind='fixture composition',metric='sealed_mapping_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-forked-sealed-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
