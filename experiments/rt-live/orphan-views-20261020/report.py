#!/usr/bin/env python3
"""Check inherited versions after immediate parents exit and children are adopted."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('detached_report',Path(__file__).resolve().parents[1]/'detached-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 for row in rows:
  if row['metric']=='retained_permission_application_build_rc':row['metric']='retained_detached_application_build_rc'
  if row['metric']=='kvm_boots':row['metric']='completed_kvm_boots'
 columns=list(rows[0]);participants=checks=children=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   files={int(v['sequence']):v for v in table('exec-files.csv')}
   parents=table('orphan-parents.csv');offspring=table('orphan-children.csv')
   keys={(i,s)for i in range(count)for s in range(2)}
   by_parent={(int(v['sequence']),int(v['slot'])):v for v in parents}
   by_child={(int(v['sequence']),int(v['slot'])):v for v in offspring}
   assert len(parents)==len(offspring)==2*count and set(by_parent)==set(by_child)==keys
   assert {v['pid']for v in parents}==set(credentials)
   assert not {v['pid']for v in offspring}&set(credentials)
   assert len({v['sid']for v in offspring})==2*count
   for key,parent in by_parent.items():
    child=by_child[key];file=files[key[0]];credential=credentials[parent['pid']]
    assert parent['relative']==child['pid']and child['relative']==parent['pid']
    assert parent['checks']=='22'and child['checks']=='18'
    assert child['pid']==child['sid']==child['pgrp']and child['pgrp']!=parent['pgrp']and child['sid']!=parent['sid']
    assert child['old_pgrp']==parent['pgrp']==parent['old_pgrp']==credential['pgrp']
    assert child['old_sid']==parent['sid']==parent['old_sid']and int(parent['sid'])>=0
    assert child['mediator']==parent['mediator']and int(child['adopter'])>0
    assert child['adopter']not in [child['mediator'],parent['pid']]
    assert parent['adopter']=='0'
    assert (child['mappings_before'],child['mappings_after'])==('0','3')
    assert (parent['mappings_before'],parent['mappings_after'])==('-1','-1')
    for v in (parent,child):
     assert v['errors']=='0'and v['uid']==credential['uid']
     assert (v['device'],v['inode'])==(file['device'],file['inode'])
   assert table('orphan-audit.csv')==[dict(windows=str(count),participants='4',stages='8',errors='0')]
   participants+=4*count;checks+=80*count;children+=2*count
   add(kind='orphan shared state',run=run,arm=arm,metric='participants',value=4*count,
       detail='immediate parents exit; children are adopted, become new session leaders and exec; process descriptors witness their exit and deny nonparent waits with ECHILD; shared writes and private copies remain correct')
   add(kind='orphan shared state',run=run,arm=arm,metric='checks',value=80*count)
   add(kind='orphan shared state',run=run,arm=arm,metric='orphan_exits_observed',value=2*count)
   if arm=='compiled'and run=='receipt-observed':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    counts=table('session-0/call-counts-pid.csv');entries=witnesses=0
    assert not [v for v in counts if v['pid']in {c['mediator']for c in offspring}]
    for v in offspring:
     sequence=int(v['sequence']);logical=policies.get((v['old_pgrp'],sequence),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     for function in ['__x64_sys_mmap','__x64_sys_munmap']:
      assert sum(int(c['calls'])for c in actual if c['function']==function)==4
     entries+=8;witnesses+=1
    assert entries==64 and witnesses==8
    add(kind='inherited version calls',run=run,arm=arm,metric='orphan_child_compiled_entries',value=entries,
        detail='eight adopted child PIDs: exactly four mmap and four munmap calls each in inherited physical version3/4 after parent exit, setsid and exec; mediators and warm-up/native children have none')
  assert base.table(raw/run,'native','orphan-audit.csv')==base.table(raw/run,'compiled','orphan-audit.csv')
 for metric,value in [('orphan_participants',participants),('orphan_checks',checks),('orphan_exits_observed',children)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-detached-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_detached_report_bytes_equal',value=1)
 if (raw/'initial-reader-build-command.json.gz').exists():
  initial=json.loads(gzip.decompress((raw/'initial-reader-build-command.json.gz').read_bytes()))
  assert initial['rc']==1 and 'SYS_pidfd_open'in initial['stderr']
  add(kind='fixture correction',metric='initial_missing_syscall_header_build_rc',value=1)
 add(kind='summary',metric='mediators_reaped',value=children)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-orphan-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
