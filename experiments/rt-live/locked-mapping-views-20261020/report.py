#!/usr/bin/env python3
"""Check locked mapping state and invalidation under retained process versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('fdclosed_report',Path(__file__).resolve().parents[1]/'descriptor-free-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 assert next(v for v in rows if v['metric']=='unprivileged_reader_entries')['value']=='4968'
 columns=list(rows[0]);participants=checks=refusals=mixed_windows=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   objects={(int(v['sequence']),int(v['slot'])):v for v in table('fdclosed-participants.csv')}
   intervals=table('locked-participants.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in intervals}
   assert len(intervals)==2*count and set(grouped)==keys
   assert {v['pid']for v in intervals}==set(credentials)
   for key,v in grouped.items():
    obj=objects[key];credential=credentials[v['pid']]
    assert v['checks']=='33'and v['errors']=='0'
    assert int(v['before_kb'])>=0 and int(v['locked_kb'])==int(v['before_kb'])+8 and v['after_kb']==v['before_kb']
    assert (v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])
    assert all(v[k]==obj[k]for k in ['pid','pgrp','uid'])
   assert table('locked-audit.csv')==[dict(windows=str(count),participants='2',stages='5',errors='0')]
   participants+=2*count;checks+=66*count;refusals+=6*count
   add(kind='locked mappings',run=run,arm=arm,metric='participants',value=2*count,
       detail='after all file descriptors close, lock one shared and one private page; locked invalidation returns EBUSY while unlocked aliases succeed; accounting rises by eight kB and returns; shared aliases and private copies retain all data')
   add(kind='locked mappings',run=run,arm=arm,metric='checks',value=66*count)
   add(kind='locked mappings',run=run,arm=arm,metric='locked_invalidation_refusals',value=6*count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_windows+=mixed
    add(kind='locked mappings',run=run,arm=arm,metric='windows_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=0
    for v in intervals:
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted};selected+=1
    assert selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='locked_mapping_selected_participants',value=selected,
        detail='eight selected CLI PIDs use exclusively physical version3/4; one extra mmap and one munmap call each; two descriptor-free pages are locked, checked and unlocked through L1 memory operations; warm-up/native cells have none')
  assert base.table(raw/run,'native','locked-audit.csv')==base.table(raw/run,'compiled','locked-audit.csv')
 for metric,value in [('locked_mapping_participants',participants),('locked_mapping_checks',checks),('locked_invalidation_refusals',refusals),('locked_windows_shared_by_different_compiled_versions',mixed_windows)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-fdclosed-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='descriptor_free_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-locked-mapping-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
