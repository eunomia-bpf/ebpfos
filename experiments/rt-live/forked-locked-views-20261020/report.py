#!/usr/bin/env python3
"""Check inherited versions, independent lock accounting and forked shared/private state."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('locked_report',Path(__file__).resolve().parents[1]/'locked-mapping-views-20261020/report.py')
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
   locked={(int(v['sequence']),int(v['slot'])):v for v in table('locked-participants.csv')}
   groups={}
   for label,expected in [('parents',23),('children',28)]:
    values=table('lockfork-'+label+'.csv');keys={(i,s)for i in range(count)for s in range(2)}
    grouped={(int(v['sequence']),int(v['slot'])):v for v in values};assert len(values)==2*count and set(grouped)==keys
    for key,v in grouped.items():
     assert int(v['checks'])==expected and v['errors']=='0';parent=locked[key];credential=credentials[parent['pid']]
     assert (v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])
     if label=='parents':assert v['pid']==parent['pid']and v['before_kb']==v['after_kb']=='8'
     else:assert v['before_kb']==v['after_kb']=='0'and v['locked_kb']=='8'
    groups[label]=grouped
   assert len({v['pid']for v in groups['children'].values()})==2*count
   assert not {v['pid']for v in groups['children'].values()}&set(credentials)
   for key,v in groups['children'].items():assert v['parent']==groups['parents'][key]['pid']and v['pid']==groups['parents'][key]['child']
   assert table('lockfork-audit.csv')==[dict(windows=str(count),participants='2',stages='4',errors='0')]
   parents+=2*count;children+=2*count;checks+=102*count
   add(kind='forked page locks',run=run,arm=arm,metric='parent_child_pairs',value=2*count,
       detail='children inherit descriptor-free mappings but no page locks; child lock/unlock leaves parent accounting unchanged; child shared writes reach both groups while private writes remain separate; children restore shared values and exit before parent unlock')
   add(kind='forked page locks',run=run,arm=arm,metric='checks',value=102*count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((groups['parents'][sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='forked page locks',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=entries=0
    slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'}
    uid_counts=table('uid-counts.csv')
    for key,v in groups['children'].items():
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     assert {c['function']for c in actual}=={'__x64_sys_mmap','__x64_sys_munmap'}
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:assert sum(int(c['calls'])for c in actual if c['function']==function)==1
     uid_actual=[c for c in uid_counts if c['pid']==c['tgid']and c['tgid']==v['pid']]
     assert len(uid_actual)==2 and all(c['uid']==v['uid']and c['pid']==v['pid']and c['calls']=='1'for c in uid_actual)
     assert {slots[c['slot']]for c in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}
     selected+=1;entries+=sum(int(c['calls'])for c in actual)
    assert selected==8 and entries==16
    add(kind='retained version calls',run=run,arm=arm,metric='forked_locked_selected_children',value=selected,
        detail='eight child PIDs inherit their parent physical version3/4; each executes exactly one compiled mmap and one compiled munmap; native/warm-up cells have no selected child entries')
    add(kind='retained version calls',run=run,arm=arm,metric='forked_locked_child_entries',value=entries)
  assert base.table(raw/run,'native','lockfork-audit.csv')==base.table(raw/run,'compiled','lockfork-audit.csv')
 for metric,value in [('forked_locked_parents',parents),('forked_locked_children',children),('forked_locked_checks',checks),('forked_locked_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 initial_path=raw/'initial-report-command.json.gz'
 if initial_path.exists():
  initial=json.loads(gzip.decompress(initial_path.read_bytes()))
  add(kind='earlier report failure',metric='reader_child_aggregate_assumption_removed',value=initial['rc'],detail='host report mistook the reader PID aggregate for readers plus descendants; child UID and version counts are extracted separately; no KVM failure')
 retained=json.loads(gzip.decompress((raw/'retained-locked-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='locked_mapping_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-forked-locked-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
