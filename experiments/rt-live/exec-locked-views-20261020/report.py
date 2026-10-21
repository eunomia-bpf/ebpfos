#!/usr/bin/env python3
"""Check exec releases child mappings and locks while retaining selected versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('lockfork_report',Path(__file__).resolve().parents[1]/'forked-locked-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);parents=children=checks=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   locked={(int(v['sequence']),int(v['slot'])):v for v in table('lockfork-parents.csv')};groups={}
   for label,expected in [('parents',19),('before',7),('after',13)]:
    values=table('lockexec-'+label+'.csv');keys={(i,s)for i in range(count)for s in range(2)}
    grouped={(int(v['sequence']),int(v['slot'])):v for v in values};assert len(values)==2*count and set(grouped)==keys
    for key,v in grouped.items():
     assert int(v['checks'])==expected and v['errors']=='0';parent=locked[key];credential=credentials[parent['pid']]
     assert (v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])
     if label=='parents':assert v['pid']==parent['pid']and v['before_kb']==v['after_kb']=='8'
     elif label=='before':assert v['before_kb']=='0'and v['locked_kb']=='8'
     else:assert v['before_kb']==v['after_kb']=='0'and v['old_map_refs']==v['new_map_refs']=='0'
    groups[label]=grouped
   assert len({v['pid']for v in groups['after'].values()})==2*count
   assert not {v['pid']for v in groups['after'].values()}&set(credentials)
   for key,v in groups['after'].items():
    before=groups['before'][key];parent=groups['parents'][key]
    assert all(v[k]==before[k]for k in ['pid','parent','pgrp','uid'])
    assert v['parent']==parent['pid']and v['pid']==parent['child']
   assert table('lockexec-audit.csv')==[dict(windows=str(count),participants='2',stages='4',errors='0')]
   parents+=2*count;children+=2*count;checks+=78*count
   add(kind='exec page locks',run=run,arm=arm,metric='parent_child_pairs',value=2*count,
       detail='child forks without page locks, locks two inherited views then execs; same PID/UID/pgrp retains its version while VmLck returns to zero and old/new file mappings vanish; fresh shared/private mappings work; parent locks and data survive')
   add(kind='exec page locks',run=run,arm=arm,metric='checks',value=78*count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((groups['parents'][sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='exec page locks',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=entries=0
    slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'};uid_counts=table('uid-counts.csv')
    for v in groups['after'].values():
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']];uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==v['pid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(c['version'])for c in actual}=={wanted}and {c['function']for c in actual}=={'__x64_sys_mmap','__x64_sys_munmap'}
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:assert sum(int(c['calls'])for c in actual if c['function']==function)==2
     assert len(uid_actual)==2 and all(c['uid']==v['uid']and c['pid']==v['pid']and c['calls']=='2'for c in uid_actual)
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     selected+=1;entries+=sum(int(c['calls'])for c in actual)
    assert selected==8 and entries==32
    add(kind='retained version calls',run=run,arm=arm,metric='exec_locked_selected_children',value=selected,
        detail='eight child PIDs keep physical version3/4 through exec under their recorded UID; each executes two compiled mmap and two munmap calls afterward; native/warm-up children have no selected entries')
    add(kind='retained version calls',run=run,arm=arm,metric='exec_locked_child_entries',value=entries)
  assert base.table(raw/run,'native','lockexec-audit.csv')==base.table(raw/run,'compiled','lockexec-audit.csv')
 for metric,value in [('exec_locked_parents',parents),('exec_locked_children',children),('exec_locked_checks',checks),('exec_locked_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-lockfork-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='forked_locked_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-exec-locked-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
