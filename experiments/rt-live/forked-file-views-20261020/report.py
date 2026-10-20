#!/usr/bin/env python3
"""Check shared/private fork behavior and actual inherited-version entries."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('punch_report',Path(__file__).resolve().parents[1]/'punched-file-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 for row in rows:
  if row['metric']=='retained_resize_application_build_rc':row['metric']='retained_punch_application_build_rc'
 columns=list(rows[0]);participants=checks=children=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   files=table('fork-files.csv');assert len(files)==count
   assert {int(v['sequence'])for v in files}==set(range(count))
   assert len({(v['device'],v['inode'])for v in files})==count
   by_file={int(v['sequence']):v for v in files}
   for v in files:
    assert (v['bytes'],v['errors'])==('4096','0')
    assert [int(v['first0']),int(v['first1'])]==[100000*(int(v['sequence'])+1)+i+5000 for i in range(2)]
   parents=table('fork-parents.csv');offspring=table('fork-children.csv')
   keys={(i,s)for i in range(count)for s in range(2)}
   by_parent={(int(v['sequence']),int(v['slot'])):v for v in parents}
   by_child={(int(v['sequence']),int(v['slot'])):v for v in offspring}
   assert len(parents)==len(offspring)==2*count and set(by_parent)==set(by_child)==keys
   assert {v['pid']for v in parents}==set(credentials)
   assert not {v['pid']for v in offspring}&set(credentials)
   for key,parent in by_parent.items():
    child=by_child[key];file=by_file[key[0]];credential=credentials[parent['pid']]
    assert parent['relative']==child['pid']and child['relative']==parent['pid']
    assert parent['checks']=='20'and child['checks']=='14'
    for v in (parent,child):
     assert v['errors']=='0'
     assert (v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])
     assert (v['device'],v['inode'])==(file['device'],file['inode'])
   assert table('fork-audit.csv')==[dict(windows=str(count),participants='4',stages='5',errors='0')]
   assert table('fork-file-audit.csv')==[dict(windows=str(count),bytes='4096',errors='0')]
   participants+=4*count;checks+=68*count;children+=2*count
   add(kind='fork shared state',run=run,arm=arm,metric='participants',value=4*count,
       detail='two parent/child pairs; same inherited memfd and process group; child maps two fresh aliases, shared writes visible across groups, parent/child private copies isolated; both children reaped before parent refill')
   add(kind='fork shared state',run=run,arm=arm,metric='checks',value=68*count)
   add(kind='fork shared state',run=run,arm=arm,metric='children_drained',value=2*count)
   if arm=='compiled'and run=='receipt-observed':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    counts=table('session-0/call-counts-pid.csv');entries=witnesses=0
    for v in offspring:
     sequence=int(v['sequence']);logical=policies.get((v['pgrp'],sequence),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     for function,expected in [('__x64_sys_mmap',2),('__x64_sys_munmap',6)]:
      assert sum(int(c['calls'])for c in actual if c['function']==function)==expected
     entries+=8;witnesses+=1
    assert entries==64 and witnesses==8
    add(kind='inherited version calls',run=run,arm=arm,metric='fork_child_compiled_entries',value=entries,
        detail='eight child PIDs: exactly two mmap and six munmap calls each in the inherited physical version3/4; warm-up/native children have none')
  for name in ('fork-audit.csv','fork-file-audit.csv'):assert base.table(raw/run,'native',name)==base.table(raw/run,'compiled',name)
 for metric,value in [('fork_participants',participants),('fork_checks',checks),('fork_children_drained',children)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-punch-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_punch_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-forked-file-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
